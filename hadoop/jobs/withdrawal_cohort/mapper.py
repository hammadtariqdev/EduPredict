#!/usr/bin/env python3
"""
EduPredict Job 4: Day-28 withdrawal cohort integration mapper.

Input:
    One CSV record from OULAD studentInfo.csv.

Side inputs:
    studentRegistration.csv
    courses.csv
    Job 3 VLE engagement output (12 TSV fields)
    A private HMAC key file

Output:
    One 19-field TSV record for each eligible student-course-presentation.

The mapper:
    1. Validates the source record.
    2. Applies the agreed day-28 eligibility rules.
    3. Joins registration, course, and VLE engagement data.
    4. Zero-fills eligible students without VLE activity.
    5. Pseudonymizes id_student using HMAC-SHA256.
    6. Emits the final analytical row without exposing id_student.
"""

import csv
import hashlib
import hmac
import math
import os
import sys

REGISTRATION_FILE = os.environ.get("REGISTRATION_FILE", "studentRegistration.csv")
COURSES_FILE = os.environ.get("COURSES_FILE", "courses.csv")
ENGAGEMENT_FILE = os.environ.get("ENGAGEMENT_FILE", "vle_engagement.tsv")
SECRET_FILE = os.environ.get("STUDENT_KEY_SECRET_FILE", "student_key.secret")

MAX_ACTIVITY_DAY = 28

STUDENT_INFO_COLUMNS = [
    "code_module",
    "code_presentation",
    "id_student",
    "gender",
    "region",
    "highest_education",
    "imd_band",
    "age_band",
    "num_of_prev_attempts",
    "studied_credits",
    "disability",
    "final_result",
]

ENGAGEMENT_COLUMNS = [
    "code_module",
    "code_presentation",
    "id_student",
    "total_clicks",
    "active_days",
    "unique_resources",
    "activity_type_diversity",
    "average_daily_clicks",
    "week_1_clicks",
    "week_2_clicks",
    "week_3_clicks",
    "week_4_clicks",
]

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

ZERO_ENGAGEMENT = (
    "0",
    "0",
    "0",
    "0",
    "0.000000",
    "0",
    "0",
    "0",
    "0",
)


def report_counter(group, name, amount=1):
    """Send a Hadoop Streaming counter to stderr."""
    print(f"reporter:counter:{group},{name},{amount}", file=sys.stderr)


def required_value(row, column, line_number, source_name):
    """Return a required, non-empty CSV field."""
    value = (row.get(column) or "").strip()

    if not value:
        raise ValueError(
            f"{source_name} line {line_number}: required field '{column}' is empty."
        )

    return value


