"""Extract EEG features and train the on004504 participant-level baseline."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPOSITORY_ROOT = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.services.eeg.dataset import build_feature_table
from app.services.eeg.model import train_evaluate


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data-dir", type=Path,
        default=REPOSITORY_ROOT / "data" / "external" / "on004504",
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=BACKEND_ROOT / "models" / "eeg" / "on004504",
    )
    parser.add_argument("--window-seconds", type=float, default=10.0)
    parser.add_argument("--test-size", type=float, default=0.25)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--include-derivatives", action="store_true")
    args = parser.parse_args()

    table = build_feature_table(
        args.data_dir,
        window_seconds=args.window_seconds,
        include_derivatives=args.include_derivatives,
    )
    feature_path = args.output_dir / "participant_features.csv"
    args.output_dir.mkdir(parents=True, exist_ok=True)
    table.to_csv(feature_path, index=False)
    metrics = train_evaluate(
        table, args.output_dir, test_size=args.test_size, random_state=args.seed,
    )
    print(json.dumps(metrics, indent=2, ensure_ascii=False))
    print(f"Participant feature table: {feature_path}")
    print(f"Model artifact: {args.output_dir / 'eeg_on004504_logreg.joblib'}")


if __name__ == "__main__":
    main()
