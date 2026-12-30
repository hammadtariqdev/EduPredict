#!/usr/bin/env python3
"""Unit tests for the Job 4 HDFS output validator."""

import unittest
from collections import Counter
from unittest.mock import patch

import validate_output
from validate_output import ValidationError


def valid_record(**overrides):
    """Build a valid 19-column Job 4 output record."""
    fields = [
        "a" * 64,
        "AAA",
        "2013J",
        "30",
        "3",
        "2",
        "2",
        "10.000000",
        "5",
        "10",
        "15",
        "0",
        "-3",
        "0",
        "60",
        "35-55",
        "A Level or Equivalent",
        "268",
        "1",
    ]

    for field_name, value in overrides.items():
        index = {
            "student_key": 0,
            "code_module": 1,
            "code_presentation": 2,
            "total_clicks": 3,
            "active_days": 4,
            "unique_resources": 5,
            "activity_type_diversity": 6,
            "average_daily_clicks": 7,
            "week_1_clicks": 8,
            "week_2_clicks": 9,
            "week_3_clicks": 10,
            "week_4_clicks": 11,
            "registration_day": 12,
            "previous_attempts": 13,
            "studied_credits": 14,
            "age_band": 15,
            "highest_education": 16,
            "module_duration": 17,
            "withdrawal_risk": 18,
        }[field_name]
        fields[index] = str(value)

    return "\t".join(fields)


class ValidatorRecordTests(unittest.TestCase):
    """Test individual output-record validation."""

    def setUp(self):
        self.seen_keys = set()
        self.target_counts = Counter()

    def validate(self, record):
        validate_output.validate_record(
            record,
            1,
            self.seen_keys,
            self.target_counts,
        )

    def test_accepts_negative_registration_day(self):
        self.validate(valid_record(registration_day="-3"))
        self.assertEqual(self.target_counts[1], 1)

    def test_accepts_zero_filled_engagement(self):
        record = valid_record(
            total_clicks="0",
            active_days="0",
            unique_resources="0",
            activity_type_diversity="0",
            average_daily_clicks="0.000000",
            week_1_clicks="0",
            week_2_clicks="0",
            week_3_clicks="0",
            week_4_clicks="0",
            withdrawal_risk="0",
        )

        self.validate(record)
        self.assertEqual(self.target_counts[0], 1)

    def test_rejects_wrong_column_count(self):
        record = "\t".join(["value"] * 18)

        with self.assertRaisesRegex(ValidationError, "expected 19 fields"):
            self.validate(record)

    def test_rejects_invalid_hmac(self):
        with self.assertRaisesRegex(ValidationError, "student_key"):
            self.validate(valid_record(student_key="not-a-valid-key"))

    def test_rejects_duplicate_identity(self):
        record = valid_record()
        self.validate(record)

        with self.assertRaisesRegex(ValidationError, "duplicate"):
            self.validate(record)

    def test_rejects_non_integer_registration_day(self):
        with self.assertRaisesRegex(ValidationError, "registration_day"):
            self.validate(valid_record(registration_day="unknown"))

    def test_rejects_negative_click_count(self):
        with self.assertRaisesRegex(ValidationError, "total_clicks"):
            self.validate(valid_record(total_clicks="-1"))

    def test_rejects_zero_studied_credits(self):
        with self.assertRaisesRegex(ValidationError, "studied_credits"):
            self.validate(valid_record(studied_credits="0"))

    def test_rejects_non_finite_average(self):
        for value in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    self.validate(valid_record(average_daily_clicks=value))

    def test_rejects_average_mismatch(self):
        with self.assertRaisesRegex(ValidationError, "average_daily_clicks mismatch"):
            self.validate(valid_record(average_daily_clicks="9.000000"))

    def test_rejects_weekly_clicks_above_total(self):
        record = valid_record(
            total_clicks="10",
            active_days="1",
            average_daily_clicks="10.000000",
            week_1_clicks="11",
            week_2_clicks="0",
            week_3_clicks="0",
            week_4_clicks="0",
        )

        with self.assertRaisesRegex(ValidationError, "weekly clicks exceed"):
            self.validate(record)

    def test_rejects_invalid_target(self):
        with self.assertRaisesRegex(ValidationError, "withdrawal_risk"):
            self.validate(valid_record(withdrawal_risk="2"))

    def test_rejects_empty_categories(self):
        with self.assertRaisesRegex(ValidationError, "categorical values"):
            self.validate(valid_record(age_band=""))

    def test_rejects_nonzero_features_with_zero_active_days(self):
        record = valid_record(
            total_clicks="0",
            active_days="0",
            unique_resources="1",
            activity_type_diversity="0",
            average_daily_clicks="0.000000",
            week_1_clicks="0",
            week_2_clicks="0",
            week_3_clicks="0",
            week_4_clicks="0",
        )

        with self.assertRaisesRegex(ValidationError, "zero-activity record"):
            self.validate(record)


