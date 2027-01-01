"""Tests for the HDFS withdrawal cohort data loader."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from hadoop.jobs.withdrawal_cohort import validate_output
from ml.src import data_loader


def make_record(
    student_key: str = "a" * 64,
    withdrawal_risk: int = 0,
) -> str:
    """Build a valid 19-column Job 4 record."""

    fields = [
        student_key,
        "AAA",
        "2013J",
        "10",
        "2",
        "3",
        "2",
        "5.000000",
        "2",
        "3",
        "3",
        "2",
        "-5",
        "0",
        "60",
        "35-55",
        "HE Qualification",
        "60",
        str(withdrawal_risk),
    ]
    return "\t".join(fields)


class TestLoadHdfsRecords(unittest.TestCase):
    def setUp(self):
        self.part_files = [
            "/edupredict/output/part-00000",
            "/edupredict/output/part-00001",
        ]

    @patch.object(data_loader.validator, "discover_part_files")
    @patch.object(data_loader.validator, "run_hdfs")
    def test_loads_records_from_all_part_files(
        self,
        mock_run_hdfs,
        mock_discover,
    ):
        mock_discover.return_value = self.part_files
        mock_run_hdfs.side_effect = [
            "",  # _SUCCESS check
            make_record("a" * 64, 0),
            make_record("b" * 64, 1),
        ]

        records = data_loader.load_hdfs_records("/edupredict/output")

        self.assertEqual(len(records), 2)
        self.assertEqual(records[0], make_record("a" * 64, 0))
        self.assertEqual(records[1], make_record("b" * 64, 1))
        self.assertEqual(mock_run_hdfs.call_count, 3)
        mock_discover.assert_called_once_with("/edupredict/output")

    @patch.object(data_loader.validator, "discover_part_files")
    @patch.object(data_loader.validator, "run_hdfs")
    def test_rejects_missing_success_marker(
        self,
        mock_run_hdfs,
        mock_discover,
    ):
        mock_run_hdfs.side_effect = validate_output.ValidationError(
            "HDFS command failed"
        )

        with self.assertRaises(data_loader.DataLoaderError):
            data_loader.load_hdfs_records("/edupredict/output")

        mock_discover.assert_not_called()

    @patch.object(data_loader.validator, "discover_part_files")
    @patch.object(data_loader.validator, "run_hdfs")
    def test_rejects_no_part_files(
        self,
        mock_run_hdfs,
        mock_discover,
    ):
        mock_discover.return_value = []

        with self.assertRaises(data_loader.DataLoaderError):
            data_loader.load_hdfs_records("/edupredict/output")

        mock_run_hdfs.assert_called_once()

    @patch.object(data_loader.validator, "discover_part_files")
    @patch.object(data_loader.validator, "run_hdfs")
    def test_rejects_duplicate_identity_across_part_files(
        self,
        mock_run_hdfs,
        mock_discover,
    ):
        record = make_record("a" * 64)
        mock_discover.return_value = self.part_files
        mock_run_hdfs.side_effect = [
            "",
            record,
            record,
        ]

        with self.assertRaises(data_loader.DataLoaderError):
            data_loader.load_hdfs_records("/edupredict/output")

    @patch.object(data_loader.validator, "discover_part_files")
    @patch.object(data_loader.validator, "run_hdfs")
    def test_rejects_invalid_record(
        self,
        mock_run_hdfs,
        mock_discover,
    ):
        mock_discover.return_value = [self.part_files[0]]
        mock_run_hdfs.side_effect = [
            "",
            "invalid\trecord",
        ]

        with self.assertRaises(data_loader.DataLoaderError):
            data_loader.load_hdfs_records("/edupredict/output")

    @patch.object(data_loader.validator, "discover_part_files")
    @patch.object(data_loader.validator, "run_hdfs")
    def test_rejects_unavailable_part_file(
        self,
        mock_run_hdfs,
        mock_discover,
    ):
        mock_discover.return_value = [self.part_files[0]]
        mock_run_hdfs.side_effect = [
            "",
            validate_output.ValidationError("HDFS read failed"),
        ]

        with self.assertRaises(data_loader.DataLoaderError):
            data_loader.load_hdfs_records("/edupredict/output")


class TestLoadWithdrawalCohort(unittest.TestCase):
    @patch.object(data_loader, "load_hdfs_records")
    def test_returns_typed_dataframe(self, mock_load):
        mock_load.return_value = [
            make_record("a" * 64, 0),
            make_record("b" * 64, 1),
        ]

        dataframe = data_loader.load_withdrawal_cohort(
            expected_records=2,
            expected_withdrawals=1,
        )

        self.assertIsInstance(dataframe, pd.DataFrame)
        self.assertEqual(list(dataframe.columns), data_loader.OUTPUT_COLUMNS)
        self.assertEqual(len(dataframe), 2)
        self.assertEqual(int(dataframe["withdrawal_risk"].sum()), 1)

        self.assertTrue(
            all(
                pd.api.types.is_integer_dtype(dataframe[column])
                for column in data_loader.INTEGER_COLUMNS
            )
        )
        self.assertTrue(pd.api.types.is_float_dtype(dataframe["average_daily_clicks"]))

        # The negative registration day must remain valid.
        self.assertEqual(int(dataframe.iloc[0]["registration_day"]), -5)

    @patch.object(data_loader, "load_hdfs_records")
    def test_rejects_wrong_expected_record_count(self, mock_load):
        mock_load.return_value = [make_record()]

        with self.assertRaises(data_loader.DataLoaderError):
            data_loader.load_withdrawal_cohort(expected_records=2)

    @patch.object(data_loader, "load_hdfs_records")
    def test_rejects_wrong_expected_withdrawal_count(self, mock_load):
        mock_load.return_value = [
            make_record("a" * 64, 0),
            make_record("b" * 64, 0),
        ]

        with self.assertRaises(data_loader.DataLoaderError):
            data_loader.load_withdrawal_cohort(
                expected_records=2,
                expected_withdrawals=1,
            )


class TestSaveDataframeAtomic(unittest.TestCase):
    def test_saves_csv(self):
        dataframe = pd.DataFrame(
            {
                "student_key": ["a" * 64],
                "withdrawal_risk": [1],
            }
        )

        with tempfile.TemporaryDirectory() as directory:
            output_path = Path(directory) / "nested" / "cohort.csv"

            saved_path = data_loader.save_dataframe_atomic(
                dataframe,
                output_path,
            )

            self.assertEqual(saved_path, output_path)
            self.assertTrue(output_path.is_file())

            loaded = pd.read_csv(output_path)
            self.assertEqual(len(loaded), 1)
            self.assertEqual(int(loaded.iloc[0]["withdrawal_risk"]), 1)

            # No temporary file should remain after a successful save.
            self.assertEqual(
                list(output_path.parent.glob("*.tmp")),
                [],
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
