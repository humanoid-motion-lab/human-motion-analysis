"""실측 G1 팔 궤적을 CPU에서 검증, 학습 및 평가하는 실행 진입점이다."""

import argparse
import hashlib
import json
import math
import platform
import resource
import subprocess
import sys
import time
import tomllib
from collections.abc import Callable
from contextlib import ExitStack
from pathlib import Path

import gymnasium
import mujoco
import numpy as np
import stable_baselines3
import torch
from numpy.typing import NDArray
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback, CheckpointCallback
from stable_baselines3.common.env_checker import check_env
from stable_baselines3.common.logger import configure
from stable_baselines3.common.monitor import Monitor

from human_motion_analysis.g1_env import G1TrackingEnv, fixed_base_xml
from human_motion_analysis.g1_match_pair import load_match_reference
from human_motion_analysis.g1_reference import load_handoff_reach, load_reference, sha256
from human_motion_analysis.g1_reporting import plot_results, write_table


class TrainingLog(BaseCallback):
    """PPO의 에피소드 보상과 rollout 단위 프로세스 자원을 수집한다."""

    def __init__(self) -> None:
        """누적 시간 및 표시할 기록을 초기화한다."""
        super().__init__()
        self.origin = self.last_wall = time.perf_counter()
        self.origin_cpu = self.last_cpu = time.process_time()
        self.origin_steps = 0
        self.episodes: list[dict] = []
        self.resources: list[dict] = []

    def _on_training_start(self) -> None:
        """이전 체크포인트를 이어도 이번 실행의 스텝 기준을 별도로 남긴다."""
        self.origin = self.last_wall = time.perf_counter()
        self.origin_cpu = self.last_cpu = time.process_time()
        self.origin_steps = self.num_timesteps

    def _on_step(self) -> bool:
        """Monitor가 보고한 종료 에피소드를 저장한다."""
        for info in self.locals["infos"]:
            if "episode" in info:
                stats = info["episode"]
                self.episodes.append(
                    {
                        "step": self.num_timesteps,
                        "reward": stats["r"],
                        "length": stats["l"],
                        "failure": info["failure"] or "",
                    }
                )
        return True

    def _on_rollout_end(self) -> None:
        """rollout 끝에서 현재 RSS와 CPU 사용률을 표본으로 남긴다."""
        self.sample()

    def sample(self) -> None:
        """현재 프로세스의 시간, 메모리, 누적 PPO 스텝을 기록한다."""
        now, cpu = time.perf_counter(), time.process_time()
        rss_line = next(
            line
            for line in Path("/proc/self/status").read_text().splitlines()
            if line.startswith("VmRSS:")
        )
        self.resources.append(
            {
                "step": self.num_timesteps,
                "elapsed_s": now - self.origin,
                "cpu_percent": 100 * (cpu - self.last_cpu) / max(now - self.last_wall, 1e-9),
                "rss_mib": int(rss_line.split()[1]) / 1024,
            }
        )
        self.last_wall, self.last_cpu = now, cpu


def evaluate(
    env: G1TrackingEnv,
    split: str,
    method: str,
    act: Callable[[NDArray[np.float32]], NDArray[np.float32]],
    seed: int,
    draw_frame: Callable[[], None] | None = None,
) -> tuple[dict, list[dict]]:
    """한 구간의 첫 프레임에서 결정론적으로 평가하고 시계열을 기록한다."""
    observation, _ = env.reset(seed=seed, options={"mode": "first"})
    rows = []
    total_reward = 0.0
    max_contacts = 0
    start = time.perf_counter()
    while True:
        observation, reward, terminated, truncated, info = env.step(act(observation))
        if draw_frame is not None:
            draw_frame()
        total_reward += reward
        max_contacts = max(max_contacts, info["contacts"])
        for i, joint in enumerate(env.names):
            rows.append(
                {
                    "split": split,
                    "episode_id": env.reference.episode_id,
                    "method": method,
                    "time_s": info["time_s"],
                    "joint": joint,
                    "position_rad": float(info["position"][i]),
                    "target_rad": float(info["target"][i]),
                    "error_rad": float(info["position"][i] - info["target"][i]),
                    "velocity_rad_s": float(info["velocity"][i]),
                    "target_velocity_rad_s": float(info["target_velocity"][i]),
                }
            )
        if terminated or truncated:
            break
    elapsed = time.perf_counter() - start
    errors = [row["error_rad"] for row in rows]
    velocity_errors = [row["velocity_rad_s"] - row["target_velocity_rad_s"] for row in rows]
    return {
        "split": split,
        "episode_id": env.reference.episode_id,
        "method": method,
        "episode_reward": total_reward,
        "mean_step_reward": total_reward / env.elapsed_steps,
        "position_rmse_rad": float(np.sqrt(np.mean(np.square(errors)))),
        "velocity_rmse_rad_s": float(np.sqrt(np.mean(np.square(velocity_errors)))),
        "steps": env.elapsed_steps,
        "failure": info["failure"] or "",
        "completed": bool(terminated and not info["failure"]),
        "truncated": bool(truncated),
        "wall_s": elapsed,
        "control_steps_per_s": env.elapsed_steps / elapsed,
        "max_contacts": max_contacts,
    }, rows


