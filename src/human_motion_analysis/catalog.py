"""Verify the pinned public catalog and file listings without fetching session data."""

import hashlib
import json
import tomllib
from pathlib import Path
from urllib.request import urlopen


def read(url):
    with urlopen(url, timeout=30) as response:
        return response.read()


def main():
    registry = Path(__file__).resolve().parents[2] / "configs/registry.toml"
    stages = tomllib.loads(registry.read_text(encoding="utf-8"))["stages"]
    spec = next(stage["input"] for stage in stages if stage["id"] == "H01-1")
    repo, rev = spec["repository"], spec["revision"]
    session = spec["session"]
    _, family, code, _ = session.split("/")
    host = "https://huggingface.co"
    raw = read(f"{host}/datasets/{repo}/raw/{rev}/metadata/primitives.json")
    if hashlib.sha256(raw).hexdigest() != spec["catalog_sha256"]:
        raise ValueError("Catalog SHA-256 mismatch")
    tasks = [p for p in json.loads(raw)["primitives"] if p["primitive"] == code]
    if len(tasks) != 1 or tasks[0]["family"] != family:
        raise ValueError("Unexpected task or family")
    tree = f"{host}/api/datasets/{repo}/tree/{rev}/{session}"
    entries = {}
    for suffix in ("", "/motions"):
        for item in json.loads(read(tree + suffix)):
            if item["type"] == "file":
                entries[item["path"]] = item
    sizes = {}
    for name in spec["files"]:
        item = entries[f"{session}/{name}"]
        if item["size"] <= 0:
            raise ValueError(f"Empty file: {name}")
        sizes[name] = item["size"]
    skeleton = entries[f"{session}/motions/skeleton.npz"]
    if skeleton["lfs"]["oid"] != spec["expected_skeleton_sha256"]:
        raise ValueError("Skeleton LFS identifier mismatch")
    print(
        json.dumps(
            {
                "scope": "catalog_only",
                "revision": rev,
                "session": session,
                "task_sessions": tasks[0]["sessions"],
                "bytes": sizes,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
