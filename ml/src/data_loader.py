"""Load and validate the Day-28 withdrawal cohort from HDFS."""

from __future__ import annotations

import argparse
import os
import tempfile
from collections import Counter
from pathlib import Path

import pandas as pd

from hadoop.jobs.withdrawal_cohort import validate_output as validator

DEFAULT_HDFS_INPUT = "/edupredict/output/withdrawal-cohort-day28-run-1"
DEFAULT_LOCAL_OUTPUT = Path("data/processed/withdrawal_cohort_day28.csv")

OUTPUT_COLUMNS = [
    "student_key",
    "code_module",
    "code_presentation",
    "total_clicks",
    "active_days",
    "unique_resources",
    "activity_type_diversity",
    "average_daily_clicks",
    "week_1_clicks",
    "week_2_clicks",
    "week_3_clicks",
    "week_4_clicks",
    "registration_day",
    "previous_attempts",
    "studied_credits",
    "age_band",
    "highest_education",
    "module_duration",
    "withdrawal_risk",
]

INTEGER_COLUMNS = [
    "total_clicks",
    "active_days",
    "unique_resources",
    "activity_type_diversity",
    "week_1_clicks",
    "week_2_clicks",
    "week_3_clicks",
    "week_4_clicks",
    "registration_day",
    "previous_attempts",
    "studied_credits",
    "module_duration",
    "withdrawal_risk",
]

FLOAT_COLUMNS = ["average_daily_clicks"]


class DataLoaderError(Exception):
    """Raised when the withdrawal cohort cannot be loaded safely."""


def load_hdfs_records(hdfs_output: str) -> list[str]:
    """Read and validate records from every HDFS part file."""

    if not hdfs_output or hdfs_output.endswith("/"):
        raise DataLoaderError("HDFS output must be a non-empty directory path.")

    try:
        validator.run_hdfs("-test", "-e", f"{hdfs_output}/_SUCCESS")
        part_files = validator.discover_part_files(hdfs_output)
    except validator.ValidationError as exc:
        raise DataLoaderError(
            f"HDFS output is unavailable or incomplete: {exc}"
        ) from exc

    if not part_files:
        raise DataLoaderError("No HDFS part files were found.")

    records = []
    seen_keys = set()
    target_counts = Counter()
    line_number = 0

    for part_file in part_files:
        try:
            content = validator.run_hdfs("-cat", part_file)
        except validator.ValidationError as exc:
            raise DataLoaderError(f"Could not read {part_file}: {exc}") from exc

        for line in content.splitlines():
            line_number += 1

            if not line.strip():
                continue

            try:
                validator.validate_record(line, line_number, seen_keys, target_counts)
            except validator.ValidationError as exc:
                raise DataLoaderError(
                    f"Invalid record at line {line_number}: {exc}"
                ) from exc

            records.append(line)

    if not records:
        raise DataLoaderError("The HDFS output contains no data records.")

    return records


def load_withdrawal_cohort(
    hdfs_output: str = DEFAULT_HDFS_INPUT,
    expected_records: int | None = None,
    expected_withdrawals: int | None = None,
) -> pd.DataFrame:
    """Load the validated HDFS records into a typed DataFrame."""

    if len(OUTPUT_COLUMNS) != validator.EXPECTED_COLUMNS:
        raise DataLoaderError("Loader columns do not match the Job 4 validator.")

    records = load_hdfs_records(hdfs_output)
    rows = [record.split("\t") for record in records]
    dataframe = pd.DataFrame(rows, columns=OUTPUT_COLUMNS)

    for column in INTEGER_COLUMNS:
        dataframe[column] = pd.to_numeric(dataframe[column], errors="raise").astype(
            "int64"
        )

    for column in FLOAT_COLUMNS:
        dataframe[column] = pd.to_numeric(dataframe[column], errors="raise").astype(
            "float64"
        )

    if expected_records is not None and len(dataframe) != expected_records:
        raise DataLoaderError(
            f"Expected {expected_records} records, got {len(dataframe)}."
        )

    withdrawal_count = int(dataframe["withdrawal_risk"].sum())

    if expected_withdrawals is not None and withdrawal_count != expected_withdrawals:
        raise DataLoaderError(
            f"Expected {expected_withdrawals} withdrawals, got {withdrawal_count}."
        )

    return dataframe


def save_dataframe_atomic(
    dataframe: pd.DataFrame,
    output_path: Path = DEFAULT_LOCAL_OUTPUT,
) -> Path:
    """Save a CSV without leaving a partially written output file."""

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="",
            suffix=".tmp",
            dir=output_path.parent,
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            dataframe.to_csv(temporary_file, index=False)

        os.replace(temporary_path, output_path)

    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Load the Day-28 withdrawal cohort from HDFS."
    )
    parser.add_argument("--input", default=DEFAULT_HDFS_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_LOCAL_OUTPUT)
    parser.add_argument("--expected-records", type=int)
    parser.add_argument("--expected-withdrawals", type=int)

    args = parser.parse_args()

    try:
        dataframe = load_withdrawal_cohort(
            hdfs_output=args.input,
            expected_records=args.expected_records,
            expected_withdrawals=args.expected_withdrawals,
        )
        output_path = save_dataframe_atomic(dataframe, args.output)
    except (DataLoaderError, OSError, ValueError) as exc:
        parser.exit(1, f"Data loading failed: {exc}\n")

    print(f"Records loaded: {len(dataframe)}")
    print(f"Non-withdrawn: {(dataframe['withdrawal_risk'] == 0).sum()}")
    print(f"Withdrawn: {(dataframe['withdrawal_risk'] == 1).sum()}")
    print(f"Columns: {len(dataframe.columns)}")
    print(f"Saved: {output_path}")


if __name__ == "__main__":
    main()