class ValidatorHdfsTests(unittest.TestCase):
    """Test HDFS output discovery and validation orchestration."""

    HDFS_OUTPUT = "/edupredict/output/test-run"

    def test_discovers_multiple_part_files(self):
        listing = (
            "Found 3 items\n"
            f"-rw-r--r-- 1 user supergroup 100 2026-12-30 10:00 "
            f"{self.HDFS_OUTPUT}/part-00000\n"
            f"-rw-r--r-- 1 user supergroup 120 2026-12-30 10:00 "
            f"{self.HDFS_OUTPUT}/part-00001\n"
            f"-rw-r--r-- 1 user supergroup 0 2026-12-30 10:00 "
            f"{self.HDFS_OUTPUT}/_SUCCESS\n"
        )

        with patch.object(validate_output, "run_hdfs", return_value=listing):
            files = validate_output.discover_part_files(self.HDFS_OUTPUT)

        self.assertEqual(
            files,
            [
                f"{self.HDFS_OUTPUT}/part-00000",
                f"{self.HDFS_OUTPUT}/part-00001",
            ],
        )

    def test_rejects_output_without_part_files(self):
        listing = (
            "Found 1 items\n"
            f"-rw-r--r-- 1 user supergroup 0 2026-12-30 10:00 "
            f"{self.HDFS_OUTPUT}/_SUCCESS\n"
        )

        with patch.object(validate_output, "run_hdfs", return_value=listing):
            with self.assertRaisesRegex(ValidationError, "No part files"):
                validate_output.discover_part_files(self.HDFS_OUTPUT)

    def test_validates_records_across_multiple_part_files(self):
        record_one = valid_record(withdrawal_risk="1")
        record_two = valid_record(
            student_key="b" * 64,
            withdrawal_risk="0",
        )

        listing = (
            "Found 3 items\n"
            f"-rw-r--r-- 1 user supergroup 100 2026-12-30 10:00 "
            f"{self.HDFS_OUTPUT}/part-00000\n"
            f"-rw-r--r-- 1 user supergroup 100 2026-12-30 10:00 "
            f"{self.HDFS_OUTPUT}/part-00001\n"
        )

        def fake_hdfs(*args):
            if args[:3] == ("-test", "-e", f"{self.HDFS_OUTPUT}/_SUCCESS"):
                return ""

            if args[:2] == ("-ls", self.HDFS_OUTPUT):
                return listing

            if args[:2] == ("-cat", f"{self.HDFS_OUTPUT}/part-00000"):
                return record_one + "\n"

            if args[:2] == ("-cat", f"{self.HDFS_OUTPUT}/part-00001"):
                return record_two + "\n"

            raise AssertionError(f"Unexpected HDFS command: {args}")

        with patch.object(validate_output, "run_hdfs", side_effect=fake_hdfs):
            records, targets = validate_output.validate_hdfs_output(
                self.HDFS_OUTPUT,
                expected_records=2,
                expected_withdrawals=1,
            )

        self.assertEqual(records, 2)
        self.assertEqual(targets[0], 1)
        self.assertEqual(targets[1], 1)

    def test_rejects_duplicate_keys_across_part_files(self):
        record = valid_record()

        listing = (
            "Found 2 items\n"
            f"-rw-r--r-- 1 user supergroup 100 2026-12-30 10:00 "
            f"{self.HDFS_OUTPUT}/part-00000\n"
            f"-rw-r--r-- 1 user supergroup 100 2026-12-30 10:00 "
            f"{self.HDFS_OUTPUT}/part-00001\n"
        )

        def fake_hdfs(*args):
            if args[0] == "-test":
                return ""
            if args[0] == "-ls":
                return listing
            if args[0] == "-cat":
                return record + "\n"
            raise AssertionError(f"Unexpected HDFS command: {args}")

        with patch.object(validate_output, "run_hdfs", side_effect=fake_hdfs):
            with self.assertRaisesRegex(ValidationError, "duplicate"):
                validate_output.validate_hdfs_output(self.HDFS_OUTPUT)

    def test_requires_success_marker(self):
        def fake_hdfs(*args):
            if args[0] == "-test":
                raise ValidationError("Missing _SUCCESS marker")
            raise AssertionError("Validation continued without _SUCCESS")

        with patch.object(validate_output, "run_hdfs", side_effect=fake_hdfs):
            with self.assertRaisesRegex(ValidationError, "_SUCCESS"):
                validate_output.validate_hdfs_output(self.HDFS_OUTPUT)


if __name__ == "__main__":
    unittest.main(verbosity=2)
