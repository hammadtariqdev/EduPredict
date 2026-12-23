
#!/usr/bin/env python3
"""Inspect repeated VLE groups produced by the VLE quality MapReduce job."""

import argparse
import csv
import heapq
import subprocess
import sys
from collections import Counter


DEFAULT_OUTPUT = "/edupredict/output/vle-quality-run-1"

EXPECTED_COLUMNS = 5

CLASSIFICATIONS = (
    "IDENTICAL_SUM_CLICK",
    "CONFLICTING_SUM_CLICK",
)


def parse_output_line(line):
    """Parse one reducer output record into its component fields."""

    row = next(csv.reader([line], delimiter="\t"))

    if len(row) != EXPECTED_COLUMNS:
        raise ValueError("Unexpected number of output columns")

    key = row[0]
    record_count = int(row[1])
    distinct_click_count = int(row[2])
    click_total = int(row[3])
    classification = row[4]

    if classification not in CLASSIFICATIONS:
        raise ValueError("Unknown classification")

    return {
        "key": key,
        "record_count": record_count,
        "distinct_click_count": distinct_click_count,
        "click_total": click_total,
        "classification": classification,
    }


def inspect_output(output_path, sample_size, top_size):
    """Read reducer output from HDFS and collect inspection statistics."""

    command = [
        "hdfs",
        "dfs",
        "-cat",
        f"{output_path}/part-*",
    ]

    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        text=True,
    )

    classification_counts = Counter()
    group_size_distribution = Counter()
    distinct_value_distribution = Counter()

    samples = {
        classification: []
        for classification in CLASSIFICATIONS
    }

    largest_groups = []
    total_groups = 0
    invalid_rows = 0

    assert process.stdout is not None

    for line in process.stdout:
        try:
            record = parse_output_line(line.rstrip("\n"))
        except (csv.Error, ValueError, StopIteration):
            invalid_rows += 1
            continue

        total_groups += 1

        classification = record["classification"]
        record_count = record["record_count"]
        distinct_count = record["distinct_click_count"]

        classification_counts[classification] += 1
        group_size_distribution[record_count] += 1
        distinct_value_distribution[distinct_count] += 1

        if len(samples[classification]) < sample_size:
            samples[classification].append(record)

        if top_size > 0:
            group = (
                record_count,
                record["key"],
                distinct_count,
                record["click_total"],
                classification,
            )

            if len(largest_groups) < top_size:
                heapq.heappush(largest_groups, group)
            elif group > largest_groups[0]:
                heapq.heapreplace(largest_groups, group)

    process.stdout.close()
    return_code = process.wait()

    if return_code != 0:
        raise RuntimeError(
            f"HDFS command failed with exit code {return_code}"
        )

    return {
        "total_groups": total_groups,
        "invalid_rows": invalid_rows,
        "classification_counts": classification_counts,
        "group_size_distribution": group_size_distribution,
        "distinct_value_distribution": distinct_value_distribution,
        "samples": samples,
        "largest_groups": sorted(largest_groups, reverse=True),
    }


def print_report(stats):
    """Display the collected inspection statistics."""

    print("\n========== VLE QUALITY INSPECTION ==========\n")

    print(f"Repeated groups inspected: {stats['total_groups']:,}")
    print(f"Invalid output rows:       {stats['invalid_rows']:,}")

    print("\n--- Classification Distribution ---")

    for classification in CLASSIFICATIONS:
        count = stats["classification_counts"][classification]
        print(f"{classification:<28} {count:>12,}")

    print("\n--- Repeated Group Size Distribution ---")
    print("Records per group | Number of groups")

    for size, count in sorted(
        stats["group_size_distribution"].items()
    ):
        print(f"{size:>17} | {count:>15,}")

    print("\n--- Distinct Click Values per Group ---")
    print("Distinct values | Number of groups")

    for size, count in sorted(
        stats["distinct_value_distribution"].items()
    ):
        print(f"{size:>15} | {count:>15,}")

    print("\n--- Largest Repeated Groups ---")

    for record in stats["largest_groups"]:
        count, key, distinct, click_total, classification = record

        print(
            f"Records: {count} | "
            f"Distinct values: {distinct} | "
            f"Click total: {click_total} | "
            f"{classification}\n"
            f"  Key: {key}"
        )

    print("\n--- Classification Samples ---")

    for classification, records in stats["samples"].items():
        print(f"\n{classification}:")

        for record in records:
            print(
                f"  Key: {record['key']} | "
                f"Records: {record['record_count']} | "
                f"Distinct values: {record['distinct_click_count']} | "
                f"Click total: {record['click_total']}"
            )

    print("\n============================================\n")


def main():
    parser = argparse.ArgumentParser(
        description="Inspect repeated VLE records from HDFS."
    )

    parser.add_argument(
        "--output",
        default=DEFAULT_OUTPUT,
        help="HDFS output directory of the VLE quality job.",
    )

    parser.add_argument(
        "--samples",
        type=int,
        default=5,
        help="Number of sample groups per classification.",
    )

    parser.add_argument(
        "--top",
        type=int,
        default=10,
        help="Number of largest groups to display.",
    )

    args = parser.parse_args()

    if args.samples < 0 or args.top < 0:
        parser.error("--samples and --top must be nonnegative")

    try:
        stats = inspect_output(
            args.output,
            args.samples,
            args.top,
        )

        print_report(stats)

    except (OSError, RuntimeError) as error:
        print(f"Inspection failed: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
