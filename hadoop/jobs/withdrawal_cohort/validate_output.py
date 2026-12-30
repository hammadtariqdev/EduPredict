#!/usr/bin/env python3
"""Validate the Job 4 withdrawal cohort output stored in HDFS."""

from __future__ import annotations

import argparse
import math
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path, PurePosixPath

HADOOP_HOME = Path(
    os.environ.get(
        "HADOOP_HOME",
        str(Path.home() / "apps" / "hadoop"),
    )
).expanduser()

HDFS_BIN = HADOOP_HOME / "bin" / "hdfs"


DEFAULT_HDFS_OUTPUT = "/edupredict/output/withdrawal-cohort-day28-run-1"

EXPECTED_COLUMNS = 19
AVERAGE_TOLERANCE = 5.1e-7
HMAC_PATTERN = re.compile(r"^[0-9a-f]{64}$")

COUNT_FIELDS = {
    "total_clicks": 3,
    "active_days": 4,
    "unique_resources": 5,
    "activity_type_diversity": 6,
    "week_1_clicks": 8,
    "week_2_clicks": 9,
    "week_3_clicks": 10,
    "week_4_clicks": 11,
}

INTEGER_FIELDS = {
    **COUNT_FIELDS,
    "registration_day": 12,
    "previous_attempts": 13,
    "studied_credits": 14,
    "module_duration": 17,
}


class ValidationError(Exception):
    """Raised when the output contains invalid records."""


def run_hdfs(*args: str) -> str:
    """Execute HDFS using the configured Hadoop installation."""
    command = [str(HDFS_BIN), "dfs", *args]

    result = subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        message = result.stderr.strip() or "Unknown HDFS error"
        raise ValidationError(f"HDFS command failed: {' '.join(command)}\n{message}")

    return result.stdout


def discover_part_files(hdfs_output: str) -> list[str]:
    """Find the actual data part files in the HDFS output directory."""
    listing = run_hdfs("-ls", hdfs_output)
    part_files = []

    for line in listing.splitlines():
        fields = line.split()

        if len(fields) < 8:
            continue

        path = fields[-1]
        filename = PurePosixPath(path).name

        if filename.startswith("part-"):
            part_files.append(path)

    if not part_files:
        raise ValidationError(f"No part files found in HDFS output: {hdfs_output}")

    return sorted(part_files)


def parse_integer(
    value: str,
    field_name: str,
    line_number: int,
    *,
    minimum: int | None = 0,
) -> int:
    """Parse an integer field and enforce its minimum when specified."""
    try:
        parsed = int(value)
    except ValueError as exc:
        raise ValidationError(
            f"Line {line_number}: {field_name} is not an integer: {value!r}"
        ) from exc

    if minimum is not None and parsed < minimum:
        raise ValidationError(
            f"Line {line_number}: {field_name} must be >= {minimum}; received {parsed}"
        )

    return parsed


def parse_average(value: str, line_number: int) -> float:
    """Parse and validate average daily clicks."""
    try:
        parsed = float(value)
    except ValueError as exc:
        raise ValidationError(
            f"Line {line_number}: average_daily_clicks is invalid: {value!r}"
        ) from exc

    if not math.isfinite(parsed):
        raise ValidationError(
            f"Line {line_number}: average_daily_clicks must be finite"
        )

    if parsed < 0:
        raise ValidationError(
            f"Line {line_number}: average_daily_clicks cannot be negative"
        )

    return parsed


