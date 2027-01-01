"""Tests for student-grouped withdrawal cohort splitting."""

import unittest

import pandas as pd

from ml.src import splitting


def make_cohort() -> pd.DataFrame:
    """Build a cohort with repeated student records and balanced targets."""

    records = []

    for student_number in range(20):
        student_key = f"{student_number:064x}"
        target = student_number % 2

        for attempt in range(2):
            records.append(
                {
                    "student_key": student_key,
                    "withdrawal_risk": target,
                    "record_number": attempt,
                }
            )

    return pd.DataFrame(records)


class TestCreateGroupedHoldout(unittest.TestCase):
    def setUp(self):
        self.dataframe = make_cohort()

    def test_creates_approximately_eighty_twenty_split(self):
        development, test = splitting.create_grouped_holdout(self.dataframe)

        self.assertEqual(len(development) + len(test), len(self.dataframe))
        self.assertAlmostEqual(len(test) / len(self.dataframe), 0.2, delta=0.05)

    def test_prevents_student_overlap(self):
        development, test = splitting.create_grouped_holdout(self.dataframe)

        self.assertTrue(set(development.student_key).isdisjoint(set(test.student_key)))

    def test_preserves_both_target_classes(self):
        development, test = splitting.create_grouped_holdout(self.dataframe)

        self.assertEqual(set(development.withdrawal_risk), {0, 1})
        self.assertEqual(set(test.withdrawal_risk), {0, 1})

    def test_is_reproducible(self):
        first = splitting.create_grouped_holdout(self.dataframe)
        second = splitting.create_grouped_holdout(self.dataframe)

        pd.testing.assert_frame_equal(first[0], second[0])
        pd.testing.assert_frame_equal(first[1], second[1])

    def test_rejects_empty_dataset(self):
        with self.assertRaises(splitting.SplittingError):
            splitting.create_grouped_holdout(self.dataframe.iloc[0:0])

    def test_rejects_missing_group_column(self):
        dataframe = self.dataframe.drop(columns=["student_key"])

        with self.assertRaises(splitting.SplittingError):
            splitting.create_grouped_holdout(dataframe)

    def test_rejects_missing_group_values(self):
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "student_key"] = None

        with self.assertRaises(splitting.SplittingError):
            splitting.create_grouped_holdout(dataframe)

    def test_rejects_invalid_target(self):
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "withdrawal_risk"] = 2

        with self.assertRaises(splitting.SplittingError):
            splitting.create_grouped_holdout(dataframe)


class TestIterGroupedCvSplits(unittest.TestCase):
    def setUp(self):
        self.development, self.test = splitting.create_grouped_holdout(make_cohort())

    def test_creates_five_folds(self):
        folds = list(splitting.iter_grouped_cv_splits(self.development))

        self.assertEqual(len(folds), 5)

    def test_prevents_student_overlap_in_every_fold(self):
        for train, validation in splitting.iter_grouped_cv_splits(self.development):
            self.assertTrue(
                set(train.student_key).isdisjoint(set(validation.student_key))
            )

    def test_cv_uses_development_records_only(self):
        development_keys = set(self.development.student_key)
        test_keys = set(self.test.student_key)

        for train, validation in splitting.iter_grouped_cv_splits(self.development):
            self.assertTrue(set(train.student_key).issubset(development_keys))
            self.assertTrue(set(validation.student_key).issubset(development_keys))
            self.assertTrue(set(train.student_key).isdisjoint(test_keys))
            self.assertTrue(set(validation.student_key).isdisjoint(test_keys))

    def test_rejects_insufficient_students(self):
        small = self.development[
            self.development.student_key.isin(self.development.student_key.unique()[:3])
        ]

        with self.assertRaises(splitting.SplittingError):
            list(splitting.iter_grouped_cv_splits(small, n_splits=5))


if __name__ == "__main__":
    unittest.main(verbosity=2)
