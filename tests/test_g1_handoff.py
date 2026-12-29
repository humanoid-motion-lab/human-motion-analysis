"""SYNTHETIC_FIXTURE 인계 ZIP의 보관 및 참조 경로 처리를 검증한다."""

import json
from zipfile import ZipFile

import pytest


def test_stage_zip_preserves_pair_and_checks_reference(tmp_path):
    """ZIP 사본은 유지하고 학습용 JSON에만 보관한 참조의 경로를 넣는다."""
    pytest.importorskip("numpy")
    pytest.importorskip("pyarrow")
    from human_motion_analysis.g1_handoff import stage_zip_pair
    from human_motion_analysis.g1_reference import sha256

    intake = tmp_path / "intake"
    intake.mkdir()
    reference = tmp_path / "example.npz"
    reference.write_bytes(b"SYNTHETIC_FIXTURE")
    raw = json.dumps(
        {
            "provenance": "SYNTHETIC_FIXTURE",
            "g1": {"reference": {"path": "npz/example.npz", "sha256": sha256(reference)}},
        }
    )
    source = tmp_path / "input.zip"
    with ZipFile(source, "w") as archive:
        archive.writestr("delivery/match_pair.json", raw)
        archive.write(reference, "delivery/npz/example.npz")
        archive.writestr("delivery/other.txt", "SYNTHETIC_FIXTURE")
    before = sha256(source)

    staged = stage_zip_pair(source, intake, tmp_path)
    assert json.loads(staged.read_text())["g1"]["reference"]["path"] == "intake/reference.npz"
    assert (intake / "original-match_pair.json").read_text() == raw
    assert sha256(intake / "reference.npz") == sha256(reference)
    assert not (intake / "other.txt").exists()
    assert sha256(source) == before


def test_stage_zip_stops_for_incorrect_reference_hash(tmp_path):
    """구간 쌍이 지정한 참조 해시가 틀리면 학습용 JSON을 만들지 않는다."""
    pytest.importorskip("numpy")
    pytest.importorskip("pyarrow")
    from human_motion_analysis.g1_handoff import stage_zip_pair

    source = tmp_path / "input.zip"
    with ZipFile(source, "w") as archive:
        archive.writestr(
            "match_pair.json",
            json.dumps(
                {
                    "provenance": "SYNTHETIC_FIXTURE",
                    "g1": {"reference": {"path": "example.npz", "sha256": "0" * 64}},
                }
            ),
        )
        archive.writestr("example.npz", "SYNTHETIC_FIXTURE")
    with pytest.raises(ValueError, match="SHA-256"):
        stage_zip_pair(source, tmp_path, tmp_path)
    assert not (tmp_path / "match_pair.json").exists()


def test_viewer_auto_uses_graphics_only_when_available(monkeypatch):
    """자동 모드는 데스크톱을 확인하고 강제 화면 모드는 오류를 알려 준다."""
    pytest.importorskip("numpy")
    pytest.importorskip("pyarrow")
    from human_motion_analysis import g1_handoff

    monkeypatch.setattr(g1_handoff, "desktop_available", lambda: True)
    assert g1_handoff.resolve_live_viewer(None) is True
    assert g1_handoff.resolve_live_viewer(False) is False
    monkeypatch.setattr(g1_handoff, "desktop_available", lambda: False)
    assert g1_handoff.resolve_live_viewer(None) is False
    with pytest.raises(ValueError, match="MuJoCo 창"):
        g1_handoff.resolve_live_viewer(True)
