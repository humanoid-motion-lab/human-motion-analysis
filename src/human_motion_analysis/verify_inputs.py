"""Check local H01 files against the reviewed inventory without network access."""

import argparse
import csv
import hashlib
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mosaic-dir", type=Path, required=True)
    parser.add_argument("--robomocap-dir", type=Path)
    args = parser.parse_args()
    sources = tomllib.loads((ROOT / "configs/sources.toml").read_text())
    robo = sources["RoboMoCap"]
    folders = {
        "MOSAIC": args.mosaic_dir,
        "RoboMoCap": args.robomocap_dir
        or Path.home() / "datasets/robomocap" / robo["revision"] / robo["session"],
    }
    expected = {
        (key, spec["session"] + "/" + name): folders[key] / name
        for key, spec in sources.items()
        for name in spec["files"]
    }
    with (ROOT / "reports/data_inventory.csv").open(newline="") as file:
        for row in csv.DictReader(file):
            key, ref = row["source_id"], row["file"]
            path = expected.pop((key, ref), None)
            if path is None or row["version"] != sources[key]["revision"]:
                raise SystemExit(f"Unexpected inventory entry: {key} {ref}")
            if not path.is_file():
                raise SystemExit(f"Missing input: {key} {ref}")
            with path.open("rb") as data:
                actual = hashlib.file_digest(data, "sha256").hexdigest()
            if actual != row["sha256"]:
                raise SystemExit(f"SHA-256 mismatch: {key} {ref}")
            print(f"OK {key} {ref} {actual}")
    if expected:
        raise SystemExit(f"Missing inventory entries: {list(expected)}")


if __name__ == "__main__":
    main()
