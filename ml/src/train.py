"""Train and evaluate the EduPredict withdrawal baseline."""

import argparse
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import confusion_matrix

from ml.src.evaluation import (
    METRIC_COLUMNS,
    _calculate_metrics,
    _positive_probabilities,
    build_model_candidates,
    build_pipeline,
    evaluate_models,
    summarize_cv_results,
)
from ml.src.preprocessing import extract_features_target_groups
from ml.src.splitting import create_grouped_holdout

DEFAULT_INPUT = Path("data/processed/withdrawal_cohort_day28.csv")
DEFAULT_MODEL_OUTPUT = Path("ml/models/withdrawal_logistic_regression.joblib")
SELECTED_MODEL = "logistic_regression"


class TrainingError(ValueError):
    pass


@dataclass
class TrainingResult:
    development_records: int
    test_records: int
    student_overlap: int
    fold_results: pd.DataFrame
    cv_summary: pd.DataFrame
    test_metrics: dict[str, float]
    confusion_matrix: list[list[int]]
    flagged_records: int
    threshold: float
    pipeline: object


def train_and_evaluate(
    dataframe,
    *,
    threshold=0.50,
    n_splits=5,
    holdout_random_state=42,
    cv_random_state=43,
    models=None,
):
    if not 0 < threshold < 1:
        raise TrainingError("Threshold must be strictly between 0 and 1.")

    development, test = create_grouped_holdout(
        dataframe, n_splits=n_splits, random_state=holdout_random_state
    )
    overlap = len(set(development["student_key"]) & set(test["student_key"]))
    if overlap:
        raise TrainingError("Student overlap detected between development and test.")

    candidates = build_model_candidates() if models is None else dict(models)
    if SELECTED_MODEL not in candidates:
        raise TrainingError(f"Selected model '{SELECTED_MODEL}' is missing.")

    folds = evaluate_models(
        development,
        models=candidates,
        n_splits=n_splits,
        random_state=cv_random_state,
    )
    summary = summarize_cv_results(folds)

    X_dev, y_dev, _ = extract_features_target_groups(development)
    X_test, y_test, _ = extract_features_target_groups(test)
    pipeline = build_pipeline(candidates[SELECTED_MODEL]).fit(X_dev, y_dev)

    probabilities = _positive_probabilities(pipeline, X_test)
    if not pd.Series(probabilities).between(0, 1).all():
        raise TrainingError("The model produced invalid probabilities.")

    predictions = (probabilities >= threshold).astype(int)
    return TrainingResult(
        len(development),
        len(test),
        overlap,
        folds,
        summary,
        _calculate_metrics(y_test, predictions, probabilities),
        confusion_matrix(y_test, predictions, labels=[0, 1]).tolist(),
        int(predictions.sum()),
        threshold,
        pipeline,
    )


def save_model_artifact(result, output_path):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".tmp", dir=output_path.parent, delete=False
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)

        joblib.dump(
            {
                "model_name": SELECTED_MODEL,
                "pipeline": result.pipeline,
                "threshold": result.threshold,
                "metric_columns": METRIC_COLUMNS,
            },
            temporary_path,
        )
        os.replace(temporary_path, output_path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    return output_path


def main():
    parser = argparse.ArgumentParser(
        description="Train the EduPredict withdrawal baseline."
    )
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--model-output", type=Path, default=DEFAULT_MODEL_OUTPUT)
    parser.add_argument("--threshold", type=float, default=0.50)
    args = parser.parse_args()

    if not args.input.is_file():
        parser.exit(1, f"Input cohort does not exist: {args.input}\n")

    try:
        result = train_and_evaluate(pd.read_csv(args.input), threshold=args.threshold)
        model_path = save_model_artifact(result, args.model_output)
    except (TrainingError, ValueError, OSError) as error:
        parser.exit(1, f"Training failed: {error}\n")

    print("\n===== DEVELOPMENT CROSS-VALIDATION =====")
    print(result.cv_summary.to_string(index=False))
    print("\n===== FINAL HELD-OUT TEST =====")
    print(f"Development records: {result.development_records}")
    print(f"Test records:        {result.test_records}")
    print(f"Student overlap:     {result.student_overlap}")
    print(f"Threshold:           {result.threshold:.2f}")
    for metric, value in result.test_metrics.items():
        print(f"{metric:20s} {value:.4f}")
    print("\nConfusion matrix (actual rows, predicted columns; labels 0, 1):")
    print(
        pd.DataFrame(
            result.confusion_matrix,
            index=["actual_0", "actual_1"],
            columns=["predicted_0", "predicted_1"],
        ).to_string()
    )
    print(
        f"\nFlagged records: {result.flagged_records} "
        f"({result.flagged_records / result.test_records:.2%})"
    )
    print(f"Model artifact: {model_path}")


if __name__ == "__main__":
    main()
