#!/usr/bin/env python3
"""
Validate the full Hadoop output produced by EduPredict Job 3.

Reads all part files from the configured HDFS output directory
and checks the student-level engagement feature records.
"""

import math
import subprocess
import sys

HDFS_OUTPUT = "/edupredict/output/vle-engagement-day28-run-1"

EXPECTED_FIELDS = 12
AVERAGE_ABS_TOLERANCE = 5.1e-7


def read_hdfs_output():
    """Read all output files from the Job 3 HDFS output directory."""
    result = subprocess.run(
        ["hdfs", "dfs", "-cat", f"{HDFS_OUTPUT}/part-*"],
        capture_output=True,
        text=True,
        check=False,
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Unable to read Job 3 HDFS output.\nSTDERR:\n{result.stderr}"
        )

    return result.stdout


def validate_output(output):
    """Validate every student-level feature record."""
    errors = []
    seen_keys = set()
    total_clicks_across_groups = 0
    inspected_records = 0

    for line_number, line in enumerate(output.splitlines(), start=1):
        if not line.strip():
            continue

        inspected_records += 1
        fields = line.split("\t")

        if len(fields) != EXPECTED_FIELDS:
            errors.append(
                f"Line {line_number}: expected {EXPECTED_FIELDS} fields, "
                f"got {len(fields)}"
            )
            continue

        (
            code_module,
            code_presentation,
            id_student,
            total_clicks_raw,
            active_days_raw,
            unique_resources_raw,
            activity_diversity_raw,
            average_daily_clicks_raw,
            week_1_raw,
            week_2_raw,
            week_3_raw,
            week_4_raw,
        ) = fields

        if not all(
            value.strip() for value in (code_module, code_presentation, id_student)
        ):
            errors.append(f"Line {line_number}: empty grouping key")
            continue

        key = (code_module, code_presentation, id_student)

        if key in seen_keys:
            errors.append(f"Line {line_number}: duplicate grouping key {key}")
        else:
            seen_keys.add(key)

        try:
            total_clicks = int(total_clicks_raw)
            active_days = int(active_days_raw)
            unique_resources = int(unique_resources_raw)
            activity_diversity = int(activity_diversity_raw)

            average_daily_clicks = float(average_daily_clicks_raw)

            weekly_clicks = [
                int(week_1_raw),
                int(week_2_raw),
                int(week_3_raw),
                int(week_4_raw),
            ]

        except ValueError:
            errors.append(f"Line {line_number}: invalid numeric field")
            continue

        if total_clicks < 0:
            errors.append(f"Line {line_number}: negative total clicks")

        if active_days <= 0:
            errors.append(f"Line {line_number}: active days must be positive")

        if unique_resources <= 0:
            errors.append(f"Line {line_number}: unique resources must be positive")

        if activity_diversity < 0:
            errors.append(f"Line {line_number}: negative activity type diversity")

        if activity_diversity > unique_resources:
            errors.append(f"Line {line_number}: activity diversity exceeds resources")

        if not math.isfinite(average_daily_clicks):
            errors.append(f"Line {line_number}: average daily clicks is not finite")
        elif average_daily_clicks < 0:
            errors.append(f"Line {line_number}: average daily clicks is negative")
        elif not math.isclose(
            average_daily_clicks,
            total_clicks / active_days,
            rel_tol=0.0,
            abs_tol=AVERAGE_ABS_TOLERANCE,
        ):
            errors.append(f"Line {line_number}: average daily clicks mismatch")

        if any(clicks < 0 for clicks in weekly_clicks):
            errors.append(f"Line {line_number}: negative weekly clicks")

        if sum(weekly_clicks) > total_clicks:
            errors.append(f"Line {line_number}: weekly clicks exceed total clicks")

        total_clicks_across_groups += total_clicks

    print("===== JOB 3 FULL OUTPUT VALIDATION =====")
    print(f"Records inspected: {inspected_records}")
    print(f"Unique grouping keys: {len(seen_keys)}")
    print(f"Total clicks across groups: {total_clicks_across_groups}")
    print(f"Validation errors: {len(errors)}")

    if errors:
        print("\nFirst validation errors:")
        for error in errors[:20]:
            print(error)

        return False

    print("\nPASS: All Job 3 output records passed validation.")
    return True


def main():
    """Read and validate the full HDFS output."""
    try:
        output = read_hdfs_output()
        success = validate_output(output)

    except (OSError, RuntimeError) as exc:
        print(f"VALIDATION FAILED: {exc}", file=sys.stderr)
        return 1

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
