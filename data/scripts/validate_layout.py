"""Validate tracked artifact paths and blob identities without reading patient data."""
import argparse
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def index_entries(root):
    output = subprocess.check_output(["git", "ls-files", "--stage", "-z"], cwd=root)
    entries = {}
    for record in output.decode("utf-8").split("\0"):
        if not record:
            continue
        metadata, path = record.split("\t", 1)
        mode, sha, stage = metadata.split()
        if stage != "0":
            raise ValueError(f"Unmerged index entry: {path}")
        entries[path] = {"sha": sha, "mode": mode}
    return entries


def tree_entries(tree):
    if tree.get("truncated"):
        raise ValueError("Cannot validate a truncated tree")
    return {entry["path"]: entry for entry in tree["tree"] if entry["type"] == "blob"}


def validate(catalog, tracked, registry, laboratory):
    errors = []
    fixtures = catalog["fixtures"]
    aliases = {}
    destinations = set()
    for fixture in fixtures:
        old, new = fixture["legacy_path"], fixture["path"]
        if old in aliases or new in destinations:
            errors.append(f"Duplicate fixture mapping: {new}")
        aliases[old] = new
        destinations.add(new)
        if old in tracked:
            errors.append(f"Obsolete tracked path: {old}")
        if not new.startswith("data/synthetic/"):
            errors.append(f"Unexpected fixture location: {new}")
    for artifact in [*fixtures, *catalog["retained"]["model_artifacts"]]:
        path = artifact["path"]
        entry = tracked.get(path, {})
        if entry.get("sha") != artifact["git_blob_sha"] or entry.get("mode") != artifact["mode"]:
            errors.append(f"Missing or changed snapshot blob: {path}")
        if "size" in entry and entry["size"] != artifact["bytes"]:
            errors.append(f"Snapshot size differs: {path}")
    for group in catalog["groups"]:
        paths = {f["path"] for f in fixtures if f["path"].startswith(group["path"])}
        if len(paths) != group["count"]:
            errors.append(f"Catalog group count differs: {group['path']}")
        total = sum(f["bytes"] for f in fixtures if f["path"] in paths)
        if total != group["bytes"]:
            errors.append(f"Catalog group bytes differ: {group['path']}")
        if {path for path in tracked if path.startswith(group["path"]) and path.endswith((".csv", ".npy"))} - paths:
            errors.append(f"Uncatalogued CSV/array in {group['path']}")
        if any(path.startswith(group["legacy_prefix"]) for path in tracked):
            errors.append(f"Legacy directory still tracked: {group['legacy_prefix']}")
    if any(path.startswith("data/local/") for path in tracked):
        errors.append("Local collection/export output must not be tracked")
    raw_count = sum(path.startswith("data/raw/") for path in tracked)
    if raw_count != catalog["retained"]["raw_research_metadata_files"]:
        errors.append("Raw research inventory changed; review provenance and catalog")
    evidence_source = laboratory.get("source_csv")
    if aliases.get(evidence_source, evidence_source) not in destinations:
        errors.append("Historical laboratory evidence source cannot be resolved")
    for path in (laboratory.get("checkpoint"), laboratory.get("drift_reference"), registry.get("laboratory_model", {}).get("model_path")):
        if not path or path not in tracked:
            errors.append("Missing referenced laboratory artifact")
    if laboratory.get("not_clinical_validation") is not True:
        errors.append("Laboratory evidence must retain non-clinical scope")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tree-json", type=Path, help="Optional complete Git tree metadata for offline review")
    args = parser.parse_args()
    catalog = json.loads((ROOT / "data/catalog.json").read_text())
    registry = json.loads((ROOT / "models/registry.json").read_text())
    laboratory = json.loads((ROOT / "models/validation/laboratory_trl4.json").read_text())
    tracked = tree_entries(json.loads(args.tree_json.read_text())) if args.tree_json else index_entries(ROOT)
    errors = validate(catalog, tracked, registry, laboratory)
    for error in errors:
        print(f"ERROR: {error}")
    print(f"{len(catalog['fixtures'])} relocated fixtures, {len(catalog['retained']['model_artifacts'])} existing model artifacts, {len(errors)} errors")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
