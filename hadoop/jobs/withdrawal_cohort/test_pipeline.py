#!/usr/bin/env python3
"""
Local integration tests for EduPredict Job 4.

Exercises the actual mapper as a Hadoop Streaming subprocess using
temporary source files and distributed-cache equivalents.
"""

import csv
import hashlib
import hmac
import io
import os
import subprocess
import sys
import tempfile
from pathlib import Path

JOB_DIR = Path(__file__).resolve().parent
MAPPER = JOB_DIR / "mapper.py"

SECRET = b"edupredict-job4-test-secret-at-least-32-bytes"
EXPECTED_FIELDS = 19

STUDENT_COLUMNS = [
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

REGISTRATION_COLUMNS = [
    "code_module",
    "code_presentation",
    "id_student",
    "date_registration",
    "date_unregistration",
]

COURSE_COLUMNS = [
    "code_module",
    "code_presentation",
    "module_presentation_length",
]


def csv_text(columns, rows):
    """Serialize fixture rows using the real CSV format."""
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=columns)
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def student(
    module,
    presentation,
    student_id,
    outcome,
    registration_day="10",
    age_band="35-55",
    education="A Level or Equivalent",
):
    """Build one studentInfo fixture record."""
    return {
        "code_module": module,
        "code_presentation": presentation,
        "id_student": student_id,
        "gender": "M",
        "region": "East Anglian Region",
        "highest_education": education,
        "imd_band": "20-30%",
        "age_band": age_band,
        "num_of_prev_attempts": "0",
        "studied_credits": "60",
        "disability": "N",
        "final_result": outcome,
    }


def registration(module, presentation, student_id, registered, unregistered):
    """Build one registration fixture record."""
    return {
        "code_module": module,
        "code_presentation": presentation,
        "id_student": student_id,
        "date_registration": registered,
        "date_unregistration": unregistered,
    }


def write_fixture(path, content):
    """Write one temporary fixture file."""
    path.write_text(content, encoding="utf-8")


def run_mapper():
    """Run the real mapper with temporary distributed-cache files."""
    with tempfile.TemporaryDirectory(prefix="edupredict-job4-test-") as temp:
        directory = Path(temp)

        student_rows = [
            student("AAA", "2013J", "100001", "Withdrawn"),
            student(
                "BBB",
                "2013J",
                "100002",
                "Pass",
                "28",
                age_band="?",
                education="?",
            ),
            student("AAA", "2014J", "100001", "Fail", "10"),
            student("AAA", "2013J", "100003", "Pass"),
            student("AAA", "2013J", "100004", "Pass"),
            student("AAA", "2013J", "100005", "Withdrawn"),
            student("AAA", "2013J", "100006", "Withdrawn"),
            student("AAA", "2013J", "100007", "Pass"),
            student("AAA", "2013J", "100008", "Unknown"),
        ]

        registration_rows = [
            registration("AAA", "2013J", "100001", "0", "29"),
            registration("BBB", "2013J", "100002", "28", "?"),
            registration("AAA", "2014J", "100001", "10", "?"),
            registration("AAA", "2013J", "100003", "?", "?"),
            registration("AAA", "2013J", "100004", "29", "?"),
            registration("AAA", "2013J", "100005", "10", "?"),
            registration("AAA", "2013J", "100006", "10", "28"),
            registration("AAA", "2013J", "100007", "10", "20"),
            registration("AAA", "2013J", "100008", "10", "?"),
        ]

        course_rows = [
            {
                "code_module": "AAA",
                "code_presentation": "2013J",
                "module_presentation_length": "268",
            },
            {
                "code_module": "AAA",
                "code_presentation": "2014J",
                "module_presentation_length": "269",
            },
            {
                "code_module": "BBB",
                "code_presentation": "2013J",
                "module_presentation_length": "234",
            },
        ]

        # Job 3's 12-column TSV format:
        # identity + nine engagement features.
        engagement = "AAA\t2013J\t100001\t30\t3\t2\t2\t10.000000\t5\t10\t15\t0\n"

        student_file = directory / "studentInfo.csv"
        registration_file = directory / "studentRegistration.csv"
        courses_file = directory / "courses.csv"
        engagement_file = directory / "vle_engagement.tsv"
        secret_file = directory / "student_key.secret"

        write_fixture(
            student_file,
            csv_text(STUDENT_COLUMNS, student_rows),
        )
        write_fixture(
            registration_file,
            csv_text(REGISTRATION_COLUMNS, registration_rows),
        )
        write_fixture(
            courses_file,
            csv_text(COURSE_COLUMNS, course_rows),
        )
        write_fixture(engagement_file, engagement)
        secret_file.write_bytes(SECRET)

        environment = os.environ.copy()
        environment.update(
            {
                "REGISTRATION_FILE": str(registration_file),
                "COURSES_FILE": str(courses_file),
                "ENGAGEMENT_FILE": str(engagement_file),
                "STUDENT_KEY_SECRET_FILE": str(secret_file),
            }
        )

        input_buffer = io.StringIO(newline="")
        writer = csv.DictWriter(input_buffer, fieldnames=STUDENT_COLUMNS)
        writer.writeheader()
        writer.writerows(student_rows)

        return subprocess.run(
            [sys.executable, str(MAPPER)],
            input=input_buffer.getvalue(),
            text=True,
            capture_output=True,
            cwd=directory,
            env=environment,
            check=False,
        )