def run(args: argparse.Namespace, resources: ExitStack) -> None:
    """검증된 직접 제어를 통과하면 CPU PPO를 갱신하고 정책을 다시 읽어 평가한다."""
    config_path = args.config
    cfg = tomllib.loads(config_path.read_text(encoding="utf-8"))
    source, sim, ppo = cfg["input"], cfg["simulation"], cfg["ppo"]
    pair_bytes = args.match_pair.read_bytes() if args.match_pair else None
    pair = json.loads(pair_bytes) if pair_bytes is not None else None
    if args.timesteps is not None and args.timesteps < 1:
        raise ValueError("학습 스텝은 양수여야 합니다.")
    if torch.version.cuda is not None:
        raise RuntimeError("PyTorch CPU wheel이 필요합니다.")
    if args.resume:
        policy_dir = args.resume.parent
        if policy_dir.name == "checkpoints":
            policy_dir = policy_dir.parent
        saved_config = policy_dir / "config.toml"
        if (
            not saved_config.is_file()
            or tomllib.loads(saved_config.read_text(encoding="utf-8")) != cfg
        ):
            raise ValueError("재개 정책의 저장 설정을 --config에 지정해야 합니다.")
        saved_pair_file = policy_dir / "match_pair.json"
        saved_pair = saved_pair_file.read_bytes() if saved_pair_file.is_file() else None
        if saved_pair != pair_bytes:
            raise ValueError("재개 정책의 원본 구간 쌍을 --match-pair에 지정해야 합니다.")
    torch.set_num_threads(ppo["threads"])
    torch.set_num_interop_threads(1)
    output = args.out
    output.mkdir(parents=True, exist_ok=False)
    (output / "config.toml").write_bytes(config_path.read_bytes())
    model_path = Path(source["model"])
    if (model_path.parent / "REVISION").read_text().strip() != source["model_revision"] or sha256(
        model_path
    ) != source["model_sha256"]:
        raise ValueError("승인한 Menagerie 리비전과 MJCF 해시가 일치하지 않습니다.")

    # 같은 고정 베이스 모델을 모든 평가와 학습에서 사용한다.
    joints = tuple(sim["joints"])
    xml = fixed_base_xml(model_path, 1 / (sim["control_hz"] * sim["physics_substeps"]))
    derived = output / "fixed_base.xml"
    derived.write_text(xml, encoding="utf-8")
    model = mujoco.MjModel.from_xml_string(xml)
    handoff = Path(source["handoff"])
    if pair_bytes is not None:
        reference = load_match_reference(pair, handoff, joints, Path.cwd())
        (output / "match_pair.json").write_bytes(pair_bytes)
    else:
        reference = load_reference(Path(source["reference"]), joints, source["reference_sha256"])
    validation = [
        load_handoff_reach(handoff, episode, joints) for episode in source["validation_episodes"]
    ]
    # 새 쌍이 기본 검증 자료의 에피소드와 같으면 검증에서만 제외한다.
    validation_exclusions = []
    if pair_bytes is not None:
        train_id = (reference.dataset_id, reference.episode_id)
        validation_exclusions = [
            r.episode_id for r in validation if (r.dataset_id, r.episode_id) == train_id
        ]
        validation = [r for r in validation if (r.dataset_id, r.episode_id) != train_id]
    identifiers = [(r.dataset_id, r.episode_id) for r in [reference, *validation]]
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("학습 에피소드와 검증 에피소드가 중복됩니다.")
    train = G1TrackingEnv(model, reference, sim, cfg["reward"])
    cases = [
        ("train", train),
        *[("validation", G1TrackingEnv(model, r, sim, cfg["reward"])) for r in validation],
    ]
    seed = ppo["seed"]

    # Gymnasium과 직접 제어를 검사하고 실패하면 PPO를 시작하지 않는다.
    check_env(train, warn=True, skip_render_check=True)
    live_view = None
    if args.live:
        from human_motion_analysis.g1_viewer import LiveTrainingViewer

        live_view = LiveTrainingViewer(train, xml, resources)
        live_view.open()
    summaries: list[dict] = []
    traces: list[dict] = []
    for split, env in cases:

        def direct(_: NDArray[np.float32], active: G1TrackingEnv = env) -> NDArray[np.float32]:
            return active.position_action(active.reference.at(active.time(1))[0])

        show_training_clip = live_view is not None and split == "train"
        draw_frame = live_view.draw_frame if show_training_clip else None
        summary, series = evaluate(env, split, "direct", direct, seed, draw_frame)
        summaries.append(summary)
        traces.extend(series)
    write_table(output / "evaluation.csv", summaries)
    if any(
        not row["completed"]
        or not math.isfinite(row["position_rmse_rad"])
        or row["position_rmse_rad"] > sim["direct_max_rmse_rad"]
        for row in summaries
    ):
        write_table(output / "tracking.csv", traces)
        raise RuntimeError("직접 제어 검증이 통과하지 않아 PPO를 시작하지 않았습니다.")

    training = {}
    records = TrainingLog()
    if not args.direct_only:
        monitored = Monitor(train, str(output / "train.monitor.csv"))
        if args.resume:
            policy = PPO.load(args.resume, env=monitored, device="cpu")
        else:
            policy = PPO(
                "MlpPolicy",
                monitored,
                device="cpu",
                seed=seed,
                n_steps=ppo["n_steps"],
                batch_size=ppo["batch_size"],
                n_epochs=ppo["n_epochs"],
                learning_rate=ppo["learning_rate"],
                gamma=ppo["gamma"],
                gae_lambda=ppo["gae_lambda"],
                policy_kwargs={
                    "net_arch": ppo["net_arch"],
                    "log_std_init": ppo.get("log_std_init", 0.0),
                },
            )
        policy.set_logger(configure(str(output / "sb3"), ["csv", "tensorboard"]))
        policy.save(output / "before.zip")
        for split, env in cases:
            summary, series = evaluate(
                env, split, "before", lambda x: policy.predict(x, deterministic=True)[0], seed
            )
            summaries.append(summary)
            traces.extend(series)

        # 업데이트 여부를 파라미터 값으로 확인하고 저장 파일로 별도 평가한다.
        initial = [param.detach().clone() for param in policy.policy.parameters()]
        requested = args.timesteps or ppo["timesteps"]
        checkpoint = CheckpointCallback(ppo["checkpoint_steps"], str(output / "checkpoints"))
        callbacks: list[BaseCallback] = [records, checkpoint]
        if live_view is not None:
            callbacks.append(live_view)
        policy.learn(
            total_timesteps=requested,
            callback=callbacks,
            reset_num_timesteps=not bool(args.resume),
        )
        records.sample()
        total_steps = policy.num_timesteps - records.origin_steps
        updates = sum(
            not torch.equal(a, b.detach())
            for a, b in zip(initial, policy.policy.parameters(), strict=True)
        )
        if updates == 0:
            raise RuntimeError("PPO 정책의 파라미터가 갱신되지 않았습니다.")
        policy.save(output / "policy.zip")
        loaded = PPO.load(output / "policy.zip", device="cpu")
        observation, _ = train.reset(seed=seed, options={"mode": "first"})
        np.testing.assert_array_equal(
            policy.predict(observation, deterministic=True)[0],
            loaded.predict(observation, deterministic=True)[0],
        )
        for split, env in cases:
            summary, series = evaluate(
                env, split, "ppo", lambda x: loaded.predict(x, deterministic=True)[0], seed
            )
            summaries.append(summary)
            traces.extend(series)
        last = records.resources[-1]
        training = {
            "requested_steps": requested,
            "executed_steps": total_steps,
            "rollouts": total_steps // policy.n_steps,
            "optimizer_epochs": ppo["n_epochs"],
            "changed_parameter_tensors": updates,
            "checkpoint_reloaded": True,
            "checkpoint_sha256": sha256(output / "policy.zip"),
            "resume_sha256": sha256(args.resume) if args.resume else None,
            "wall_s": last["elapsed_s"],
            "fps": total_steps / last["elapsed_s"],
            "cpu_percent": 100 * (records.last_cpu - records.origin_cpu) / last["elapsed_s"],
            "peak_rss_mib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
            "mean_episode_reward": float(np.mean([row["reward"] for row in records.episodes]))
            if records.episodes
            else None,
            "failure_rate": float(np.mean([bool(row["failure"]) for row in records.episodes]))
            if records.episodes
            else None,
        }

    # 입력, 설정, 코드와 출력 식별자를 같이 기록해 이후 실행을 비교할 수 있게 한다.
    write_table(output / "evaluation.csv", summaries)
    write_table(output / "tracking.csv", traces)
    write_table(output / "training_episodes.csv", records.episodes)
    write_table(output / "training_resources.csv", records.resources)
    plot_results(output, summaries, traces, records.episodes, records.resources, joints)
    report = {
        "settings": cfg,
        "config_sha256": sha256(config_path),
        "arguments": sys.argv[1:],
        "validation_exclusions": validation_exclusions,
        "device": "cpu",
        "live_viewer": args.live,
        "match_pair": {
            "pair_id": pair["pair_id"],
            "file": "match_pair.json",
            "sha256": hashlib.sha256(pair_bytes).hexdigest(),
            "provenance": pair.get("provenance"),
        }
        if pair_bytes is not None
        else None,
        "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "code_sha256": {p.name: sha256(p) for p in Path(__file__).parent.glob("g1_*.py")},
        "environment": {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "torch": torch.__version__,
            "mujoco": mujoco.__version__,
            "gymnasium": gymnasium.__version__,
            "sb3": stable_baselines3.__version__,
        },
        "model": {
            "nq": model.nq,
            "nv": model.nv,
            "nu": model.nu,
            "ngeoms": model.ngeom,
            "dt": model.opt.timestep,
            "gravity": model.opt.gravity.tolist(),
            "mjcf_sha256": sha256(derived),
            "base": "fixed_at_stand",
            "joint_limits_rad": {name: model.joint(name).range.tolist() for name in joints},
            "upstream_mesh_sha256": {
                p.name: sha256(p) for p in sorted((model_path.parent / "assets").glob("*.STL"))
            },
        },
        "references": [
            {
                "split": split,
                "dataset": env.reference.dataset_id,
                "episode": env.reference.episode_id,
                "segment": env.reference.segment_id,
                "revision": env.reference.revision,
                "sha256": env.reference.source_sha256,
                "position_unit": env.reference.unit_status,
                "start": int(env.reference.frames[0]),
                "end_exclusive": int(env.reference.frames[-1]) + 1,
            }
            for split, env in cases
        ],
        "training": training,
        "evaluation": summaries,
    }
    (output / "run.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(
        json.dumps(
            {"output": str(output), "training": training, "evaluation": summaries},
            ensure_ascii=False,
        ),
        flush=True,
    )
    if live_view is not None:
        live_view.replay(loaded)


def main() -> None:
    """설정, 출력 폴더, 학습 예산 및 재개 정책 경로를 받는다."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/g1_tracking.toml"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--timesteps", type=int)
    parser.add_argument("--direct-only", action="store_true")
    parser.add_argument("--match-pair", type=Path, help="덱 12장 프레임 구간 쌍 JSON을 받습니다.")
    parser.add_argument("--live", action="store_true", help="PPO 학습을 MuJoCo 창에 표시합니다.")
    parser.add_argument("--resume", type=Path)
    args = parser.parse_args()
    if args.live and args.direct_only:
        parser.error("--live는 PPO 학습 실행에서 사용합니다.")
    with ExitStack() as resources:
        run(args, resources)


if __name__ == "__main__":
    main()
