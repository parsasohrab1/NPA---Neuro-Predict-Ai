"""Verify and load UCI research datasets without fabricating clinical features."""
import argparse
import hashlib
import json
from pathlib import Path
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
MANIFEST = json.loads((ROOT / "manifest.json").read_text())


def verify(name):
    entry = MANIFEST[name]
    path = ROOT / entry["file"]
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != entry["sha256"]:
        raise ValueError(f"{name}: archive checksum mismatch")
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None or entry["member"] not in archive.namelist():
            raise ValueError(f"{name}: invalid archive")
    return path


def load(name):
    import pandas as pd
    entry = MANIFEST[name]
    with zipfile.ZipFile(verify(name)) as archive, archive.open(entry["member"]) as stream:
        frame = pd.read_csv(stream)
    if name == "darwin":
        groups = frame.pop("ID")
        target = frame.pop("class").map({"P": 1, "H": 0})
    elif name == "parkinsons":
        groups = frame.pop("name").str.rsplit("_", n=1).str[0]
        target = frame.pop("status")
    else:
        groups = frame.pop("subject#")
        target = frame[["motor_UPDRS", "total_UPDRS"]].copy()
        frame = frame.drop(columns=["motor_UPDRS", "total_UPDRS"])
    if len(frame) != entry["rows"] or groups.nunique() != entry["subjects"]:
        raise ValueError(f"{name}: unexpected row or subject count")
    if target.isna().to_numpy().any():
        raise ValueError(f"{name}: missing target")
    return frame.apply(pd.to_numeric, errors="raise"), target, groups


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--download", action="store_true", help="Download missing archives from UCI")
    args = parser.parse_args()
    for name, entry in MANIFEST.items():
        path = ROOT / entry["file"]
        if args.download and not path.exists():
            with urllib.request.urlopen(entry["url"], timeout=90) as response:
                data = response.read()
            if hashlib.sha256(data).hexdigest() != entry["sha256"]:
                raise ValueError(f"{name}: downloaded checksum mismatch")
            path.write_bytes(data)
        verify(name)
        x, y, groups = load(name)
        print(f"{name}: {len(x)} rows, {groups.nunique()} subjects, {x.shape[1]} features")


if __name__ == "__main__":
    main()
