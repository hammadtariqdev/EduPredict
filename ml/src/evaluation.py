"""Evaluate withdrawal prediction models."""

import pandas as pd
from sklearn.base import clone
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    balanced_accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline

from ml.src.preprocessing import (
    GROUP_COLUMN,
    TARGET_COLUMN,
    build_preprocessor,
    extract_features_target_groups,
)
from ml.src.splitting import iter_grouped_cv_splits

METRIC_COLUMNS = [
    "roc_auc",
    "average_precision",
    "precision",
    "recall",
    "f1",
    "balanced_accuracy",
]
FOLD_RESULT_COLUMNS = [
    "model",
    "fold",
    "train_records",
    "validation_records",
    *METRIC_COLUMNS,
]
OOF_PREDICTION_COLUMNS = [
    "record_index",
    "student_key",
    "actual",
    "fold",
    "withdrawal_probability",
]


class EvaluationError(ValueError):
    pass


def build_model_candidates():
    return {
        "dummy_prior": DummyClassifier(strategy="prior"),
        "logistic_regression": LogisticRegression(
            class_weight="balanced", max_iter=1000, random_state=42
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=100, class_weight="balanced", random_state=42, n_jobs=2
        ),
    }


def build_pipeline(estimator):
    return Pipeline(
        [
            ("preprocessor", build_preprocessor()),
            ("classifier", clone(estimator)),
        ]
    )


def _positive_probabilities(model, features):
    classes = list(model.named_steps["classifier"].classes_)
    if 1 not in classes:
        raise EvaluationError("Class 1 is missing from the fitted model.")
    return model.predict_proba(features)[:, classes.index(1)]


def _calculate_metrics(actual, predicted, probabilities):
    return {
        "roc_auc": roc_auc_score(actual, probabilities),
        "average_precision": average_precision_score(actual, probabilities),
        "precision": precision_score(actual, predicted, zero_division=0),
        "recall": recall_score(actual, predicted, zero_division=0),
        "f1": f1_score(actual, predicted, zero_division=0),
        "balanced_accuracy": balanced_accuracy_score(actual, predicted),
    }


def evaluate_models(development, *, models=None, n_splits=5, random_state=43):
    candidates = build_model_candidates() if models is None else models

    if not candidates or any(
        not isinstance(name, str) or not name.strip() for name in candidates
    ):
        raise EvaluationError("Valid model names and at least one model are required.")

    results = []
    for fold, (train, valid) in enumerate(
        iter_grouped_cv_splits(
            development, n_splits=n_splits, random_state=random_state
        ),
        1,
    ):
        X_train, y_train, _ = extract_features_target_groups(train)
        X_valid, y_valid, _ = extract_features_target_groups(valid)

        if y_valid.nunique() != 2:
            raise EvaluationError(f"Fold {fold} must contain both target classes.")

        for name, estimator in candidates.items():
            model = build_pipeline(estimator).fit(X_train, y_train)
            predicted = model.predict(X_valid)
            probabilities = _positive_probabilities(model, X_valid)
            results.append(
                {
                    "model": name,
                    "fold": fold,
                    "train_records": len(train),
                    "validation_records": len(valid),
                    **_calculate_metrics(y_valid, predicted, probabilities),
                }
            )

    if not results:
        raise EvaluationError("No folds were evaluated.")

    return pd.DataFrame(results, columns=FOLD_RESULT_COLUMNS)


def summarize_cv_results(results):
    if results.empty:
        raise EvaluationError("Cannot summarize empty results.")

    missing = set(FOLD_RESULT_COLUMNS) - set(results.columns)
    if missing:
        raise EvaluationError(f"Missing columns: {sorted(missing)}")

    summary = results.groupby("model")[METRIC_COLUMNS].agg(["mean", "std"])
    summary.columns = [f"{metric}_{stat}" for metric, stat in summary.columns]
    return summary.reset_index()


def collect_oof_predictions(
    development, *, estimator=None, n_splits=5, random_state=43
):
    if development.empty:
        raise EvaluationError("Development data is empty.")

    data = development.copy()
    data["__record_index"] = range(len(data))
    if estimator is None:
        estimator = build_model_candidates()["logistic_regression"]

    results = []
    for fold, (train, valid) in enumerate(
        iter_grouped_cv_splits(data, n_splits=n_splits, random_state=random_state), 1
    ):
        X_train, y_train, _ = extract_features_target_groups(train)
        X_valid, _, _ = extract_features_target_groups(valid)
        model = build_pipeline(estimator).fit(X_train, y_train)
        probabilities = _positive_probabilities(model, X_valid)

        for index, student, actual, probability in zip(
            valid["__record_index"],
            valid[GROUP_COLUMN],
            valid[TARGET_COLUMN],
            probabilities,
            strict=True,
        ):
            results.append(
                {
                    "record_index": int(index),
                    "student_key": student,
                    "actual": int(actual),
                    "fold": fold,
                    "withdrawal_probability": float(probability),
                }
            )

    predictions = pd.DataFrame(results, columns=OOF_PREDICTION_COLUMNS)
    predictions = predictions.sort_values("record_index").reset_index(drop=True)

    if (
        predictions.empty
        or predictions["record_index"].duplicated().any()
        or predictions["record_index"].tolist() != list(range(len(data)))
    ):
        raise EvaluationError("OOF predictions do not cover each record exactly once.")

    probabilities = predictions["withdrawal_probability"]
    if not probabilities.notna().all() or not probabilities.between(0, 1).all():
        raise EvaluationError("Invalid OOF probabilities.")

    return predictions
