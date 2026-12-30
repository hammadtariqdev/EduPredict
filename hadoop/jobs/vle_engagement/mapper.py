#!/usr/bin/env python3
"""
EduPredict Job 3: VLE Engagement Aggregation Mapper.

Input:
    Job 2's eight-field tab-separated aggregation output.

Output:
    student-course-presentation key + JSON interaction record.

The mapper enriches each selected daily VLE record with its activity type
and prepares it for student-level aggregation in the reducer.
"""

import csv
import json
import os
import sys

# Hadoop distributes the production lookup file using the name "vle.csv".
# Local tests can override this path with VLE_LOOKUP_FILE.
LOOKUP_FILE = os.environ.get("VLE_LOOKUP_FILE", "vle.csv")

MAX_ACTIVITY_DAY = 28


def report_counter(group, name, amount=1):
    """Write a Hadoop Streaming counter to stderr."""
    print(
        f"reporter:counter:{group},{name},{amount}",
        file=sys.stderr,
    )


def load_vle_lookup(path):
    """
    Load VLE metadata into a dictionary.

    Dictionary key:
        (code_module, code_presentation, id_site)

    Dictionary value:
        activity_type

    Invalid or duplicate lookup records stop the mapper.
    """
    required_columns = {
        "id_site",
        "code_module",
        "code_presentation",
        "activity_type",
    }

    lookup = {}

    try:
        with open(path, newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            if not reader.fieldnames:
                raise ValueError("Lookup CSV is empty or has no header.")

            missing_columns = required_columns - set(reader.fieldnames)

            if missing_columns:
                raise ValueError(
                    "Lookup CSV is missing required columns: "
                    + ", ".join(sorted(missing_columns))
                )

            for line_number, row in enumerate(reader, start=2):
                module = (row["code_module"] or "").strip()
                presentation = (row["code_presentation"] or "").strip()
                site = (row["id_site"] or "").strip()
                activity_type = (row["activity_type"] or "").strip()

                if not all((module, presentation, site, activity_type)):
                    raise ValueError(
                        f"Invalid lookup record at line {line_number}: "
                        "required values must not be empty."
                    )

                key = (module, presentation, site)

                if key in lookup:
                    raise ValueError(
                        f"Duplicate VLE lookup key at line {line_number}: {key}"
                    )

                lookup[key] = activity_type

    except OSError as error:
        raise RuntimeError(f"Cannot open VLE lookup file '{path}': {error}") from error

    if not lookup:
        raise ValueError("VLE lookup contains no data records.")

    return lookup


def parse_job2_record(line):
    """
    Parse one Job 2 output record.

    Expected structure:
        composite_key, record_count, distinct_count,
        minimum, maximum, sum, selected, classification

    The composite key contains:
        module|presentation|student|site|day
    """
    fields = line.rstrip("\r\n").split("\t")

    if len(fields) != 8:
        raise ValueError(f"Expected 8 tab-separated fields, received {len(fields)}.")

    key_parts = fields[0].split("|")

    if len(key_parts) != 5:
        raise ValueError("Expected a five-part composite key.")

    module, presentation, student, site, date_text = key_parts

    if not all((module, presentation, student, site, date_text)):
        raise ValueError("Composite key contains an empty component.")

    try:
        activity_date = int(date_text)

        # Validate the numeric Job 2 fields.
        numeric_fields = [int(value) for value in fields[1:7]]

    except ValueError as error:
        raise ValueError(
            "Date or aggregation fields contain a non-integer value."
        ) from error

    if any(value < 0 for value in numeric_fields):
        raise ValueError("Job 2 aggregation fields must be non-negative.")

    selected_clicks = numeric_fields[5]

    return (
        module,
        presentation,
        student,
        site,
        activity_date,
        selected_clicks,
    )


def main():
    """Read Job 2 records and emit student-level intermediate records."""

    try:
        vle_lookup = load_vle_lookup(LOOKUP_FILE)

    except (RuntimeError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

    report_counter(
        "EduPredict",
        "VLELookupEntriesLoaded",
        len(vle_lookup),
    )

    for line in sys.stdin:
        if not line.strip():
            continue

        try:
            (
                module,
                presentation,
                student,
                site,
                activity_date,
                selected_clicks,
            ) = parse_job2_record(line)

        except ValueError:
            report_counter(
                "EduPredict",
                "VLEInvalidInputRecords",
            )
            continue

        # Ignore all activity occurring after the day-28 checkpoint.
        if activity_date > MAX_ACTIVITY_DAY:
            report_counter(
                "EduPredict",
                "VLEExcludedAfterCutoffRecords",
            )
            continue

        # Negative dates are intentionally retained.
        # They contribute to total engagement but not weekly features.
        lookup_key = (module, presentation, site)
        activity_type = vle_lookup.get(lookup_key, "")

        if not activity_type:
            report_counter(
                "EduPredict",
                "VLEUnknownMetadataRecords",
            )

        student_key = f"{module}|{presentation}|{student}"

        intermediate_value = {
            "date": activity_date,
            "id_site": site,
            "activity_type": activity_type,
            "selected_clicks": selected_clicks,
        }

        print(
            student_key
            + "\t"
            + json.dumps(
                intermediate_value,
                separators=(",", ":"),
            )
        )

        report_counter(
            "EduPredict",
            "VLEMappedRecords",
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())