def load_registration_lookup(path):
    """
    Load registration dates.

    Key:
        (code_module, code_presentation, id_student)

    Value:
        (date_registration, date_unregistration or None)
    """
    required = {
        "code_module",
        "code_presentation",
        "id_student",
        "date_registration",
        "date_unregistration",
    }
    lookup = {}

    with open(path, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError(f"Registration file has an invalid header: {path}")

        for line_number, row in enumerate(reader, start=2):
            key = (
                required_value(row, "code_module", line_number, path),
                required_value(row, "code_presentation", line_number, path),
                required_value(row, "id_student", line_number, path),
            )

            if key in lookup:
                raise ValueError(
                    f"Duplicate registration key at line {line_number}: {key}"
                )

            registration_raw = (row.get("date_registration") or "").strip()
            unregistration_raw = (row.get("date_unregistration") or "").strip()

            try:
                registration_day = (
                    None if registration_raw in ("", "?") else int(registration_raw)
                )
                unregistration_day = (
                    None if unregistration_raw in ("", "?") else int(unregistration_raw)
                )
            except ValueError as error:
                raise ValueError(
                    f"Invalid registration date at line {line_number}: {key}"
                ) from error

            lookup[key] = (registration_day, unregistration_day)

    if not lookup:
        raise ValueError("Registration lookup contains no records.")

    return lookup


def load_course_lookup(path):
    """
    Load module presentation durations.

    Key:
        (code_module, code_presentation)

    Value:
        module_presentation_length
    """
    required = {
        "code_module",
        "code_presentation",
        "module_presentation_length",
    }
    lookup = {}

    with open(path, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError(f"Courses file has an invalid header: {path}")

        for line_number, row in enumerate(reader, start=2):
            key = (
                required_value(row, "code_module", line_number, path),
                required_value(row, "code_presentation", line_number, path),
            )

            if key in lookup:
                raise ValueError(f"Duplicate course key at line {line_number}: {key}")

            raw_duration = required_value(
                row, "module_presentation_length", line_number, path
            )

            try:
                duration = int(raw_duration)
            except ValueError as error:
                raise ValueError(
                    f"Invalid course duration at line {line_number}: {key}"
                ) from error

            if duration <= 0:
                raise ValueError(
                    f"Non-positive course duration at line {line_number}: {key}"
                )

            lookup[key] = duration

    if not lookup:
        raise ValueError("Course lookup contains no records.")

    return lookup


def load_engagement_lookup(path):
    """
    Load Job 3's 12-column TSV output.

    Key:
        (code_module, code_presentation, id_student)

    Value:
        The nine engagement feature fields.
    """
    lookup = {}

    with open(path, encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            fields = line.rstrip("\n").split("\t")

            if len(fields) != len(ENGAGEMENT_COLUMNS):
                raise ValueError(
                    f"Job 3 output line {line_number}: expected "
                    f"{len(ENGAGEMENT_COLUMNS)} fields, got {len(fields)}."
                )

            key = tuple(fields[:3])

            if not all(key):
                raise ValueError(
                    f"Job 3 output line {line_number}: empty identity field."
                )

            if key in lookup:
                raise ValueError(
                    f"Duplicate Job 3 engagement key at line {line_number}: {key}"
                )

            try:
                for value in fields[3:7] + fields[8:12]:
                    int(value)

                average = float(fields[7])
            except ValueError as error:
                raise ValueError(
                    f"Invalid numeric feature at Job 3 line {line_number}."
                ) from error

            if not math.isfinite(average) or average < 0:
                raise ValueError(
                    f"Invalid average daily clicks at Job 3 line {line_number}."
                )

            lookup[key] = tuple(fields[3:])

    if not lookup:
        raise ValueError("Job 3 engagement lookup is empty.")

    return lookup


def load_secret(path):
    """Read the private HMAC key distributed to the mapper."""
    with open(path, "rb") as file:
        secret = file.read()

    if len(secret) < 32:
        raise ValueError("HMAC secret must contain at least 32 bytes.")

    return secret


def make_student_key(student_id, secret):
    """
    Generate a stable pseudonym for the student.

    The same student receives the same key across presentations.
    The original student ID is never emitted.
    """
    digest = hmac.new(
        secret,
        student_id.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    return digest


def normalize_category(value):
    """Represent missing categorical values explicitly."""
    value = (value or "").strip()
    return "Unknown" if value in ("", "?") else value


def parse_student_info(line, line_number):
    """Parse one source CSV record using the documented column order."""
    try:
        fields = next(csv.reader([line]))
    except csv.Error as error:
        raise ValueError(
            f"Invalid studentInfo CSV record at input line {line_number}."
        ) from error

    if len(fields) != len(STUDENT_INFO_COLUMNS):
        raise ValueError(
            f"studentInfo input line {line_number}: expected "
            f"{len(STUDENT_INFO_COLUMNS)} fields, got {len(fields)}."
        )

    return {
        column: value.strip() for column, value in zip(STUDENT_INFO_COLUMNS, fields)
    }


def main():
    """Load side inputs once, then process studentInfo records."""
    registration_lookup = load_registration_lookup(REGISTRATION_FILE)
    course_lookup = load_course_lookup(COURSES_FILE)
    engagement_lookup = load_engagement_lookup(ENGAGEMENT_FILE)
    secret = load_secret(SECRET_FILE)

    report_counter("Job4", "RegistrationLookupEntries", len(registration_lookup))
    report_counter("Job4", "CourseLookupEntries", len(course_lookup))
    report_counter("Job4", "EngagementLookupEntries", len(engagement_lookup))

    for line_number, line in enumerate(sys.stdin, start=1):
        if not line.strip():
            report_counter("Job4", "EmptyInputLines")
            continue

        row = parse_student_info(line, line_number)

        # Hadoop Streaming may send the CSV header as an input record.
        if row["code_module"] == "code_module":
            report_counter("Job4", "InputHeadersSkipped")
            continue

        report_counter("Job4", "StudentInfoRecords")

        module = row["code_module"]
        presentation = row["code_presentation"]
        student_id = row["id_student"]
        outcome = row["final_result"]

        if not all((module, presentation, student_id, outcome)):
            raise ValueError(
                f"studentInfo input line {line_number}: "
                "identity and final_result fields must not be empty."
            )

        identity = (module, presentation, student_id)
        course_key = (module, presentation)

        if identity not in registration_lookup:
            raise ValueError(
                f"Missing registration record for student-course key: {identity}"
            )

        if course_key not in course_lookup:
            raise ValueError(f"Missing course presentation: {course_key}")

        registration_day, unregistration_day = registration_lookup[identity]

        # Apply the agreed eligibility rules.
        if registration_day is None:
            report_counter("Job4", "ExcludedMissingRegistrationDate")
            continue

        if registration_day > MAX_ACTIVITY_DAY:
            report_counter("Job4", "ExcludedRegisteredAfterDay28")
            continue

        if outcome == "Withdrawn":
            if unregistration_day is None:
                report_counter("Job4", "ExcludedWithdrawnMissingUnregistration")
                continue

            if unregistration_day <= MAX_ACTIVITY_DAY:
                report_counter("Job4", "ExcludedWithdrawnByDay28")
                continue

            withdrawal_risk = "1"

        elif outcome in ("Pass", "Fail", "Distinction"):
            if unregistration_day is not None:
                report_counter("Job4", "ExcludedNonWithdrawnWithUnregistration")
                continue

            withdrawal_risk = "0"

        else:
            report_counter("Job4", "ExcludedUnsupportedOutcome")
            continue

        # Build the exact Job 3 composite key.
        engagement_key = identity
        engagement = engagement_lookup.get(engagement_key)

        if engagement is None:
            engagement = ZERO_ENGAGEMENT
            report_counter("Job4", "EligibleWithoutVLE")
        else:
            report_counter("Job4", "EligibleWithVLE")

        try:
            previous_attempts = int(row["num_of_prev_attempts"])
            studied_credits = int(row["studied_credits"])
        except ValueError as error:
            raise ValueError(
                f"Invalid numeric student feature for key: {identity}"
            ) from error

        if previous_attempts < 0 or studied_credits <= 0:
            raise ValueError(f"Out-of-range student feature for key: {identity}")

        student_key = make_student_key(student_id, secret)

        output = [
            student_key,
            module,
            presentation,
            *engagement,
            str(registration_day),
            str(previous_attempts),
            str(studied_credits),
            normalize_category(row["age_band"]),
            normalize_category(row["highest_education"]),
            str(course_lookup[course_key]),
            withdrawal_risk,
        ]

        if len(output) != len(OUTPUT_COLUMNS):
            raise RuntimeError(f"Internal output schema error for key: {identity}")

        if any("\t" in value or "\n" in value for value in output):
            raise ValueError(f"Output contains a TSV delimiter for key: {identity}")

        print("\t".join(output))
        report_counter("Job4", "EligibleCohortRecords")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, csv.Error) as error:
        print(f"Job 4 mapper error: {error}", file=sys.stderr)
        sys.exit(1)
