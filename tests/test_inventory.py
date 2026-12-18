import csv
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_reviewed_human_inputs():
    sources = tomllib.loads((ROOT / "configs/sources.toml").read_text())
    assert set(sources) == {"MOSAIC", "RoboMoCap"}
    assert sources["MOSAIC"]["session"] == "human/optical_mocap"
    assert sources["MOSAIC"]["g1_reference"] == "G1/optical_mocap"
    expected = {
        (key, spec["session"] + "/" + name)
        for key, spec in sources.items()
        for name in spec["files"]
    }
    with (ROOT / "reports/data_inventory.csv").open(newline="") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == len(expected) == 5
    assert {(r["source_id"], r["file"]) for r in rows} == expected
    for row in rows:
        spec = sources[row["source_id"]]
        assert all(row.values()) and None not in row
        assert row["version"] == spec["revision"]
        assert re.fullmatch("[0-9a-f]{64}", row["sha256"])
        base = f"https://huggingface.co/datasets/{spec['repository']}/blob/{spec['revision']}"
        assert row["source_url"] == f"{base}/{row['file']}"
        assert row["license_url"].startswith("https://")
        if row["file"].endswith("/skeleton.npz"):
            assert row["sha256"] == spec["expected_skeleton_sha256"]


def test_team_workflow():
    stages = tomllib.loads((ROOT / "configs/registry.toml").read_text())["stages"]
    assert [(s["id"], s["after"]) for s in stages] == [
        ("H01", []),
        ("H02", ["H01"]),
        ("H03", ["H02"]),
    ]