def test_eligibility_and_output():
    """Verify eligibility, zero-fill, pseudonyms, and exact output schema."""
    result = run_mapper()

    if result.returncode != 0:
        raise AssertionError(
            f"Mapper failed.\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        )

    records = [line for line in result.stdout.splitlines() if line.strip()]

    if len(records) != 3:
        raise AssertionError(f"Expected 3 eligible records, got {len(records)}.")

    rows = [record.split("\t") for record in records]

    for number, fields in enumerate(rows, start=1):
        if len(fields) != EXPECTED_FIELDS:
            raise AssertionError(
                f"Record {number}: expected {EXPECTED_FIELDS} fields, "
                f"got {len(fields)}."
            )

    # First record: eligible withdrawn student with VLE activity.
    withdrawn = rows[0]

    if withdrawn[1:3] != ["AAA", "2013J"]:
        raise AssertionError("Withdrawn record identity mismatch.")

    if withdrawn[3:12] != [
        "30",
        "3",
        "2",
        "2",
        "10.000000",
        "5",
        "10",
        "15",
        "0",
    ]:
        raise AssertionError("VLE engagement features were not preserved.")

    if withdrawn[18] != "1":
        raise AssertionError("Eligible withdrawn target must be 1.")

    # Second record: eligible student without VLE activity.
    zero_filled = rows[1]

    if zero_filled[3:12] != [
        "0",
        "0",
        "0",
        "0",
        "0.000000",
        "0",
        "0",
        "0",
        "0",
    ]:
        raise AssertionError("Missing VLE activity was not zero-filled.")

    if zero_filled[18] != "0":
        raise AssertionError("Pass target must be 0.")

    # Third record: same student in another presentation.
    second_presentation = rows[2]

    if second_presentation[1:3] != ["AAA", "2014J"]:
        raise AssertionError("Second presentation record mismatch.")

    if second_presentation[18] != "0":
        raise AssertionError("Fail target must be 0.")

    # Stable pseudonym across presentations.
    if withdrawn[0] != second_presentation[0]:
        raise AssertionError(
            "Same student received different pseudonyms across presentations."
        )

    expected_key = hmac.new(
        SECRET,
        b"100001",
        hashlib.sha256,
    ).hexdigest()

    if withdrawn[0] != expected_key:
        raise AssertionError("HMAC pseudonym does not match expected value.")

    # Raw identifiers must never appear in emitted output.
    if "100001" in result.stdout:
        raise AssertionError("Raw student ID leaked into output.")

    # Missing source categories should be normalized.
    if zero_filled[15] != "Unknown":
        raise AssertionError("Missing age band was not normalized.")

    if zero_filled[16] != "Unknown":
        raise AssertionError("Missing education was not normalized.")

    # Verify eligibility exclusion counters.
    expected_counters = [
        "ExcludedMissingRegistrationDate",
        "ExcludedRegisteredAfterDay28",
        "ExcludedWithdrawnMissingUnregistration",
        "ExcludedWithdrawnByDay28",
        "ExcludedNonWithdrawnWithUnregistration",
        "ExcludedUnsupportedOutcome",
        "EligibleWithVLE",
        "EligibleWithoutVLE",
    ]

    for counter in expected_counters:
        if counter not in result.stderr:
            raise AssertionError(f"Missing Hadoop counter: {counter}")

    print("PASS: Day-28 eligibility rules.")
    print("PASS: Registration cutoff boundary.")
    print("PASS: Withdrawn target derivation.")
    print("PASS: Non-withdrawn target derivation.")
    print("PASS: VLE feature preservation.")
    print("PASS: Missing VLE zero-fill.")
    print("PASS: Stable HMAC pseudonym across presentations.")
    print("PASS: Raw student IDs are not emitted.")
    print("PASS: Missing categorical values normalized.")
    print("PASS: Hadoop eligibility counters.")
    print(f"PASS: All {len(records)} output records contain 19 fields.")


def test_non_finite_engagement_rejected():
    """Ensure NaN is rejected by the engagement lookup loader."""
    with tempfile.TemporaryDirectory(prefix="edupredict-job4-invalid-") as temp:
        directory = Path(temp)

        student_file = directory / "studentInfo.csv"
        registration_file = directory / "studentRegistration.csv"
        courses_file = directory / "courses.csv"
        engagement_file = directory / "vle_engagement.tsv"
        secret_file = directory / "student_key.secret"

        write_fixture(
            student_file,
            csv_text(STUDENT_COLUMNS, []),
        )
        write_fixture(
            registration_file,
            csv_text(
                REGISTRATION_COLUMNS,
                [
                    registration("AAA", "2013J", "100001", "10", "29"),
                ],
            ),
        )
        write_fixture(
            courses_file,
            csv_text(
                COURSE_COLUMNS,
                [
                    {
                        "code_module": "AAA",
                        "code_presentation": "2013J",
                        "module_presentation_length": "268",
                    },
                ],
            ),
        )

        write_fixture(
            engagement_file,
            "AAA\t2013J\t100001\t30\t3\t2\t2\tNaN\t5\t10\t15\t0\n",
        )
        secret_file.write_bytes(SECRET)

        environment = os.environ.copy()
        environment.update(
            {
                "REGISTRATION_FILE": str(registration_file),
                "COURSES_FILE": str(courses_file),
                "ENGAGEMENT_FILE": str(engagement_file),
                "STUDENT_KEY_SECRET_FILE": str(secret_file),
            }
        )

        result = subprocess.run(
            [sys.executable, str(MAPPER)],
            input="",
            text=True,
            capture_output=True,
            cwd=directory,
            env=environment,
            check=False,
        )

        if result.returncode == 0:
            raise AssertionError("Mapper accepted a NaN engagement average.")

        if "Invalid average daily clicks" not in result.stderr:
            raise AssertionError(
                f"Mapper failed for an unexpected reason:\n{result.stderr}"
            )

    print("PASS: Non-finite engagement averages are rejected.")


def main():
    """Run all local Job 4 integration tests."""
    if not MAPPER.is_file():
        raise FileNotFoundError(f"Mapper not found: {MAPPER}")

    print("===== JOB 4 ELIGIBILITY AND INTEGRATION TESTS =====")
    test_eligibility_and_output()

    print("\n===== JOB 4 INVALID INPUT TESTS =====")
    test_non_finite_engagement_rejected()

    print("\nPASS: Job 4 local integration tests completed.")


if __name__ == "__main__":
    main()
