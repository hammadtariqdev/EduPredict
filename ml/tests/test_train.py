"""Tests for reproducible withdrawal model training."""

import tempfile
import unittest
from pathlib import Path

import joblib
import pandas as pd
from sklearn.linear_model import LogisticRegression

from ml.src.preprocessing import CATEGORICAL_FEATURES, NUMERIC_FEATURES
from ml.src.train import (
    TrainingError,
    save_model_artifact,
    train_and_evaluate,
)


def make_cohort() -> pd.DataFrame:
    """Build a synthetic cohort with independent student groups."""

    records = []

    for index in range(60):
        record = {
            "student_key": f"{index:064x}",
            "withdrawal_risk": index % 2,
        }

        for feature_index, column in enumerate(NUMERIC_FEATURES):
            record[column] = float((index + 1) * (feature_index + 1))

        record["registration_day"] = index % 10 - 5
        record["previous_attempts"] = index % 3

        for column in CATEGORICAL_FEATURES:
            record[column] = f"category_{index % 3}"

        records.append(record)

    return pd.DataFrame(records)


class TestTrainAndEvaluate(unittest.TestCase):
    def setUp(self):
        self.dataframe = make_cohort()
        self.models = {
            "logistic_regression": LogisticRegression(
                class_weight="balanced",
                max_iter=1000,
                random_state=42,
            )
        }

    def test_returns_expected_partitions_and_metrics(self):
        result = train_and_evaluate(self.dataframe, models=self.models)

        self.assertEqual(
            result.development_records + result.test_records,
            len(self.dataframe),
        )
        self.assertEqual(result.student_overlap, 0)
        self.assertEqual(
            set(result.test_metrics),
            {
                "roc_auc",
                "average_precision",
                "precision",
                "recall",
                "f1",
                "balanced_accuracy",
            },
        )
        self.assertEqual(len(result.confusion_matrix), 2)
        self.assertEqual(result.threshold, 0.50)

    def test_fits_pipeline_on_development_data(self):
        result = train_and_evaluate(self.dataframe, models=self.models)

        self.assertTrue(hasattr(result.pipeline, "predict_proba"))
        self.assertTrue(hasattr(result.pipeline.named_steps["classifier"], "classes_"))

    def test_cross_validation_contains_only_development_folds(self):
        result = train_and_evaluate(self.dataframe, models=self.models)

        self.assertEqual(len(result.fold_results), 5)
        self.assertEqual(set(result.fold_results["model"]), {"logistic_regression"})

    def test_rejects_invalid_threshold(self):
        with self.assertRaises(TrainingError):
            train_and_evaluate(
                self.dataframe,
                threshold=1.0,
                models=self.models,
            )

    def test_rejects_missing_selected_model(self):
        with self.assertRaises(TrainingError):
            train_and_evaluate(
                self.dataframe,
                models={"other_model": LogisticRegression()},
            )

    def test_reports_zero_student_overlap(self):
        result = train_and_evaluate(self.dataframe, models=self.models)
        self.assertEqual(result.student_overlap, 0)

    def test_uses_configured_split_count_for_holdout_and_cv(self):
        result = train_and_evaluate(
            self.dataframe,
            n_splits=3,
            models=self.models,
        )

        self.assertEqual(result.test_records, 20)
        self.assertEqual(result.development_records, 40)
        self.assertEqual(len(result.fold_results), 3)
        self.assertEqual(result.student_overlap, 0)


class TestSaveModelArtifact(unittest.TestCase):
    def test_saves_loadable_pipeline_and_threshold(self):
        result = train_and_evaluate(
            make_cohort(),
            models={
                "logistic_regression": LogisticRegression(
                    class_weight="balanced",
                    max_iter=1000,
                    random_state=42,
                )
            },
        )

        with tempfile.TemporaryDirectory() as directory:
            output_path = Path(directory) / "model.joblib"
            saved_path = save_model_artifact(result, output_path)
            artifact = joblib.load(saved_path)

            self.assertEqual(artifact["model_name"], "logistic_regression")
            self.assertEqual(artifact["threshold"], 0.50)
            self.assertTrue(hasattr(artifact["pipeline"], "predict_proba"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
