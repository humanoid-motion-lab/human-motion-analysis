import csv
from pathlib import Path

URLS = ("source_url", "format_url", "license_url", "access_url")


def valid(rows):
    return len(rows) == len({r["source_id"] for r in rows}) and all(
        None not in r
        and all(r.values())
        and all(r[key].startswith("https://") for key in URLS)
        for r in rows
    )


def test_inventory():
    path = Path(__file__).resolve().parents[1] / "reports" / "data_inventory.csv"
    with path.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    assert {"AMASS", "BABEL", "GRAB", "100STYLE", "HOLD", "DASIG"} <= {r["source_id"] for r in rows}
    assert valid(rows)
    for row in rows:
        assert row["unverified"] and row["original_terms"] and row["derivative_terms"]
        if row["raw_sha256"] == "UNKNOWN":
            assert row["status"] == "BLOCKED"


def test_inventory_synthetic_fixture():
    row = dict.fromkeys(URLS, "https://example.invalid/")
    row["source_id"] = "SYNTHETIC_FIXTURE"
    assert valid([row])
    assert not valid([row, row])
    assert not valid([dict(row, license_url="")])


def test_primary_input():
    import tomllib

    root = Path(__file__).resolve().parents[1]
    stages = tomllib.loads((root / "configs/registry.toml").read_text())["stages"]
    spec = next(stage["input"] for stage in stages if stage["id"] == "H01-1")
    with (root / "reports/data_inventory.csv").open(encoding="utf-8", newline="") as file:
        sources = {row["source_id"]: row for row in csv.DictReader(file)}
    row = sources[spec["source_id"]]
    assert spec["source_id"] == "RoboMoCap"
    assert row["source_url"] == f"https://huggingface.co/datasets/{spec['repository']}"
    assert row["version_basis"] == spec["revision"]
    assert row["link"] == spec["session"]
    assert row["access_url"] == f"{row['source_url']}/tree/{spec['revision']}/{spec['session']}"
    assert set(spec["files"]) == {"meta.json", "annotations.json", "motions/skeleton.npz"}
