#!/usr/bin/env python3
"""
Local integration test for EduPredict Job 3.

Runs:
    1. Job 3 mapper
    2. Hadoop-style shuffle and sort simulation
    3. Job 3 reducer
    4. Exact output validation
"""

import os
import subprocess
import sys
from pathlib import Path

JOB_DIR = Path(__file__).resolve().parent

MAPPER = JOB_DIR / "mapper.py"
REDUCER = JOB_DIR / "reducer.py"

INPUT_FILE = JOB_DIR / "test_input.tsv"
LOOKUP_FILE = JOB_DIR / "test_lookup.csv"


EXPECTED_OUTPUT = [
    "AAA\t2013J\t100001\t100\t9\t5\t4\t11.111111\t8\t18\t30\t42",
    "AAA\t2013J\t100002\t4\t2\t2\t2\t2.000000\t0\t0\t0\t4",
    "AAA\t2013J\t100003\t6\t1\t1\t0\t6.000000\t6\t0\t0\t0",
]


def run_mapper():
    """Run the mapper using the local test fixtures."""
    environment = os.environ.copy()
    environment["VLE_LOOKUP_FILE"] = str(LOOKUP_FILE)

    result = subprocess.run(
        [sys.executable, str(MAPPER)],
        input=INPUT_FILE.read_text(encoding="utf-8"),
        text=True,
        capture_output=True,
        cwd=JOB_DIR,
        env=environment,
        check=False,
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Mapper failed.\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        )

    return result


def run_reducer(mapper_records):
    """Sort mapper output and run the reducer."""
    sorted_records = sorted(mapper_records)

    reducer_input = "\n".join(sorted_records) + "\n"

    result = subprocess.run(
        [sys.executable, str(REDUCER)],
        input=reducer_input,
        text=True,
        capture_output=True,
        cwd=JOB_DIR,
        check=False,
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Reducer failed.\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        )

    return result


def validate_output(actual_output):
    """Compare the complete output against expected feature values."""
    actual_rows = [line for line in actual_output.splitlines() if line.strip()]

    if actual_rows != EXPECTED_OUTPUT:
        print("EXPECTED OUTPUT:")
        for row in EXPECTED_OUTPUT:
            print(repr(row))

        print("\nACTUAL OUTPUT:")
        for row in actual_rows:
            print(repr(row))

        raise AssertionError("Job 3 output does not match expected features.")

    for number, row in enumerate(actual_rows, start=1):
        if len(row.split("\t")) != 12:
            raise AssertionError(f"Output row {number} does not contain 12 fields.")

    print("PASS: Exact student-level feature values match.")
    print("PASS: Every output row contains 12 fields.")
    print("PASS: Three student-course-presentation groups produced.")


def main():
    """Execute and validate the complete local pipeline."""
    for path in (MAPPER, REDUCER, INPUT_FILE, LOOKUP_FILE):
        if not path.is_file():
            raise FileNotFoundError(f"Required test file not found: {path}")

    print("===== JOB 3 MAPPER =====")

    mapper_result = run_mapper()

    mapper_records = [
        line for line in mapper_result.stdout.splitlines() if line.strip()
    ]

    print(f"Mapper output records: {len(mapper_records)}")

    if len(mapper_records) != 12:
        raise AssertionError(f"Expected 12 mapper records, got {len(mapper_records)}.")

    if "VLEExcludedAfterCutoffRecords" not in mapper_result.stderr:
        raise AssertionError("Mapper did not report excluded cutoff records.")

    if "VLEUnknownMetadataRecords" not in mapper_result.stderr:
        raise AssertionError("Mapper did not report unknown metadata.")

    print("PASS: Day-28 cutoff and unknown metadata counters verified.")

    print("\n===== HADOOP SHUFFLE/SORT SIMULATION =====")

    sorted_records = sorted(mapper_records)

    print(f"Sorted intermediate records: {len(sorted_records)}")
    print("PASS: Intermediate records sorted by student grouping key.")

    print("\n===== JOB 3 REDUCER =====")

    reducer_result = run_reducer(mapper_records)

    print(f"Reducer output rows: {len(reducer_result.stdout.splitlines())}")

    print("\n===== OUTPUT VALIDATION =====")

    validate_output(reducer_result.stdout)

    print("\n===== JOB 3 LOCAL INTEGRATION TEST =====")
    print("PASS: Mapper -> Shuffle/Sort -> Reducer")


if __name__ == "__main__":
    main()
