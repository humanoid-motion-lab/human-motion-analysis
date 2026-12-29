"""프레임 추종 기록과 CPU 학습 지표를 CSV와 그림으로 내보낸다."""

import csv
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")

from matplotlib import pyplot as plt  # noqa: E402


def write_table(path: Path, rows: list[dict]) -> None:
    """공통 열을 가진 기록을 CSV로 저장한다."""
    if rows:
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def plot_results(
    directory: Path,
    summaries: list[dict],
    traces: list[dict],
    episodes: list[dict],
    resources: list[dict],
    joints: tuple[str, ...],
) -> None:
    """직접 제어·학습 전후 오차와 학습 중 보상 및 자원을 그림으로 저장한다."""
    methods = list(dict.fromkeys(row["method"] for row in summaries))
    cases = list(dict.fromkeys(row["episode_id"] for row in summaries))
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), constrained_layout=True)
    for axis, metric, label in zip(
        axes,
        ("position_rmse_rad", "velocity_rmse_rad_s"),
        ("Joint position RMSE (rad)", "Joint velocity RMSE (rad/s)"),
        strict=True,
    ):
        x = np.arange(len(cases))
        width = 0.8 / len(methods)
        for index, method in enumerate(methods):
            values = {
                row["episode_id"]: row[metric] for row in summaries if row["method"] == method
            }
            axis.bar(x + index * width, [values[key] for key in cases], width, label=method)
        axis.set_xticks(x + (len(methods) - 1) * width / 2, [key[-6:] for key in cases])
        axis.set_ylabel(label)
        axis.set_xlabel("Episode ID (first = training)")
    axes[0].legend(frameon=False)
    fig.savefig(directory / "comparison.png", dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(
        len(joints), 2, figsize=(11, 2.6 * len(joints)), squeeze=False, constrained_layout=True
    )
    train_traces = [row for row in traces if row["split"] == "train"]
    for joint, (position_axis, error_axis) in zip(joints, axes, strict=True):
        targets = [
            row for row in train_traces if row["joint"] == joint and row["method"] == methods[0]
        ]
        position_axis.plot(
            [r["time_s"] for r in targets],
            [r["target_rad"] for r in targets],
            color="black",
            linestyle="--",
            label="reference",
        )
        for method in methods:
            rows = [
                row for row in train_traces if row["joint"] == joint and row["method"] == method
            ]
            time = [r["time_s"] for r in rows]
            position_axis.plot(time, [r["position_rad"] for r in rows], label=method)
            error_axis.plot(time, [r["error_rad"] for r in rows], label=method)
        position_axis.set_ylabel(f"{joint.removeprefix('left_').removesuffix('_joint')} (rad)")
        error_axis.set_ylabel("Tracking error (rad)")
    axes[0, 0].legend(frameon=False)
    axes[-1, 0].set_xlabel("Reference time (s)")
    axes[-1, 1].set_xlabel("Reference time (s)")
    fig.savefig(directory / "tracking.png", dpi=150)
    plt.close(fig)

    if episodes:
        fig, axis = plt.subplots(figsize=(8, 3.5), constrained_layout=True)
        steps = [row["step"] for row in episodes]
        rewards = np.array([row["reward"] / row["length"] for row in episodes])
        width = min(10, len(rewards))
        # RSI 길이가 달라 에피소드당 스텝 평균을 보상 곡선에 사용한다.
        axis.plot(steps, rewards, alpha=0.4, label="episode mean per step")
        axis.plot(
            steps[width - 1 :],
            np.convolve(rewards, np.ones(width) / width, mode="valid"),
            label=f"rolling mean ({width} episodes)",
        )
        axis.set(xlabel="Training steps", ylabel="Reward per step")
        axis.legend(frameon=False)
        fig.savefig(directory / "training_reward.png", dpi=150)
        plt.close(fig)

    if resources:
        fig, axes = plt.subplots(2, 1, figsize=(8, 5), sharex=True, constrained_layout=True)
        steps = [row["step"] for row in resources]
        axes[0].plot(steps, [row["cpu_percent"] for row in resources], marker=".")
        axes[1].plot(steps, [row["rss_mib"] for row in resources], marker=".")
        axes[0].set_ylabel("Process CPU (%)")
        axes[1].set(ylabel="Process RSS (MiB)", xlabel="Training steps")
        fig.savefig(directory / "resources.png", dpi=150)
        plt.close(fig)
