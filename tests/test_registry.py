import tomllib
from pathlib import Path


def test_bootstrap_registry():
    path = Path(__file__).resolve().parents[1] / "configs" / "registry.toml"
    with path.open("rb") as config:
        stages = tomllib.load(config)["stages"]
    seen = set()
    for stage in stages:
        assert stage["id"] not in seen
        assert stage["status"] in {
            "READY", "NOT_STARTED", "IN_PROGRESS", "BLOCKED", "IN_REVIEW", "COMPLETE"
        }
        assert set(stage["after"]) <= seen
        assert stage["outputs"]
        seen.add(stage["id"])
    assert seen
