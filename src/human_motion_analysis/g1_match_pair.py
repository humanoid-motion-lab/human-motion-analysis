"""발표 자료 12장의 프레임 구간 쌍을 G1 참조 궤적으로 연결한다."""

import math
from pathlib import Path

import numpy as np

from human_motion_analysis.g1_reference import (
    ReferenceTrajectory,
    load_handoff_reach,
    load_reference,
)


def required_text(row: dict, key: str) -> str:
    """비어 있지 않은 문자열 식별자 또는 설명을 반환한다."""
    value = row.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"프레임 쌍의 {key} 필드가 필요합니다.")
    return value


def frame_range(row: dict) -> tuple[int, int]:
    """0 기반 원본 프레임의 시작 포함·끝 제외 경계를 검증한다."""
    start, end = row.get("start_frame"), row.get("end_frame_exclusive")
    if type(start) is not int or type(end) is not int or not 0 <= start < end:
        raise ValueError("프레임 경계는 0 <= start_frame < end_frame_exclusive여야 합니다.")
    return start, end


def frame_rate(row: dict) -> float:
    """원본 FPS가 유한한 양수인지 확인한다."""
    value = row.get("fps")
    if type(value) not in {int, float} or not math.isfinite(value) or value <= 0:
        raise ValueError("프레임 쌍의 fps는 유한한 양수여야 합니다.")
    return float(value)


def load_match_reference(
    pair: dict, handoff: Path, joints: tuple[str, ...], workspace: Path
) -> ReferenceTrajectory:
    """쌍 한 건을 검증한 뒤 G1 원본 시간축의 채택 구간만 반환한다."""
    if not isinstance(pair, dict) or pair.get("schema_version") != "deck12-v1":
        raise ValueError("프레임 쌍 JSON은 deck12-v1 객체여야 합니다.")
    required_text(pair, "pair_id")
    required_text(pair, "motion_unit")
    if not isinstance(pair.get("purpose_note"), str):
        raise ValueError("프레임 쌍의 purpose_note 문자열이 필요합니다.")
    human, g1, similarity = (pair.get(key) for key in ("human", "g1", "similarity"))
    if not all(isinstance(row, dict) for row in (human, g1, similarity)):
        raise ValueError("human, g1, similarity 객체가 필요합니다.")
    required_text(human, "clip_id")
    dataset = required_text(g1, "dataset_id")
    episode = required_text(g1, "episode_id")
    segment = required_text(g1, "segment_id")
    kept = {"human": frame_range(human), "g1": frame_range(g1)}
    frame_rate(human)
    fps = frame_rate(g1)
    required_text(similarity, "metric")
    required_text(similarity, "alignment_method")
    score = similarity.get("score")
    if type(score) not in {int, float} or not math.isfinite(score):
        raise ValueError("유사도 점수는 유한한 숫자여야 합니다.")

    # 뺀 구간은 진단용으로 보존하고 채택된 범위에 겹치면 입력 오류로 처리한다.
    excluded = pair.get("excluded_segments")
    if not isinstance(excluded, list):
        raise ValueError("뺀 구간은 excluded_segments 배열로 전달합니다.")
    for row in excluded:
        if not isinstance(row, dict) or row.get("side") not in ("human", "g1"):
            raise ValueError("뺀 구간은 human 또는 g1의 원본 프레임으로 지정합니다.")
        required_text(row, "reason")
        start, end = frame_range(row)
        kept_start, kept_end = kept[row["side"]]
        if start < kept_end and kept_start < end:
            raise ValueError("뺀 구간이 채택 구간과 겹칩니다.")

    # 해시가 있는 NPZ 또는 기존 팀원 2 인계 Parquet 로더를 재사용한다.
    if "reference" in g1:
        locator = g1["reference"]
        if not isinstance(locator, dict):
            raise ValueError("g1.reference는 path와 sha256을 담는 객체여야 합니다.")
        path = Path(required_text(locator, "path"))
        expected_hash = required_text(locator, "sha256")
        resolved = (workspace / path).resolve()
        if path.is_absolute() or not resolved.is_relative_to(workspace.resolve()):
            raise ValueError("G1 참조 NPZ는 저장소 안의 상대 경로로 지정합니다.")
        reference = load_reference(resolved, joints, expected_hash)
    else:
        reference = load_handoff_reach(
            handoff, episode, joints, dataset_id=dataset, segment_id=segment
        )
    if (reference.dataset_id, reference.episode_id, reference.segment_id) != (
        dataset,
        episode,
        segment,
    ) or ("source_revision" in g1 and reference.revision != g1["source_revision"]):
        raise ValueError("쌍의 G1 식별자 또는 리비전이 참조 자료와 일치하지 않습니다.")

    # DTW 등 비교용 시간 정렬 결과를 제어에 적용하지 않고 원본 G1 프레임만 선택한다.
    start, end = kept["g1"]
    if start < reference.frames[0] or end > reference.frames[-1] + 1 or end - start < 2:
        raise ValueError("채택된 G1 구간은 참조 자료 안의 연속 프레임 2개 이상이어야 합니다.")
    selection = slice(start - int(reference.frames[0]), end - int(reference.frames[0]))
    times = reference.times[selection]
    if not np.allclose(np.diff(times), 1 / fps, rtol=0.01, atol=1e-5):
        raise ValueError("쌍의 G1 FPS가 참조 자료의 원본 시간축과 일치하지 않습니다.")
    return ReferenceTrajectory.from_arrays(
        (dataset, reference.revision, episode, segment, reference.source_sha256),
        reference.frames[selection],
        times,
        reference.positions[selection],
        reference.unit_status,
    )
