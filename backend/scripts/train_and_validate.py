#!/usr/bin/env python3
"""
Training and Validation Script
اسکریپت کامل برای آموزش و اعتبارسنجی مدل

End-to-end pipeline: patient-level split -> (optional) cross-validation ->
class-weighted deep model training -> baseline comparison -> clinical
validation with calibration/subgroup fairness -> inactive experiment registry.
No training run changes the serving registry or drift reference. Every stage logs why it made the call it made, so a
reviewer can audit a run without re-deriving it from raw numbers.
"""
import sys
import argparse
from pathlib import Path
import logging
import math
from datetime import datetime, timezone
from uuid import uuid4

import pandas as pd

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.training.trainer import ModelTrainer
from app.services.training.validator import ClinicalValidator
from app.services.training.baseline_trainer import BaselineTrainer
from app.services.training.model_registry import ModelRegistry
from app.services.feature_preprocessing import CLINICAL_DEFAULTS, checkpoint_digest

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description='Train and validate NeuroPredict-AI model')
    parser.add_argument('--data', type=str, required=True,
                       help='Path to training data CSV file')
    parser.add_argument('--epochs', type=int, default=100,
                       help='Number of training epochs')
    parser.add_argument('--lr', type=float, default=0.001,
                       help='Learning rate')
    parser.add_argument('--batch-size', type=int, default=32,
                       help='Batch size')
    parser.add_argument('--output-dir', type=str, default=None,
                       help='Research output base within repository models/local (default: models/local/research)')
    parser.add_argument('--data-kind', required=True, choices=['synthetic', 'research'],
                        help='Declare source scope; neither can activate a model')
    parser.add_argument('--data-source', required=True, help='Non-identifying dataset release or fixture name')
    parser.add_argument('--early-stopping', type=int, default=10,
                       help='Early stopping patience')
    parser.add_argument('--seed', type=int, default=42,
                       help='Random seed')
    parser.add_argument('--cross-validate', action='store_true',
                       help='Exploratory k-fold cross-validation on locked training participants only')
    parser.add_argument('--n-folds', type=int, default=5,
                       help='Number of folds for --cross-validate')
    parser.add_argument('--baseline-margin', type=float, default=0.02,
                       help='Minimum AUC-ROC margin the deep model must beat the best '
                            'classical baseline by to be considered justified')
    parser.add_argument('--force-activate', action='store_true',
                       help=argparse.SUPPRESS)

    args = parser.parse_args()
    if args.force_activate:
        parser.error("--force-activate is prohibited in research mode")
    if (args.epochs < 1 or args.batch_size < 2 or not math.isfinite(args.lr)
            or args.lr <= 0 or args.early_stopping < 1 or not 0 <= args.baseline_margin <= 1):
        parser.error("Invalid training parameters")
    if not args.data_source.strip():
        parser.error("Data source description must not be blank")
    data_path = Path(args.data).resolve(strict=True)
    root = Path(__file__).resolve().parents[2]
    allowed_output = (root / "models" / "local").resolve()
    output_base = Path(args.output_dir).resolve() if args.output_dir else allowed_output / "research"
    if not output_base.is_relative_to(allowed_output):
        parser.error("Research outputs must remain under models/local")
    if args.data_kind == "research":
        demo_roots = [root / "data" / "synthetic", root / "data" / "local" / "collection"]
        if any(data_path.is_relative_to(path.resolve()) for path in demo_roots):
            parser.error("Known generated/mixed collection inputs cannot be labelled research data")
        frame = pd.read_csv(data_path, dtype={"patient_id": "string"})
        required = set(CLINICAL_DEFAULTS) - {"gender_encoded"}
        if not required.issubset(frame) or frame[list(required)].isna().any().any():
            parser.error("Research dual-output model requires all structured features; use a task-specific pipeline for acoustic data")
        if "gender_encoded" in frame:
            if not frame["gender_encoded"].isin([0, 1]).all():
                parser.error("Invalid gender encoding")
        elif "gender" not in frame or not frame["gender"].astype("string").str.strip().str.lower().isin(["male", "female", "m", "f"]).all():
            parser.error("Explicit supported gender encoding required")

    logger.info("=" * 80)
    logger.info("NeuroPredict-AI Model Training and Validation")
    logger.info("=" * 80)
    logger.info("Data source: %s (%s)", args.data_source, args.data_kind)
    logger.info(f"Epochs: {args.epochs}")
    logger.info(f"Learning rate: {args.lr}")
    logger.info(f"Batch size: {args.batch_size}")
    logger.info(f"Seed: {args.seed}")
    logger.info("")

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8]
    output_dir = output_base / timestamp
    output_dir.mkdir(parents=True, exist_ok=False)
    dataset_sha256 = checkpoint_digest(data_path)
    trainer = ModelTrainer(input_dim=50, hidden_dims=[256, 128, 64], models_dir=output_dir)
    # Lock train/validation/test before CV; no holdout row influences exploratory CV.
    train_loader, val_loader, test_loader = trainer.prepare_data(
        data_path=str(data_path), test_size=0.2, val_size=0.1,
        random_seed=args.seed, batch_size=args.batch_size,
    )
    cv_summary = None
    if args.cross_validate:
        cv_trainer = ModelTrainer(input_dim=50, hidden_dims=[256, 128, 64], models_dir=output_dir)
        cv_summary = cv_trainer.cross_validate(
            data_path=str(data_path), n_splits=args.n_folds,
            epochs=min(args.epochs, 30), learning_rate=args.lr, random_seed=args.seed,
            training_rows=trainer.training_rows, batch_size=args.batch_size,
        )
    if checkpoint_digest(data_path) != dataset_sha256:
        raise RuntimeError("Dataset changed during partitioning/CV; aborting training")
    logger.info("Patient split counts: %s", trainer.split_patient_counts)

    # --- Deep model: class-weighted training (see ModelTrainer._weighted_bce) ---
    logger.info("Creating model architecture...")
    trainer.create_model()

    logger.info("Starting training...")
    training_results = trainer.train(
        train_loader=train_loader, val_loader=val_loader,
        epochs=args.epochs, learning_rate=args.lr,
        early_stopping_patience=args.early_stopping, save_best=True, seed=args.seed,
    )
    logger.info("Training completed!")
    logger.info(f"Best validation metrics: {training_results['best_metrics']}")

    # --- Baseline comparison, on the exact same split (see BaselineTrainer) ---
    logger.info("Training classical baselines (Logistic Regression, Random Forest) for comparison...")
    train_features = train_loader.dataset.features.numpy()
    train_alz_labels = train_loader.dataset.labels_alzheimer.numpy().astype(int)
    train_park_labels = train_loader.dataset.labels_parkinson.numpy().astype(int)
    test_features = test_loader.dataset.features.numpy()
    test_alz_labels = test_loader.dataset.labels_alzheimer.numpy().astype(int)
    test_park_labels = test_loader.dataset.labels_parkinson.numpy().astype(int)

    baseline_trainer = BaselineTrainer(random_seed=args.seed)
    baseline_alzheimer = baseline_trainer.fit_and_evaluate(
        train_features, train_alz_labels, test_features, test_alz_labels, disease_name="alzheimer"
    )
    baseline_parkinson = baseline_trainer.fit_and_evaluate(
        train_features, train_park_labels, test_features, test_park_labels, disease_name="parkinson"
    )

    # --- Clinical validation: operating threshold, calibration, subgroup fairness ---
    logger.info("Validating on test set...")
    validator = ClinicalValidator()
    validation_results = validator.validate_model(
        model=trainer.model, test_loader=test_loader, device=trainer.device,
        subgroup_features=trainer.test_subgroups or None,
    )

    # Comparison must use the SAME test-set AUC the deep model was just judged
    # on, or the "justified" verdict is meaningless.
    justification = {
        'alzheimer': BaselineTrainer.deep_model_justified(
            validation_results['alzheimer']['auc_roc'], baseline_alzheimer, margin=args.baseline_margin
        ),
        'parkinson': BaselineTrainer.deep_model_justified(
            validation_results['parkinson']['auc_roc'], baseline_parkinson, margin=args.baseline_margin
        ),
    }

    # Generate reports
    logger.info("Generating validation report...")
    report = validator.generate_validation_report()
    print("\n" + report)
    print("\nBaseline comparison:")
    for disease, verdict in justification.items():
        print(
            f"  {disease}: deep AUC={verdict['deep_auc']:.4f} vs. best baseline "
            f"({verdict['best_baseline']}) AUC={verdict['best_baseline_auc']:.4f} "
            f"-> {'deep model justified' if verdict['deep_model_justified'] else 'BASELINE PREFERRED — deep complexity not earning its keep'}"
        )

    # --- Screening is for research only; no serving activation ---
    gate_metrics = {
        'alzheimer_auc_roc': validation_results['alzheimer']['auc_roc'],
        'parkinson_auc_roc': validation_results['parkinson']['auc_roc'],
    }
    full_metadata = {
        'training_results': training_results,
        'validation_results': validation_results,
        'cross_validation': cv_summary,
        'baseline_comparison': {'alzheimer': baseline_alzheimer, 'parkinson': baseline_parkinson},
        'baseline_justification': justification,
        'timestamp': timestamp,
        'data_kind': args.data_kind,
        'data_source': args.data_source,
        'dataset_sha256': dataset_sha256,
        'split_patient_counts': trainer.split_patient_counts,
        'scope': 'research',
        'not_for_clinical_use': True,
        'config': {'epochs': args.epochs, 'learning_rate': args.lr, 'batch_size': args.batch_size},
    }

    model_filename = f"model_{timestamp}.pth"
    trainer.save_model(model_filename, metadata=full_metadata)

    registry = ModelRegistry(output_dir / "research_registry.json")
    registration = registry.register_and_maybe_activate(
        model_path=trainer.models_dir / model_filename,
        metrics=full_metadata,
        gate_metrics=gate_metrics,
        version=timestamp,
        description="Research-only candidate",
    )
    logger.info("Research registry outcome: %s", registration)

    # Save validation results
    validator.save_results(output_dir / f"validation_results_{timestamp}.json")

    # Save report
    report_path = output_dir / f"validation_report_{timestamp}.txt"
    validator.generate_validation_report(str(report_path))

    # Generate plots
    logger.info("Generating plots...")
    trainer.plot_training_history(str(output_dir / f"training_history_{timestamp}.png"))
    validator.plot_confusion_matrices(str(output_dir / f"confusion_matrices_{timestamp}.png"))

    logger.info("=" * 80)
    logger.info("Training and validation completed successfully!")
    logger.info(f"Results saved to: {output_dir}")
    logger.info(f"Model registered: {registration['registered']}, activated: {registration['activated']}")
    logger.info("=" * 80)


if __name__ == "__main__":
    main()
