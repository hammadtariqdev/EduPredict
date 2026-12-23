
#!/usr/bin/env python3
"""Validate OULAD VLE rows and emit composite keys with click counts."""

import csv
import sys

EXPECTED_COLUMNS = 6
COUNTER_GROUP = "EduPredictVLEAggregation"


def emit_counter(name, value=1):
    print(
        f"reporter:counter:{COUNTER_GROUP},{name},{value}",
        file=sys.stderr,
    )


for line in sys.stdin:
    try:
        row = next(csv.reader([line]))
    except (csv.Error, StopIteration):
        emit_counter("MalformedRows")
        continue

    if not row:
        continue

    # Hadoop may send the CSV header to more than one mapper.
    if row[0].strip() == "code_module":
        continue

    if len(row) != EXPECTED_COLUMNS:
        emit_counter("MalformedRows")
        continue

    module, presentation, student, site, day, clicks = (
        value.strip() for value in row
    )

    if not all((module, presentation, student, site, day)):
        emit_counter("MissingKeyFields")
        continue

    try:
        click_count = int(clicks)
        if click_count < 0:
            raise ValueError("Negative click count")
    except ValueError:
        emit_counter("InvalidClickValues")
        continue

    # The five key fields identify one student-resource-day record.
    key = "|".join((module, presentation, student, site, day))

    print(f"{key}\t{click_count}")
    emit_counter("ValidInputRows")
