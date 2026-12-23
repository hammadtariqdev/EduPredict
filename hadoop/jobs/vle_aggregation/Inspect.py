
#!/usr/bin/env python3
"""Validate the full VLE aggregation output stored in HDFS."""

import subprocess
import sys
from collections import Counter

HDFS_OUTPUT = "/edupredict/output/vle-aggregation-max-run-1"

EXPECTED = {
    "output_keys": 8_459_320,
    "input_rows": 10_655_280,
    "collapsed_rows": 2_195_960,
    "unique": 6_844_815,
    "identical": 435_431,
    "conflicting": 1_179_074,
    "minimum_total": 24_682_486,
    "maximum_total": 34_402_738,
    "sum_total": 39_605_099,
}


def main():
    command = [
        "hdfs",
        "dfs",
        "-cat",
        f"{HDFS_OUTPUT}/part-*",
    ]

    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )

    counts = Counter()
    totals = Counter()
    errors = []

    for line_number, line in enumerate(process.stdout, start=1):
        fields = line.rstrip("\n").split("\t")

        if len(fields) != 8:
            errors.append(
                f"Line {line_number}: expected 8 fields, "
                f"found {len(fields)}"
            )
            continue

        key, *values = fields

        if len(key.split("|")) != 5:
            errors.append(
                f"Line {line_number}: invalid composite key"
            )
            continue

        try:
            (
                record_count,
                distinct_count,
                minimum,
                maximum,
                total,
                selected,
            ) = map(int, values[:6])

            classification = values[6]

        except ValueError:
            errors.append(
                f"Line {line_number}: invalid numeric value"
            )
            continue

        if (
            record_count < 1
            or distinct_count < 1
            or distinct_count > record_count
            or minimum < 0
            or minimum > maximum
            or maximum > total
            or selected != maximum
        ):
            errors.append(
                f"Line {line_number}: aggregation invariant failed"
            )
            continue

        if record_count == 1:
            expected_classification = "UNIQUE"
        elif distinct_count == 1:
            expected_classification = "IDENTICAL_REPEAT"
        else:
            expected_classification = "CONFLICTING_REPEAT"

        if classification != expected_classification:
            errors.append(
                f"Line {line_number}: classification mismatch"
            )
            continue

        counts[classification] += 1
        counts["output_keys"] += 1
        counts["input_rows"] += record_count
        counts["collapsed_rows"] += record_count - 1

        totals["minimum_total"] += minimum
        totals["maximum_total"] += maximum
        totals["sum_total"] += total
        totals["selected_total"] += selected

    stderr = process.stderr.read()
    return_code = process.wait()

    if return_code != 0:
        print("HDFS read failed:")
        print(stderr)
        return 1

    print("\n===== OUTPUT VALIDATION =====")

    for name in (
        "output_keys",
        "input_rows",
        "collapsed_rows",
        "UNIQUE",
        "IDENTICAL_REPEAT",
        "CONFLICTING_REPEAT",
    ):
        print(f"{name}: {counts[name]}")

    print("\n===== CLICK TOTALS =====")

    for name in (
        "minimum_total",
        "maximum_total",
        "sum_total",
        "selected_total",
    ):
        print(f"{name}: {totals[name]}")

    print(f"\nValidation errors: {len(errors)}")

    if errors:
        for error in errors[:20]:
            print(f"ERROR: {error}")

        return 1

    expected_counts = {
        "output_keys": EXPECTED["output_keys"],
        "input_rows": EXPECTED["input_rows"],
        "collapsed_rows": EXPECTED["collapsed_rows"],
        "UNIQUE": EXPECTED["unique"],
        "IDENTICAL_REPEAT": EXPECTED["identical"],
        "CONFLICTING_REPEAT": EXPECTED["conflicting"],
    }

    expected_totals = {
        "minimum_total": EXPECTED["minimum_total"],
        "maximum_total": EXPECTED["maximum_total"],
        "sum_total": EXPECTED["sum_total"],
        "selected_total": EXPECTED["maximum_total"],
    }

    for name, expected in {
        **expected_counts,
        **expected_totals,
    }.items():
        actual = counts[name] if name in expected_counts else totals[name]

        if actual != expected:
            print(
                f"FAIL: {name}: expected {expected}, got {actual}"
            )
            return 1

    print("\nPASS: Full HDFS aggregation output validated.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
