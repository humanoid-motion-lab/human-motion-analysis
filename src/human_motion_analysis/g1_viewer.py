"""사용자가 요청한 경우에만 CPU PPO의 상태를 MuJoCo 창에 표시한다."""

import time
from contextlib import ExitStack

import mujoco
from mujoco import viewer
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback

from human_motion_analysis.g1_env import G1TrackingEnv


class LiveTrainingViewer(BaseCallback):
    """학습 환경의 상태를 별도의 뷰어 모델에 복사하는 콜백이다."""

    def __init__(self, env: G1TrackingEnv, xml: str, resources: ExitStack) -> None:
        """같은 MJCF의 뷰어 사본을 만든다."""
        super().__init__()
        self.env = env
        self.view_model = mujoco.MjModel.from_xml_string(xml)
        self.view_data = mujoco.MjData(self.view_model)
        self.resources = resources
        self.window: viewer.Handle | None = None
        self.start_step = 0

    def open(self) -> None:
        """직접 제어 전에 G1 창을 열고 카메라를 맞춘다."""
        self.copy_state()
        self.window = self.resources.enter_context(
            viewer.launch_passive(
                self.view_model, self.view_data, show_left_ui=False, show_right_ui=False
            )
        )
        with self.window.lock():
            self.window.cam.lookat[:] = (0.0, 0.0, 0.9)
            self.window.cam.distance = 2.45
            self.window.cam.azimuth = 55.0
            self.window.cam.elevation = -13.0
            self.window.opt.geomgroup[3] = 0
        self.overlay("Direct tracking", "Reference trajectory")
        self.window.sync(state_only=True)
        print("MuJoCo viewer ready. Direct reference tracking started.", flush=True)

    def _on_training_start(self) -> None:
        """같은 창에 실제 PPO rollout 시작을 표시한다."""
        self.start_step = self.num_timesteps
        if self.window is not None and self.window.is_running():
            self.overlay("PPO training", "Step 0")
            print("Live PPO training started.", flush=True)

    def copy_state(self) -> None:
        """훈련용 모델을 건드리지 않고 화면에 필요한 상태를 복사한다."""
        self.view_data.time = self.env.data.time
        self.view_data.qpos[:] = self.env.data.qpos
        self.view_data.qvel[:] = self.env.data.qvel
        self.view_data.ctrl[:] = self.env.data.ctrl

    def overlay(self, title: str, subtitle: str) -> None:
        """창 위에 현재 단계와 스텝 수를 표시한다."""
        if self.window is not None:
            self.window.set_texts((None, None, title, subtitle))

    def draw_frame(self) -> None:
        """창이 살아 있으면 현재 자세를 표시하고 한 제어 주기에 맞춰 속도를 낮춘다."""
        if self.window is not None and self.window.is_running():
            started = time.monotonic()
            self.copy_state()
            self.window.sync(state_only=True)
            time.sleep(max(0.0, self.env.dt - (time.monotonic() - started)))

    def _on_step(self) -> bool:
        """수집 중인 실제 PPO 상태를 표시한다. 창을 닫으면 학습을 계속한다."""
        step = self.num_timesteps - self.start_step
        if step % 5 == 0:
            self.overlay("PPO training", f"Step {step:,}")
        self.draw_frame()
        return True

    def replay(self, policy: PPO) -> None:
        """저장 후 다시 읽은 정책을 창을 닫을 때까지 반복 재생한다."""
        if self.window is None or not self.window.is_running():
            return
        self.overlay("Training complete", "Saved policy replay")
        print("Policy saved. Trained model replay is running until the viewer closes.", flush=True)
        while self.window.is_running():
            obs, _ = self.env.reset(options={"mode": "first"})
            self.draw_frame()
            while self.window.is_running():
                action, _ = policy.predict(obs, deterministic=True)
                obs, _, terminated, truncated, _ = self.env.step(action)
                self.draw_frame()
                if terminated or truncated:
                    break
