"""Verify immutable upload package or downloaded completed run without deserialization."""
import argparse
import hashlib
import json
from pathlib import Path

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def checked_path(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError(f"Missing or unsafe path: {name}")
    return path

def verify_package(root, allow_runs=False):
    root = Path(root).resolve()
    entries = json.loads((root / "PACKAGE_MANIFEST.json").read_text(encoding="utf-8"))["files"]
    actual = set()
    for file in root.rglob("*"):
        if not file.is_file():
            continue
        rel = file.relative_to(root)
        if rel.as_posix() == "PACKAGE_MANIFEST.json" or "__pycache__" in rel.parts:
            continue
        if allow_runs and rel.parts[0] == "runs":
            continue
        actual.add(rel.as_posix())
    if actual != set(entries):
        raise ValueError(f"Inventory differs: missing={set(entries)-actual}, extra={actual-set(entries)}")
    for name, spec in entries.items():
        path = checked_path(root, name)
        if path.stat().st_size != spec["bytes"] or sha(path) != spec["sha256"]:
            raise ValueError(f"Integrity failure: {name}")
    print(f"Verified {len(entries)} immutable files ({sum(s['bytes'] for s in entries.values()):,} bytes), plus inventory manifest.")

def verify_run(root):
    root = Path(root).resolve()
    final = json.loads((root / "final_completed.json").read_text(encoding="utf-8"))
    if sha(checked_path(root, "selection.json")) != final["selection_sha256"]:
        raise ValueError("Selection integrity failure")
    for name, digest in final["sha256"].items():
        if sha(checked_path(root, name)) != digest:
            raise ValueError(f"Run integrity failure: {name}")
    export = json.loads((root / "export/manifest.json").read_text(encoding="utf-8"))
    for name, digest in export["sha256"].items():
        if sha(checked_path(root, "export/" + name)) != digest:
            raise ValueError(f"Export integrity failure: {name}")
    selection = json.loads((root / "selection.json").read_text(encoding="utf-8"))
    for candidate in selection["all_candidates"]:
        name = candidate["name"]
        marker = json.loads(checked_path(root, f"candidates/{name}/completed.json").read_text(encoding="utf-8"))
        if marker != candidate or sha(checked_path(root, f"candidates/{name}/model.joblib")) != candidate["sha256"]:
            raise ValueError(f"Candidate integrity failure: {name}")
    print("Verified completed final run, selection, candidate artifacts, and export checksums.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--allow-runs", action="store_true")
    parser.add_argument("--run", type=Path)
    args = parser.parse_args()
    if args.run:
        verify_run(args.run)
    else:
        verify_package(args.root, args.allow_runs)
