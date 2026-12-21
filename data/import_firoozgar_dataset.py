#!/usr/bin/env python3
"""Download and safely unpack the Firoozgar Hospital Alzheimer MRI cohort.

Source: Mendeley Data, DOI 10.17632/kcjt4v658x.2, CC BY 4.0.
The archive is stored locally under data/raw and is not committed to Git.
"""
from __future__ import annotations

import argparse
import shutil
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "firoozgar_alzheimer"
URL = "https://data.mendeley.com/public-api/zip/kcjt4v658x/download/2"
ARCHIVE = OUT / "firoozgar_mri_v2.zip"


def safe_extract(archive: Path, destination: Path) -> None:
    root = destination.resolve()
    with zipfile.ZipFile(archive) as zf:
        bad = zf.testzip()
        if bad:
            raise RuntimeError(f"Corrupt ZIP member: {bad}")
        for member in zf.infolist():
            target = (destination / member.filename).resolve()
            if target != root and root not in target.parents:
                raise RuntimeError(f"Unsafe archive path: {member.filename}")
        zf.extractall(destination)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-download", action="store_true", help="Extract an already downloaded archive")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    if not args.skip_download:
        temp = ARCHIVE.with_suffix(".zip.part")
        request = urllib.request.Request(URL, headers={"User-Agent": "NeuroPredict-AI/1.0"})
        total = 0
        with urllib.request.urlopen(request, timeout=120) as response, temp.open("wb") as stream:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                stream.write(chunk)
                total += len(chunk)
                print(f"Downloaded {total / (1024 * 1024):.1f} MiB", flush=True)
        if total < 1024:
            raise RuntimeError("Mendeley response is unexpectedly small; refusing to extract.")
        temp.replace(ARCHIVE)

    if not ARCHIVE.exists():
        raise FileNotFoundError(ARCHIVE)
    safe_extract(ARCHIVE, OUT)
    files = [p for p in OUT.rglob("*") if p.is_file() and p != ARCHIVE]
    print(f"Extracted {len(files)} files under {OUT}")
    for path in files[:30]:
        print(f"{path.relative_to(ROOT)}\t{path.stat().st_size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
