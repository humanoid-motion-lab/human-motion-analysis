"""SYNTHETIC_FIXTURE로 시작 자세, 참조 시간 및 종료 경계를 검증한다."""

import pytest


@pytest.fixture(params=[0.0, 0.12], ids=["absolute", "residual"])
def tracking_env(request):
    """한 개의 가상 관절에서 학습 환경의 시간 동작만 확인한다."""
    mujoco = pytest.importorskip("mujoco")
    np = pytest.importorskip("numpy")
    pytest.importorskip("gymnasium")
    pytest.importorskip("pyarrow")
    from human_motion_analysis.g1_env import G1TrackingEnv
    from human_motion_analysis.g1_reference import ReferenceTrajectory

    # 실제 로봇 데이터와 관계없는 단일 관절·고정 목표를 사용한다.
    model = mujoco.MjModel.from_xml_string("""
      <mujoco model="SYNTHETIC_FIXTURE">
        <compiler angle="radian"/>
        <option timestep="0.01" gravity="0 0 0"/>
        <worldbody>
          <body><joint name="arm" range="-1 1"/><geom size="0.05"/></body>
        </worldbody>
        <actuator><position name="arm" joint="arm" kp="2" ctrlrange="-1 1"/></actuator>
        <keyframe><key name="stand" qpos="0"/></keyframe>
      </mujoco>""")
    reference = ReferenceTrajectory.from_arrays(
        ("SYNTHETIC_FIXTURE", "v1", "episode", "segment", "none"),
        np.arange(100, 106),
        np.arange(6) * 0.02,
        np.zeros((6, 1)),
        "rad",
    )
    simulation = {
        "joints": ["arm"],
        "residual_rad": request.param,
        "control_low": [-0.5],
        "control_high": [0.5],
        "physics_substeps": 2,
        "max_steps": 10,
        "min_rsi_steps": 1,
        "joint_limit_tolerance": 0.04,
    }
    reward = {
        "position_scale_rad": 0.25,
        "action_change_weight": 0.0,
        "normal_range_weight": 0.0,
        "normal_range_low": [-0.5],
        "normal_range_high": [0.5],
        "failure_penalty": 1.0,
        "tracking_failure_rad": 0.0,
    }
    return G1TrackingEnv(model, reference, simulation, reward)


def test_reference_state_initialization_and_completion(tracking_env):
    """지정한 원본 프레임의 시간이 종료 프레임까지 이어진다."""
    env = tracking_env
    obs, info = env.reset(seed=13, options={"mode": "frame", "frame": 103})
    action = env.position_action(env.reference.positions[0])
    assert info["start_frame"] == 103
    assert env.observation_space.contains(obs)
    _, _, terminated, truncated, info = env.step(action)
    assert info["time_s"] == pytest.approx(0.08)
    assert not terminated and not truncated
    _, reward, terminated, truncated, info = env.step(action)
    assert info["time_s"] == pytest.approx(0.10)
    assert terminated and not truncated and info["failure"] is None
    assert reward == pytest.approx(1.0)


def test_seeded_reset_and_time_limit(tracking_env):
    """같은 시드는 같은 유효 구간을 고르고 스텝 제한은 truncated다."""
    env = tracking_env
    _, a = env.reset(seed=45)
    _, b = env.reset(seed=45)
    assert a == b and a["start_frame"] < 105
    with pytest.raises(ValueError, match="프레임"):
        env.reset(options={"mode": "frame", "frame": 105})
    env.simulation["max_steps"] = 1
    env.reset(options={"mode": "first"})
    _, _, terminated, truncated, _ = env.step(env.position_action(env.reference.positions[0]))
    assert not terminated and truncated
