"""Fetch only the approved RoboMoCap LM01 sample outside the repository."""

import argparse
import hashlib
import json
import tomllib
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
FILES = {"meta.json", "annotations.json", "motions/skeleton.npz"}


def verify(name, data, spec):
    digest = hashlib.sha256(data).hexdigest()
    if name.endswith(".npz"):
        if digest != spec["expected_skeleton_sha256"]:
            raise ValueError(f"SHA-256 mismatch: {name}")
    else:
        header = f"blob {len(data)}\0".encode()
        if (
            hashlib.sha1(header + data, usedforsecurity=False).hexdigest()
            != spec["git_blob_ids"][name]
        ):
            raise ValueError(f"Git blob mismatch: {name}")
        if not json.loads(data):
            raise ValueError(f"Empty metadata: {name}")
    return digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Only list URLs and destinations")
    args = parser.parse_args()
    stages = tomllib.loads((ROOT / "configs/registry.toml").read_text())["stages"]
    spec = next(s["input"] for s in stages if s["id"] == "H01-1")
    rev, session = spec["revision"], spec["session"]
    if set(spec["files"]) != FILES or spec["repository"] != "BitRobot/robomocap":
        raise ValueError("Unexpected sample configuration")
    folder = Path.home() / "datasets" / "robomocap"
    base = folder / rev / session
    if base.resolve().is_relative_to(ROOT) or not base.resolve().is_relative_to(folder.resolve()):
        raise ValueError("Choose storage outside Git under ~/datasets/robomocap")
    for name in spec["files"]:
        url = f"https://huggingface.co/datasets/{spec['repository']}/resolve/{rev}/{session}/{name}"
        target = base / name
        if not target.resolve().is_relative_to(base.resolve()):
            raise ValueError("Unexpected target path")
        if args.dry_run:
            print(f"{url}?download=true -> {target}")
            continue
        if target.exists():
            data = target.read_bytes()
        else:
            with urlopen(url + "?download=true", timeout=90) as response:
                data = response.read()
        digest = verify(name, data, spec)
        if not target.exists():
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=target.parent) as tmp:
                tmp.write(data)
                tmp.flush()
                target.hardlink_to(tmp.name)
        print(f"{digest}  {target}")


if __name__ == "__main__":
    main()
