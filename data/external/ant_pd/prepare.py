"""Prepare the CC0 ANT dataset from the versioned OpenNeuro release."""
import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
from pathlib import Path
import re
import time
import urllib.request
import urllib.error

ROOT = Path(__file__).resolve().parent
GIT = "https://raw.githubusercontent.com/OpenNeuroDatasets/ds001907/2.0.3/"
S3 = "https://s3.amazonaws.com/openneuro.org/ds001907/"
DEMO_MD5 = "4f78703f16a4a06a355e9e940406d533"
DEMO_SHA = "efbf6604565a29f05460afc40fe69d69b443972fd605c63943ad8c69aaca1ca4"


def fetch(url):
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=100) as response:
                return response.read()
        except Exception as error:
            if isinstance(error, urllib.error.HTTPError) and error.code == 404:
                raise
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)


def parse_table(data):
    rows = list(csv.reader(io.StringIO(data.decode("utf-8-sig"), newline="")))
    header, records = rows[0], rows[1:]
    if len(records) != 46 or len(set(r[0] for r in records)) != 46:
        raise ValueError("Unexpected participant count")
    result = []
    for row in records:
        def early(key):
            return row[header.index(key)]
        def late(key):
            return row[header.index(key) + len(row) - len(header)]
        subject = early("IDNUM")
        if not re.fullmatch(r"RC4[12]\d{2}", subject):
            raise ValueError("Unexpected participant identifier")
        group = int(late("Group"))
        if group != (1 if subject.startswith("RC41") else 2):
            raise ValueError("Group alignment failed")
        if early("gender") not in ("Male", "Female") or early("handedness") not in ("1", "2"):
            raise ValueError("Demographic alignment failed")
        age = float(early("age_demo"))
        if abs(age - float(late("agevisit"))) > 2:
            raise ValueError("Age alignment failed")
        education = early("education_years")
        education = None if education == "NA" else float(education)
        if not 35 <= age <= 100 or (education is not None and not 5 <= education <= 30):
            raise ValueError("Demographic values out of range")
        moca = float(late("moca_score"))
        raw = float(late("moca_score_unadjusted"))
        adjustment = float(late("moca_education_adjustment"))
        if not (0 <= moca <= 30 and moca == min(30, raw + adjustment)):
            raise ValueError("MoCA alignment failed")
        result.append(dict(subject=subject, age=age, gender=early("gender"),
                           education_years=education, moca=moca, parkinson=int(group == 2)))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, default=ROOT / "raw")
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    args.raw.mkdir(parents=True, exist_ok=True)
    data = fetch(S3 + "demographics.csv")
    if hashlib.md5(data).hexdigest() != DEMO_MD5 or hashlib.sha256(data).hexdigest() != DEMO_SHA:
        raise ValueError("Demographics checksum mismatch")
    records = parse_table(data)
    manifest_path = ROOT / "images.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else None
    def download(record):
        subject = record["subject"]
        path = f"sub-{subject}/ses-1/anat/sub-{subject}_ses-1_T1w.nii.gz"
        pointer = fetch(GIT + path).decode()
        match = re.search(r"MD5E-s(\d+)--([a-f0-9]{32})\.nii\.gz", pointer)
        if not match:
            raise ValueError("Missing versioned annex checksum")
        size, md5 = int(match[1]), match[2]
        if manifest is not None and manifest.get(path) != {"size": size, "md5": md5}:
            raise ValueError("Manifest mismatch")
        dest = args.raw / (subject + ".nii.gz")
        if dest.exists():
            content = dest.read_bytes()
        else:
            snapshot_path = path.replace("/", ":")
            content = fetch("https://openneuro.org/crn/datasets/ds001907/snapshots/2.0.3/files/" + snapshot_path)
        if len(content) != size or hashlib.md5(content).hexdigest() != md5:
            raise ValueError("MRI checksum mismatch")
        dest.write_bytes(content)
        print(subject + " verified", flush=True)
        return path, {"size": size, "md5": md5}
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        images = dict(pool.map(download, records))
    if manifest is None:
        manifest_path.write_text(json.dumps(images, indent=2, sort_keys=True) + "\n")
    (args.raw / "clinical.json").write_text(json.dumps(records, indent=2) + "\n")
    print(f"Verified {len(records)} participants and first-session T1 scans")


if __name__ == "__main__":
    main()
