
#!/usr/bin/env python3
"""Run local integration tests for the VLE aggregation mapper and reducer."""

import subprocess
import sys
from collections import Counter
from pathlib import Path


JOB_DIR = Path(__file__).resolve().parent

MAPPER = JOB_DIR / "mapper.py"
REDUCER = JOB_DIR / "reducer.py"
INPUT = JOB_DIR / "test_input.csv"


def run_script(script, input_text):
    """Run a pipeline stage and return its output and error stream."""

    result = subprocess.run(
        [sys.executable, str(script)],
        input=input_text,
        capture_output=True,
        text=True,
        check=False,
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"{script.name} failed:\n{result.stderr}"
        )

    return result.stdout, result.stderr


def parse_counters(stderr):
    """Aggregate Hadoop-style counter updates from a local run."""

    totals = Counter()

    for line in stderr.splitlines():
        prefix = "reporter:counter:"

        if not line.startswith(prefix):
            continue

        group, name, value = line[len(prefix):].split(",", 2)
        totals[(group, name)] += int(value)

    return totals


def main():
    source = INPUT.read_text(encoding="utf-8")

    mapped, mapper_stderr = run_script(MAPPER, source)

    # Hadoop sorts mapper output by key before reducer processing.
    sorted_mapped = "".join(sorted(mapped.splitlines(keepends=True)))

    reduced, reducer_stderr = run_script(REDUCER, sorted_mapped)

    expected = [
        "AAA|2013J|100|500|-10\t2\t1\t4\t4\t8\t4\tIDENTICAL_REPEAT",
        "AAA|2013J|101|500|-10\t2\t2\t3\t8\t11\t8\tCONFLICTING_REPEAT",
        "AAA|2013J|102|500|-10\t1\t1\t5\t5\t5\t5\tUNIQUE",
        "BBB|2013J|200|600|0\t1\t1\t2\t2\t2\t2\tUNIQUE",
    ]

    actual = reduced.splitlines()

    if actual != expected:
        print("Expected output:")
        print("\n".join(expected))
        print("\nActual output:")
        print("\n".join(actual))
        raise AssertionError("Aggregation output did not match expectations.")

    mapper_counters = parse_counters(mapper_stderr)
    reducer_counters = parse_counters(reducer_stderr)

    group = "EduPredictVLEAggregation"

    expected_mapper = {
        "ValidInputRows": 6,
        "MissingKeyFields": 1,
        "InvalidClickValues": 2,
        "MalformedRows": 1,
    }

    expected_reducer = {
        "UniqueKeys": 2,
        "IdenticalRepeatedKeys": 1,
        "ConflictingRepeatedKeys": 1,
        "RowsCollapsed": 2,
        "OutputCompositeKeys": 4,
        "MinimumScenarioTotal": 14,
        "MaximumScenarioTotal": 19,
        "SumScenarioTotal": 26,
        "SelectedClickTotal": 19,
    }

    for name, expected_value in expected_mapper.items():
        actual_value = mapper_counters[(group, name)]
        if actual_value != expected_value:
            raise AssertionError(
                f"Mapper counter {name}: expected {expected_value}, "
                f"got {actual_value}"
            )

    for name, expected_value in expected_reducer.items():
        actual_value = reducer_counters[(group, name)]
        if actual_value != expected_value:
            raise AssertionError(
                f"Reducer counter {name}: expected {expected_value}, "
                f"got {actual_value}"
            )

    print("PASS: mapper and reducer integration tests")
    print(f"Valid input rows: {mapper_counters[(group, 'ValidInputRows')]}")
    print(f"Output composite keys: {len(actual)}")
    print(f"Primary selected total: {reducer_counters[(group, 'SelectedClickTotal')]}")
    print(f"Minimum scenario total: {reducer_counters[(group, 'MinimumScenarioTotal')]}")
    print(f"Maximum scenario total: {reducer_counters[(group, 'MaximumScenarioTotal')]}")
    print(f"Sum scenario total: {reducer_counters[(group, 'SumScenarioTotal')]}")


if __name__ == "__main__":
    main()