def validate_record(
    line: str,
    line_number: int,
    seen_keys: set[tuple[str, str, str]],
    target_counts: Counter[int],
) -> None:
    """Validate one headerless TSV record."""
    fields = line.split("\t")

    if len(fields) != EXPECTED_COLUMNS:
        raise ValidationError(
            f"Line {line_number}: expected {EXPECTED_COLUMNS} fields, "
            f"received {len(fields)}"
        )

    (
        student_key,
        code_module,
        code_presentation,
        total_clicks_raw,
        active_days_raw,
        unique_resources_raw,
        activity_diversity_raw,
        average_raw,
        week_1_raw,
        week_2_raw,
        week_3_raw,
        week_4_raw,
        registration_day_raw,
        previous_attempts_raw,
        studied_credits_raw,
        age_band,
        highest_education,
        module_duration_raw,
        withdrawal_risk_raw,
    ) = fields

    if not HMAC_PATTERN.fullmatch(student_key):
        raise ValidationError(
            f"Line {line_number}: student_key is not a valid "
            "64-character lowercase hexadecimal HMAC"
        )

    if not code_module or not code_presentation:
        raise ValidationError(
            f"Line {line_number}: module and presentation cannot be empty"
        )

    identity = (student_key, code_module, code_presentation)

    if identity in seen_keys:
        raise ValidationError(
            f"Line {line_number}: duplicate student/course/presentation key"
        )

    seen_keys.add(identity)

    integer_values = {}

    for field_name, index in INTEGER_FIELDS.items():
        minimum = (
            1
            if field_name in {"studied_credits", "module_duration"}
            else None
            if field_name == "registration_day"
            else 0
        )

        integer_values[field_name] = parse_integer(
            fields[index],
            field_name,
            line_number,
            minimum=minimum,
        )

    average = parse_average(average_raw, line_number)

    if not age_band or not highest_education:
        raise ValidationError(
            f"Line {line_number}: categorical values cannot be empty; "
            "use 'Unknown' for missing categories"
        )

    total_clicks = integer_values["total_clicks"]
    active_days = integer_values["active_days"]

    if active_days == 0:
        if total_clicks != 0 or average != 0:
            raise ValidationError(
                f"Line {line_number}: zero active days require "
                "zero total clicks and zero average daily clicks"
            )
        for field_name in COUNT_FIELDS:
            if integer_values[field_name] != 0:
                raise ValidationError(
                    f"Line {line_number}: zero-activity record contains "
                    f"a nonzero engagement feature: {field_name}"
                )

    else:
        expected_average = total_clicks / active_days

        if not math.isclose(
            average,
            expected_average,
            rel_tol=0.0,
            abs_tol=AVERAGE_TOLERANCE,
        ):
            raise ValidationError(
                f"Line {line_number}: average_daily_clicks mismatch; "
                f"expected approximately {expected_average:.6f}, "
                f"received {average}"
            )

    weekly_clicks = sum(
        integer_values[field_name]
        for field_name in (
            "week_1_clicks",
            "week_2_clicks",
            "week_3_clicks",
            "week_4_clicks",
        )
    )

    if weekly_clicks > total_clicks:
        raise ValidationError(f"Line {line_number}: weekly clicks exceed total clicks")

    try:
        withdrawal_risk = int(withdrawal_risk_raw)
    except ValueError as exc:
        raise ValidationError(
            f"Line {line_number}: withdrawal_risk must be 0 or 1"
        ) from exc

    if withdrawal_risk not in {0, 1}:
        raise ValidationError(f"Line {line_number}: withdrawal_risk must be 0 or 1")

    target_counts[withdrawal_risk] += 1


def validate_hdfs_output(
    hdfs_output: str,
    expected_records: int | None = None,
    expected_withdrawals: int | None = None,
) -> tuple[int, Counter[int]]:
    """Validate every record in every HDFS part file."""
    run_hdfs("-test", "-e", f"{hdfs_output}/_SUCCESS")

    part_files = discover_part_files(hdfs_output)

    seen_keys: set[tuple[str, str, str]] = set()
    target_counts: Counter[int] = Counter()
    record_count = 0

    for part_file in part_files:
        print(f"Reading: {part_file}")

        content = run_hdfs("-cat", part_file)

        for line in content.splitlines():
            record_count += 1
            validate_record(
                line,
                record_count,
                seen_keys,
                target_counts,
            )

    if record_count == 0:
        raise ValidationError("HDFS output contains no records")

    if expected_records is not None and record_count != expected_records:
        raise ValidationError(
            f"Expected {expected_records} records, found {record_count}"
        )

    if expected_withdrawals is not None and target_counts[1] != expected_withdrawals:
        raise ValidationError(
            f"Expected {expected_withdrawals} withdrawals, found {target_counts[1]}"
        )

    print("\n===== JOB 4 OUTPUT VALIDATION =====")
    print(f"Part files: {len(part_files)}")
    print(f"Total records: {record_count}")
    print(f"Unique student/course/presentation keys: {len(seen_keys)}")
    print(f"Non-withdrawn records (target 0): {target_counts[0]}")
    print(f"Withdrawn records (target 1): {target_counts[1]}")
    print("Duplicate keys: 0")
    print("Schema errors: 0")
    print("Numeric validation errors: 0")
    print("Feature consistency errors: 0")
    print("\nPASS: Job 4 HDFS output validation completed.")

    return record_count, target_counts


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate the EduPredict Job 4 HDFS output."
    )

    parser.add_argument(
        "--input",
        default=DEFAULT_HDFS_OUTPUT,
        help="HDFS output directory",
    )

    parser.add_argument(
        "--expect-records",
        type=int,
        default=None,
        help="Optional expected total record count",
    )

    parser.add_argument(
        "--expect-withdrawals",
        type=int,
        default=None,
        help="Optional expected target-1 count",
    )

    args = parser.parse_args()

    try:
        validate_hdfs_output(
            args.input,
            expected_records=args.expect_records,
            expected_withdrawals=args.expect_withdrawals,
        )
    except (ValidationError, OSError) as exc:
        print(f"\nFAIL: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
