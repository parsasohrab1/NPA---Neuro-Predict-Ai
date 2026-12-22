"""Research-only reproducible training entry point."""
import argparse
import json
import logging
import sys
from pathlib import Path
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.training import ModelTrainer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv-file", required=True, type=Path)
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--learning-rate", type=float, default=0.001)
    parser.add_argument("--weight-decay", type=float, default=1e-5)
    parser.add_argument("--patience", type=int, default=10)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--val-ratio", type=float, default=0.15)
    parser.add_argument("--test-ratio", type=float, default=0.15)
    parser.add_argument("--model-dir", type=Path, default=Path("models"))
    args = parser.parse_args()
    if not args.csv_file.is_file():
        parser.error("CSV file does not exist")
    if not (0 < args.val_ratio < 1 and 0 < args.test_ratio < 1 and args.val_ratio + args.test_ratio < 1):
        parser.error("Invalid split ratios")
    if args.epochs < 1 or args.patience < 1 or args.learning_rate <= 0 or args.weight_decay < 0:
        parser.error("Invalid training hyperparameters")
    logging.basicConfig(level=logging.INFO)
    run_dir = args.model_dir / datetime.now(timezone.utc).strftime("research_%Y%m%dT%H%M%S_%fZ")
    run_dir.mkdir(parents=True, exist_ok=False)
    trainer = ModelTrainer()
    trainer.models_dir = run_dir
    train, val, test = trainer.prepare_data(str(args.csv_file), test_size=args.test_ratio, val_size=args.val_ratio, random_seed=args.seed)
    result = trainer.train(train, val, epochs=args.epochs, learning_rate=args.learning_rate, weight_decay=args.weight_decay, early_stopping_patience=args.patience, save_best=False, seed=args.seed)
    test_metrics = trainer.validate(test)
    metadata = {"research_only": True, "external_validation": False, "training": result, "internal_test": test_metrics, "parameters": {k: v for k, v in vars(args).items() if k != "csv_file" and k != "model_dir"}}
    trainer.save_model("model.pth", metadata=metadata)
    (run_dir / "evaluation.json").write_text(json.dumps(metadata, indent=2, allow_nan=False), encoding="utf-8")
    print(f"Research artifacts: {run_dir}")


if __name__ == "__main__":
    main()
