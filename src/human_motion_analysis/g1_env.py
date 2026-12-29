"""MuJoCo의 고정 베이스 G1을 Gymnasium 관절 추종 환경으로 제공한다."""

from pathlib import Path
from xml.etree import ElementTree as ET

import gymnasium as gym
import mujoco
import numpy as np
from numpy.typing import NDArray

from human_motion_analysis.g1_reference import ReferenceTrajectory


def fixed_base_xml(path: Path, timestep: float) -> str:
    """Menagerie G1의 stand 골반 위치에서 베이스를 고정한 MJCF를 만든다."""
    root = ET.parse(path).getroot()
    compiler = root.find("compiler")
    world = root.find("worldbody")
    option = root.find("option")
    stand = root.find("./keyframe/key[@name='stand']")
    if compiler is None or world is None or option is None or stand is None:
        raise ValueError("컴파일러, worldbody, option, stand 키프레임이 필요합니다.")
    pelvis = world.find("body[@name='pelvis']")
    floating = root.find(".//freejoint[@name='floating_base_joint']")
    if pelvis is None or floating is None or floating not in list(pelvis):
        raise ValueError("지원하는 G1 골반과 자유 베이스를 찾을 수 없습니다.")

    # 에셋을 원래 위치에서 읽고 자유 베이스 상태 7개를 키프레임에서 제거한다.
    compiler.set("meshdir", str((path.parent / compiler.get("meshdir", ".")).resolve()))
    option.set("timestep", str(timestep))
    base = stand.attrib["qpos"].split()[:7]
    pelvis.set("pos", " ".join(base[:3]))
    pelvis.set("quat", " ".join(base[3:]))
    pelvis.remove(floating)
    for key in root.findall("./keyframe/key"):
        for attr, count in (("qpos", 7), ("qvel", 6)):
            if attr in key.attrib:
                key.set(attr, " ".join(key.attrib[attr].split()[count:]))
    ET.SubElement(world, "geom", name="floor", type="plane", size="0 0 0.05")
    return ET.tostring(root, encoding="unicode")


def tracking_reward(
    error: NDArray[np.float64],
    position: NDArray[np.float64],
    action_change: NDArray[np.float64],
    failure: str | None,
    settings: dict,
) -> float:
    """위치 추종 보상에서 설정에 따른 동작 변화·정상 범위·실패 비용을 뺀다."""
    score = np.exp(-np.mean(np.square(error / settings["position_scale_rad"])))
    change = settings["action_change_weight"] * np.mean(np.square(action_change))
    outside = np.maximum(
        np.maximum(settings["normal_range_low"] - position, 0.0),
        np.maximum(position - settings["normal_range_high"], 0.0),
    )
    penalty = settings["normal_range_weight"] * np.mean(np.square(outside))
    return float(score - change - penalty - settings["failure_penalty"] * bool(failure))


