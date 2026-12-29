"""검수된 G1 관절 위치와 원본 시간축을 시뮬레이션에 전달한다."""

import csv
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from numpy.typing import NDArray


def sha256(path: Path) -> str:
    """입력 파일의 SHA-256을 반환한다."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


@dataclass(frozen=True)
class ReferenceTrajectory:
    """한 에피소드의 연속 구간과 해당 위치로부터 추정한 속도다."""

    dataset_id: str
    revision: str
    episode_id: str
    segment_id: str
    source_sha256: str
    frames: NDArray[np.int64]
    times: NDArray[np.float64]
    positions: NDArray[np.float64]
    velocities: NDArray[np.float64]
    unit_status: str

    @classmethod
    def from_arrays(
        cls,
        provenance: tuple[str, str, str, str, str],
        frames: NDArray[np.int64],
        times: NDArray[np.float64],
        positions: NDArray[np.float64],
        unit_status: str,
    ) -> "ReferenceTrajectory":
        """연속 프레임·단조 시간·유한 위치를 확인하고 속도는 차분한다."""
        if (
            frames.ndim != 1
            or frames.size < 2
            or not np.all(np.diff(frames) == 1)
            or times.shape != frames.shape
            or positions.ndim != 2
            or len(positions) != len(frames)
            or not np.isfinite(times).all()
            or not np.isfinite(positions).all()
            or not np.all(np.diff(times) > 0)
            or unit_status not in {"rad", "rad_inferred"}
        ):
            raise ValueError("유효한 연속 G1 위치 구간과 각도 단위가 필요합니다.")
        # 절대 시각을 구간 시작 기준으로 바꾸고 실제 시간 간격으로 차분한다.
        time = times - times[0]
        velocity = np.gradient(positions, time, axis=0)
        return cls(*provenance, frames, time, positions, velocity, unit_status)

    def at(self, seconds: float) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
        """주어진 참조 시각의 관절 위치와 추정 속도를 선형 보간한다."""
        position = np.array([np.interp(seconds, self.times, col) for col in self.positions.T])
        velocity = np.array([np.interp(seconds, self.times, col) for col in self.velocities.T])
        return position, velocity


def joint_columns(names: list[str], joints: tuple[str, ...]) -> list[int]:
    """원본 이름으로 대상 관절 열을 찾고 중복·누락은 오류로 처리한다."""
    if len(set(names)) != len(names) or len(set(joints)) != len(joints):
        raise ValueError("중복된 관절 이름이 있습니다.")
    return [names.index(joint) for joint in joints]


def load_reference(path: Path, joints: tuple[str, ...], expected_hash: str) -> ReferenceTrajectory:
    """팀원 2의 검수값에서 만든 참조 NPZ를 해시 검사 후 읽는다."""
    if sha256(path) != expected_hash:
        raise ValueError(f"참조 파일 해시 불일치: {path}")
    with np.load(path, allow_pickle=False) as data:
        columns = joint_columns(data["joint_names"].tolist(), joints)
        provenance = tuple(
            str(data[key])
            for key in (
                "dataset_id",
                "source_revision",
                "source_episode_id",
                "segment_id",
                "source_sha256",
            )
        )
        return ReferenceTrajectory.from_arrays(
            provenance,
            data["source_frame_index"],
            data["source_timestamps_s"],
            data["joint_positions"][:, columns],
            str(data["position_unit_status"]),
        )


def load_handoff_reach(
    directory: Path,
    episode: str,
    joints: tuple[str, ...],
    *,
    dataset_id: str | None = None,
    segment_id: str | None = None,
) -> ReferenceTrajectory:
    """팀원 2가 검수한 성공 구간 한 개를 원본 Parquet에서 이름 기반으로 읽는다."""
    with (directory / "left_reach/left_reach_frames.csv").open(encoding="utf-8-sig") as stream:
        rows = [
            row
            for row in csv.DictReader(stream)
            if row["episode_id"] == episode
            and (dataset_id is None or row["dataset_id"] == dataset_id)
            and (segment_id is None or row["segment_id"] == segment_id)
        ]
    if len(rows) != 1:
        raise ValueError(f"검수된 에피소드 구간이 하나여야 합니다: {episode}")
    row = rows[0]
    if (row["episode_verdict"], row["label_source"], row["action_id"], row["hand"]) != (
        "SUCCESS",
        "human",
        "reach",
        "left",
    ):
        raise ValueError(f"검수된 왼팔 성공 구간이 필요합니다: {episode}")
    source = (directory / row["parquet"]).resolve()
    if not source.is_relative_to(directory.resolve()) or sha256(source) != row["parquet_sha256"]:
        raise ValueError(f"자료 경로 또는 해시 불일치: {episode}")

    # Parquet 벡터의 열 순서는 데이터셋 메타데이터에서 얻는다.
    metadata = directory / "left_reach/original_metadata" / source.parent.name / "meta/info.json"
    arm = "observation.state.left_arm"
    info = json.loads(metadata.read_text(encoding="utf-8"))
    names = [f"left_{name}_joint" for name in info["features"][arm]["names"]]
    columns = joint_columns(names, joints)
    start, end = int(row["start_frame"]), int(row["end_frame_exclusive"])
    selection = pq.read_table(source, columns=["frame_index", "timestamp", arm]).slice(
        start, end - start
    )
    frames = selection["frame_index"].to_numpy()
    times = selection["timestamp"].to_numpy().astype(np.float64)
    if not np.array_equal(frames, np.arange(start, end)) or not np.allclose(
        times, frames / float(row["fps"]), atol=1e-5, rtol=0
    ):
        raise ValueError(f"검수 프레임과 시간축 불일치: {episode}")
    return ReferenceTrajectory.from_arrays(
        (row["dataset_id"], row["revision"], episode, row["segment_id"], row["parquet_sha256"]),
        frames,
        times,
        np.array(selection[arm].to_pylist())[:, columns],
        "rad_inferred",
    )
