"""합성 구간 쌍과 합성 관절 궤적으로 프레임 쌍 어댑터를 검사한다."""

import json
from pathlib import Path

import pytest


@pytest.fixture
def match_input(tmp_path):
    """어댑터가 G1 파일을 직접 읽을 수 있도록 별도의 합성 NPZ를 만든다."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("pyarrow")
    from human_motion_analysis.g1_reference import sha256

    fixture = Path(__file__).parent / "fixtures/g1_match_pair.json"
    pair = json.loads(fixture.read_text(encoding="utf-8"))
    g1 = pair["g1"]
    g1["dataset_id"] = "SYNTHETIC_FIXTURE"
    path = tmp_path / "sample.npz"
    frames = np.arange(137, 204)
    np.savez(
        path,
        joint_names=["elbow", "shoulder"],
        joint_positions=np.column_stack((frames / 100, -frames / 100)),
        dataset_id=g1["dataset_id"],
        source_revision=g1["source_revision"],
        source_episode_id=g1["episode_id"],
        segment_id=g1["segment_id"],
        source_sha256="SYNTHETIC_FIXTURE",
        source_frame_index=frames,
        source_timestamps_s=frames / 30,
        position_unit_status="rad",
    )
    g1["reference"] = {"path": path.name, "sha256": sha256(path)}
    return pair, tmp_path


def test_load_match_pair_uses_only_kept_g1_frames(match_input):
    """사람과 G1의 다른 FPS를 보존하며 G1의 관절 순서를 이름으로 바꾼다."""
    from human_motion_analysis.g1_match_pair import load_match_reference

    pair, directory = match_input
    trajectory = load_match_reference(pair, directory, ("shoulder", "elbow"), directory)
    assert trajectory.frames.tolist() == list(range(143, 199))
    assert trajectory.times[0] == 0
    assert trajectory.times[-1] == pytest.approx(55 / 30)
    assert trajectory.positions[0].tolist() == pytest.approx([-1.43, 1.43])
    assert trajectory.velocities[0].tolist() == pytest.approx([-0.3, 0.3])


@pytest.mark.parametrize(
    ("section", "key", "value", "message"),
    [
        ("g1", "start_frame", 136, "연속 프레임"),
        ("g1", "fps", 60, "FPS"),
        ("g1", "segment_id", "wrong", "식별자"),
        ("similarity", "score", float("nan"), "유사도"),
    ],
)
def test_load_match_pair_rejects_inconsistent_input(match_input, section, key, value, message):
    """쌍과 원본 자료의 불일치를 학습 전에 발견한다."""
    from human_motion_analysis.g1_match_pair import load_match_reference

    pair, directory = match_input
    pair[section][key] = value
    with pytest.raises(ValueError, match=message):
        load_match_reference(pair, directory, ("elbow",), directory)


def test_load_match_pair_rejects_overlapping_exclusion(match_input):
    """뺀 프레임을 동시에 G1의 채택 구간에 넣을 수 없다."""
    from human_motion_analysis.g1_match_pair import load_match_reference

    pair, directory = match_input
    pair["excluded_segments"][1]["start_frame"] = 198
    with pytest.raises(ValueError, match="겹칩"):
        load_match_reference(pair, directory, ("elbow",), directory)
