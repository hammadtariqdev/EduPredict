"""Tests for leakage-safe grouped model evaluation."""

import unittest

import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression

from ml.src import evaluation
from ml.src.preprocessing import (
    CATEGORICAL_FEATURES,
    NUMERIC_FEATURES,
)


def make_development_dataframe() -> pd.DataFrame:
    """Build a synthetic cohort with enough independent student groups."""

    records = []

    for index in range(40):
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


class TestBuildModelCandidates(unittest.TestCase):
    def test_returns_expected_candidates(self):
        candidates = evaluation.build_model_candidates()

        self.assertEqual(
            set(candidates),
            {"dummy_prior", "logistic_regression", "random_forest"},
        )

    def test_dummy_uses_prior_strategy(self):
        candidates = evaluation.build_model_candidates()

        self.assertIsInstance(
            candidates["dummy_prior"],
            DummyClassifier,
        )
        self.assertEqual(candidates["dummy_prior"].strategy, "prior")


class TestEvaluateModels(unittest.TestCase):
    def setUp(self):
        self.development = make_development_dataframe()

    def test_evaluates_each_model_across_all_folds(self):
        results = evaluation.evaluate_models(
            self.development,
            models={
                "dummy": DummyClassifier(strategy="prior"),
                "logistic": LogisticRegression(max_iter=1000),
            },
        )

        self.assertEqual(len(results), 10)
        self.assertEqual(set(results["model"]), {"dummy", "logistic"})
        self.assertEqual(set(results["fold"]), {1, 2, 3, 4, 5})

    def test_returns_expected_result_columns(self):
        results = evaluation.evaluate_models(
            self.development,
            models={"dummy": DummyClassifier(strategy="prior")},
        )

        self.assertEqual(
            list(results.columns),
            evaluation.FOLD_RESULT_COLUMNS,
        )

    def test_metrics_are_finite_and_within_valid_ranges(self):
        results = evaluation.evaluate_models(
            self.development,
            models={"dummy": DummyClassifier(strategy="prior")},
        )

        self.assertTrue(results[evaluation.METRIC_COLUMNS].notna().all().all())

        for metric in evaluation.METRIC_COLUMNS:
            self.assertTrue(results[metric].between(0, 1).all())

    def test_rejects_empty_model_candidates(self):
        with self.assertRaises(evaluation.EvaluationError):
            evaluation.evaluate_models(self.development, models={})

    def test_rejects_invalid_model_name(self):
        with self.assertRaises(evaluation.EvaluationError):
            evaluation.evaluate_models(
                self.development,
                models={" ": DummyClassifier(strategy="prior")},
            )


class TestSummarizeCVResults(unittest.TestCase):
    def setUp(self):
        self.results = evaluation.evaluate_models(
            make_development_dataframe(),
            models={"dummy": DummyClassifier(strategy="prior")},
        )

    def test_returns_one_summary_row_per_model(self):
        summary = evaluation.summarize_cv_results(self.results)

        self.assertEqual(len(summary), 1)
        self.assertEqual(summary.loc[0, "model"], "dummy")

    def test_returns_mean_and_standard_deviation_columns(self):
        summary = evaluation.summarize_cv_results(self.results)

        expected_columns = {"model"}
        for metric in evaluation.METRIC_COLUMNS:
            expected_columns.add(f"{metric}_mean")
            expected_columns.add(f"{metric}_std")

        self.assertEqual(set(summary.columns), expected_columns)

    def test_mean_matches_fold_results(self):
        summary = evaluation.summarize_cv_results(self.results)

        expected_mean = self.results["roc_auc"].mean()
        self.assertAlmostEqual(
            summary.loc[0, "roc_auc_mean"],
            expected_mean,
        )

    def test_rejects_empty_results(self):
        with self.assertRaises(evaluation.EvaluationError):
            evaluation.summarize_cv_results(pd.DataFrame())

    def test_rejects_missing_result_columns(self):
        with self.assertRaises(evaluation.EvaluationError):
            evaluation.summarize_cv_results(pd.DataFrame({"model": ["dummy"]}))


class TestCollectOOFPredictions(unittest.TestCase):
    def setUp(self):
        self.development = make_development_dataframe()

    def test_returns_one_prediction_per_development_record(self):
        results = evaluation.collect_oof_predictions(self.development)

        self.assertEqual(len(results), len(self.development))
        self.assertEqual(results["record_index"].nunique(), len(self.development))

    def test_returns_expected_columns(self):
        results = evaluation.collect_oof_predictions(self.development)

        self.assertEqual(
            list(results.columns),
            evaluation.OOF_PREDICTION_COLUMNS,
        )

    def test_probabilities_are_finite_and_within_valid_range(self):
        results = evaluation.collect_oof_predictions(self.development)

        self.assertTrue(results["withdrawal_probability"].notna().all())
        self.assertTrue(results["withdrawal_probability"].between(0, 1).all())

    def test_preserves_actual_targets_and_student_keys(self):
        results = evaluation.collect_oof_predictions(self.development)

        expected = self.development.reset_index().rename(
            columns={
                "index": "record_index",
                "student_key": "student_key",
                "withdrawal_risk": "actual",
            }
        )

        merged = results.merge(
            expected[["record_index", "student_key", "actual"]],
            on="record_index",
            suffixes=("_predicted", "_expected"),
        )

        self.assertTrue(
            (merged["student_key_predicted"] == merged["student_key_expected"]).all()
        )
        self.assertTrue((merged["actual_predicted"] == merged["actual_expected"]).all())

    def test_prevents_student_overlap_within_each_fold(self):
        for fold_number, (train, validation) in enumerate(
            evaluation.iter_grouped_cv_splits(
                self.development,
                n_splits=5,
                random_state=43,
            ),
            start=1,
        ):
            self.assertTrue(
                set(train["student_key"]).isdisjoint(set(validation["student_key"])),
                msg=f"Student overlap in fold {fold_number}",
            )

    def test_is_reproducible(self):
        first = evaluation.collect_oof_predictions(self.development)
        second = evaluation.collect_oof_predictions(self.development)

        pd.testing.assert_frame_equal(first, second)


if __name__ == "__main__":
    unittest.main(verbosity=2)
