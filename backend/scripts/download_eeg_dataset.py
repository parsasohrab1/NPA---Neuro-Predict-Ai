"""Download the public NEMAR on004504 EEG dataset outside Git version control."""
from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data-root", type=Path,
        default=REPOSITORY_ROOT / "data" / "external",
        help="Directory in which NEMAR creates the on004504 folder.",
    )
    parser.add_argument(
        "--derivatives", action="store_true",
        help="Also download the preprocessed derivatives (larger download).",
    )
    parser.add_argument(
        "--subjects", nargs="+",
        help="Optional BIDS subject IDs, e.g. sub-001 sub-002.",
    )
    args = parser.parse_args()
    args.data_root.mkdir(parents=True, exist_ok=True)
    command = ["nemar", "dataset", "download", "on004504"]
    if args.derivatives:
        command.append("--derivatives")
    if args.subjects:
        command.extend(["--subjects", ",".join(args.subjects)])
    print("Running:", " ".join(command))
    print("Dataset destination:", args.data_root / "on004504")
    subprocess.run(command, cwd=args.data_root, check=True)

if __name__ == "__main__":
    main()
