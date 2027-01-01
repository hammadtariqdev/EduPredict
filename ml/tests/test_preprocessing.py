"""Tests for leakage-safe withdrawal cohort preprocessing."""

import unittest

import pandas as pd
from sklearn.compose import ColumnTransformer

from ml.src import preprocessing


def make_dataframe() -> pd.DataFrame:
    """Build a small representative cohort."""

    return pd.DataFrame(
        {
            "student_key": ["a" * 64, "b" * 64, "c" * 64],
            "code_module": ["AAA", "BBB", "AAA"],
            "code_presentation": ["2013J", "2014B", "2013J"],
            "total_clicks": [100, 200, 150],
            "active_days": [10, 15, 12],
            "unique_resources": [15, 20, 18],
            "activity_type_diversity": [5, 7, 6],
            "average_daily_clicks": [10.0, 13.33, 12.5],
            "week_1_clicks": [20, 40, 30],
            "week_2_clicks": [25, 50, 35],
            "week_3_clicks": [30, 60, 40],
            "week_4_clicks": [25, 50, 45],
            "registration_day": [-10, 0, 5],
            "previous_attempts": [0, 1, 0],
            "studied_credits": [60, 90, 60],
            "age_band": ["0-35", "35-55", "0-35"],
            "highest_education": [
                "HE Qualification",
                "A Level or Equivalent",
                "HE Qualification",
            ],
            "module_duration": [241, 268, 241],
            "withdrawal_risk": [0, 1, 0],
        }
    )


class TestExtractFeaturesTargetGroups(unittest.TestCase):
    def setUp(self):
        self.dataframe = make_dataframe()

    def test_separates_features_target_and_groups(self):
        X, y, groups = preprocessing.extract_features_target_groups(self.dataframe)

        self.assertEqual(list(X.columns), preprocessing.FEATURE_COLUMNS)
        self.assertEqual(y.tolist(), [0, 1, 0])
        self.assertEqual(groups.tolist(), self.dataframe["student_key"].tolist())

    def test_excludes_student_key_from_features(self):
        X, _, _ = preprocessing.extract_features_target_groups(self.dataframe)

        self.assertNotIn("student_key", X.columns)

    def test_excludes_target_from_features(self):
        X, _, _ = preprocessing.extract_features_target_groups(self.dataframe)

        self.assertNotIn("withdrawal_risk", X.columns)

    def test_preserves_negative_registration_days(self):
        X, _, _ = preprocessing.extract_features_target_groups(self.dataframe)

        self.assertEqual(X["registration_day"].tolist(), [-10, 0, 5])

    def test_rejects_empty_dataset(self):
        with self.assertRaises(preprocessing.PreprocessingError):
            preprocessing.extract_features_target_groups(self.dataframe.iloc[0:0])

    def test_rejects_missing_required_column(self):
        dataframe = self.dataframe.drop(columns=["total_clicks"])

        with self.assertRaises(preprocessing.PreprocessingError):
            preprocessing.extract_features_target_groups(dataframe)

    def test_rejects_missing_feature_values(self):
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "total_clicks"] = float("nan")

        with self.assertRaises(preprocessing.PreprocessingError):
            preprocessing.extract_features_target_groups(dataframe)

    def test_rejects_missing_group_identifier(self):
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "student_key"] = None

        with self.assertRaises(preprocessing.PreprocessingError):
            preprocessing.extract_features_target_groups(dataframe)

    def test_rejects_invalid_target(self):
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "withdrawal_risk"] = 2

        with self.assertRaises(preprocessing.PreprocessingError):
            preprocessing.extract_features_target_groups(dataframe)


class TestBuildPreprocessor(unittest.TestCase):
    def test_returns_column_transformer(self):
        preprocessor = preprocessing.build_preprocessor()

        self.assertIsInstance(preprocessor, ColumnTransformer)

    def test_transforms_training_data(self):
        X, _, _ = preprocessing.extract_features_target_groups(make_dataframe())
        preprocessor = preprocessing.build_preprocessor()

        transformed = preprocessor.fit_transform(X)

        self.assertEqual(transformed.shape[0], len(X))
        self.assertGreater(transformed.shape[1], len(preprocessing.NUMERIC_FEATURES))

    def test_handles_unseen_categories(self):
        X, _, _ = preprocessing.extract_features_target_groups(make_dataframe())

        training = X.iloc[:2].copy()
        testing = X.iloc[2:].copy()
        testing.loc[testing.index[0], "code_module"] = "NEW_MODULE"

        preprocessor = preprocessing.build_preprocessor()
        preprocessor.fit(training)
        transformed = preprocessor.transform(testing)

        self.assertEqual(transformed.shape[0], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
