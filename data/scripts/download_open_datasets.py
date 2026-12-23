#!/usr/bin/env python3
"""Download openly accessible neuroimaging datasets (no application/request workflow).

Examples:
  python data/scripts/download_open_datasets.py --dataset all
  python data/scripts/download_open_datasets.py --dataset alzheimer
  python data/scripts/download_open_datasets.py --dataset parkinson-lhsc
  python data/scripts/download_open_datasets.py --dataset parkinson-rest

Large MRI files are downloaded to data/raw/ and are intentionally not committed to Git.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
MENDELEY_ID = "3r8hw8wmmk"
MENDELEY_VERSION = "1"

def download_alzheimer() -> None:
    """Download 6,400 preprocessed Alzheimer MRI images (CC BY 4.0)."""
    out = RAW / "alzheimer_mri_preprocessed"
    out.mkdir(parents=True, exist_ok=True)
    api = f"https://data.mendeley.com/public-api/datasets/{MENDELEY_ID}/versions/{MENDELEY_VERSION}/files"
    req = Request(api, headers={"User-Agent": "NPA-Neuro-Predict-AI/1.0"})
    with urlopen(req, timeout=60) as response:
        payload = json.load(response)
    files = payload if isinstance(payload, list) else payload.get("files", [])
    if not files:
        raise RuntimeError("Mendeley API returned no files; check the dataset record/API response.")
    for item in files:
        file_id = item.get("id") or item.get("file_id")
        name = item.get("filename") or item.get("name") or f"{file_id}.bin"
        if not file_id:
            continue
        target = out / Path(name).name
        if target.exists() and target.stat().st_size:
            print(f"Already present: {target}")
            continue
        url = f"https://data.mendeley.com/public-files/datasets/{MENDELEY_ID}/files/{file_id}/file"
        print(f"Downloading {name} ...")
        req = Request(url, headers={"User-Agent": "NPA-Neuro-Predict-AI/1.0"})
        with urlopen(req, timeout=120) as response, target.open("wb") as stream:
            shutil.copyfileobj(response, stream)
    print(f"Alzheimer dataset saved under: {out}")

def download_openneuro(dataset_id: str, folder: str) -> None:
    """Download a public OpenNeuro BIDS dataset via anonymous S3 access."""
    if not shutil.which("aws"):
        raise RuntimeError("AWS CLI is required for OpenNeuro downloads. Install it: https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html")
    destination = RAW / folder
    destination.mkdir(parents=True, exist_ok=True)
    command = [
        "aws", "s3", "sync", "--no-sign-request",
        f"s3://openneuro.org/{dataset_id}", str(destination),
    ]
    print("Running:", " ".join(command))
    subprocess.run(command, check=True)
    print(f"OpenNeuro {dataset_id} saved under: {destination}")

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", choices=["all", "alzheimer", "parkinson-lhsc", "parkinson-rest"], default="all")
    args = parser.parse_args()
    jobs = {
        "alzheimer": download_alzheimer,
        "parkinson-lhsc": lambda: download_openneuro("ds004471", "parkinson_ds004471"),
        "parkinson-rest": lambda: download_openneuro("ds005892", "parkinson_ds005892"),
    }
    selected = list(jobs) if args.dataset == "all" else [args.dataset]
    for name in selected:
        try:
            jobs[name]()
        except Exception as exc:
            print(f"ERROR downloading {name}: {exc}", file=sys.stderr)
            return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