class G1TrackingEnv(gym.Env):
    """참조와 현재 관절값을 보고 제한된 위치 명령을 출력하는 한 에피소드."""

    metadata = {"render_modes": []}
    render_mode = None

    def __init__(
        self, model: mujoco.MjModel, reference: ReferenceTrajectory, simulation: dict, reward: dict
    ) -> None:
        """컴파일된 고정 베이스 모델과 이름 기준 참조 배열을 연결한다."""
        self.model = model
        self.data = mujoco.MjData(model)
        self.reference = reference
        self.simulation = simulation
        self.reward_settings = reward
        self.substeps = int(simulation["physics_substeps"])
        self.dt = model.opt.timestep * self.substeps
        self.names = tuple(simulation["joints"])
        self.low = np.array(simulation["control_low"])
        self.high = np.array(simulation["control_high"])
        self.residual_rad = float(simulation.get("residual_rad", 0.0))
        self.key = model.key("stand").id

        # 모델에서 축 주소와 액추에이터를 찾으므로 전체 관절 수에 의존하지 않는다.
        joints = [model.joint(name) for name in self.names]
        self.actuators = np.array([model.actuator(name).id for name in self.names])
        self.qpos = np.array([joint.qposadr[0] for joint in joints])
        self.qvel = np.array([joint.dofadr[0] for joint in joints])
        self.limited = np.flatnonzero(model.jnt_limited)
        limits = model.jnt_range[self.limited]
        self.limit_low, self.limit_high = limits.T
        self.limit_addresses = model.jnt_qposadr[self.limited]
        control_limits = model.actuator_ctrlrange[self.actuators]
        if (
            reference.positions.shape[1] != len(joints)
            or not np.isfinite(self.residual_rad)
            or self.residual_rad < 0
            or np.any(self.low >= self.high)
            or np.any(self.low < control_limits[:, 0])
            or np.any(self.high > control_limits[:, 1])
            or np.any(reference.positions < self.low)
            or np.any(reference.positions > self.high)
            or not np.all(model.actuator_ctrllimited[self.actuators])
            or not np.array_equal(model.actuator_trnid[self.actuators, 0], [j.id for j in joints])
        ):
            raise ValueError("참조·제어 범위 또는 G1 위치 액추에이터 설정이 일치하지 않습니다.")
        self.action_space = gym.spaces.Box(-1.0, 1.0, (len(joints),), dtype=np.float32)
        self.observation_space = gym.spaces.Box(
            -np.inf, np.inf, (4 * len(joints) + 1,), dtype=np.float32
        )

    def reset(
        self, *, seed: int | None = None, options: dict | None = None
    ) -> tuple[NDArray[np.float32], dict]:
        """첫 프레임, 무작위 프레임 또는 지정한 원본 프레임에서 초기화한다."""
        super().reset(seed=seed)
        options = options or {}
        mode = options.get("mode", "random")
        if mode == "first":
            index = 0
        elif mode == "frame":
            hits = np.flatnonzero(self.reference.frames[:-1] == options.get("frame"))
            if hits.size != 1:
                raise ValueError("종료 프레임 이전의 유효한 원본 프레임 번호가 필요합니다.")
            index = int(hits[0])
        elif mode == "random":
            threshold = self.reference.times[-1] - self.dt * self.simulation["min_rsi_steps"]
            stop = max(1, np.searchsorted(self.reference.times[:-1], threshold, side="right"))
            index = int(self.np_random.integers(stop))
        else:
            raise ValueError(f"지원하지 않는 시작 방식: {mode}")

        # 고정 베이스와 비학습 관절은 stand, 학습 관절만 참조 자세로 초기화한다.
        mujoco.mj_resetDataKeyframe(self.model, self.data, self.key)
        self.start_time = float(self.reference.times[index])
        self.start_frame = int(self.reference.frames[index])
        self.elapsed_steps = 0
        self.data.qpos[self.qpos] = self.reference.positions[index]
        self.data.qvel[self.qvel] = self.reference.velocities[index]
        self.data.ctrl[self.actuators] = self.reference.positions[index]
        self.last_action = (
            np.zeros(self.action_space.shape, dtype=np.float32)
            if self.residual_rad
            else self.position_action(self.reference.positions[index])
        )
        mujoco.mj_forward(self.model, self.data)
        if self.physics_failure():
            raise ValueError(f"초기 시뮬레이션 자세가 유효하지 않습니다: {self.start_frame}")
        return self.observation(), {"start_frame": self.start_frame}

    def time(self, lookahead: int = 0) -> float:
        """선택한 시작 프레임에서 진행한 참조 시간이다."""
        return min(
            self.start_time + (self.elapsed_steps + lookahead) * self.dt,
            float(self.reference.times[-1]),
        )

    def position_action(self, target: NDArray[np.float64]) -> NDArray[np.float32]:
        """관절 위치 명령을 Gymnasium의 정규화된 행동으로 바꾼다."""
        if self.residual_rad:
            reference, _ = self.reference.at(self.time(1))
            action = (target - reference) / self.residual_rad
        else:
            action = 2 * (target - self.low) / (self.high - self.low) - 1
        return np.clip(action, -1, 1).astype(np.float32)

    def observation(self) -> NDArray[np.float32]:
        """현재 위치·속도, 다음 목표 위치·오차, 현재 진행률을 제공한다."""
        position = np.nan_to_num(self.data.qpos[self.qpos], nan=0, posinf=0, neginf=0)
        velocity = np.nan_to_num(self.data.qvel[self.qvel], nan=0, posinf=0, neginf=0)
        target, _ = self.reference.at(self.time(1))
        phase = self.time() / self.reference.times[-1]
        return np.concatenate((position, velocity, target, target - position, [phase])).astype(
            np.float32
        )

    def physics_failure(self) -> str | None:
        """물리 비정상과 허용 오차를 넘은 관절 한계 위반을 찾는다."""
        if (
            not np.isfinite(self.data.qpos).all()
            or not np.isfinite(self.data.qvel).all()
            or np.any(self.data.warning.number)
        ):
            return "physics"
        q = self.data.qpos[self.limit_addresses]
        tol = self.simulation["joint_limit_tolerance"]
        if np.any(q < self.limit_low - tol) or np.any(q > self.limit_high + tol):
            return "joint_limit"
        return None

    def step(
        self, action: NDArray[np.float32]
    ) -> tuple[NDArray[np.float32], float, bool, bool, dict]:
        """한 제어 주기를 실행하고 완료와 시간 제한을 구분한다."""
        if action.shape != self.action_space.shape or not np.isfinite(action).all():
            raise ValueError("행동은 유한한 관절 벡터여야 합니다.")
        command = np.clip(action, -1, 1)
        # 참조 보정 모드의 0 행동은 직접 제어와 같은 위치 명령을 뜻한다.
        if self.residual_rad:
            reference, _ = self.reference.at(self.time(1))
            position_command = np.clip(reference + command * self.residual_rad, self.low, self.high)
        else:
            position_command = self.low + (command + 1) * (self.high - self.low) / 2
        self.data.ctrl[self.actuators] = position_command
        mujoco.mj_step(self.model, self.data, nstep=self.substeps)
        self.elapsed_steps += 1
        target, target_velocity = self.reference.at(self.time())
        q = self.data.qpos[self.qpos]
        velocity = self.data.qvel[self.qvel]
        failure = self.physics_failure()
        error = np.nan_to_num(target - q, nan=0, posinf=0, neginf=0)
        threshold = self.reward_settings["tracking_failure_rad"]
        if failure is None and threshold > 0 and np.abs(error).max() > threshold:
            failure = "tracking_error"
        reward = tracking_reward(
            error,
            np.where(np.isfinite(q), q, target),
            command - self.last_action,
            failure,
            self.reward_settings,
        )
        self.last_action = command
        completed = self.time() >= self.reference.times[-1] - 1e-5
        terminated = bool(failure or completed)
        truncated = self.elapsed_steps >= self.simulation["max_steps"] and not terminated
        return (
            self.observation(),
            reward,
            terminated,
            truncated,
            {
                "target": target,
                "target_velocity": target_velocity,
                "position": q,
                "velocity": velocity,
                "time_s": self.time(),
                "failure": failure,
                "contacts": int(self.data.ncon),
            },
        )
