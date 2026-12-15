"""Download the pinned public release, verifying each SHA-256 before use."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import time
import urllib.request

ROOT = Path(__file__).resolve().parent


def download(asset, destination):
    path = destination / asset["name"]
    def valid(data):
        return len(data) == asset["size"] and hashlib.sha256(data).hexdigest() == asset["sha256"]
    if path.exists() and valid(path.read_bytes()):
        return path.name
    for attempt in range(5):
        try:
            request = urllib.request.Request(asset["url"], headers={"User-Agent": "NeuroPredict-research/1.0"})
            with urllib.request.urlopen(request, timeout=100) as response:
                data = response.read()
            if not valid(data):
                raise ValueError("Size or checksum mismatch")
            path.write_bytes(data)
            return path.name
        except Exception:
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError("Unreachable")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--destination", type=Path, default=ROOT / "raw")
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=True)
    assets = json.loads((ROOT / "assets.json").read_text())
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(download, a, args.destination) for a in assets]
        for i, future in enumerate(as_completed(futures), 1):
            future.result()
            if i % 10 == 0 or i == len(assets):
                print(f"{i}/{len(assets)} verified", flush=True)


if __name__ == "__main__":
    main()
