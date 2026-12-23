#!/usr/bin/env python3
"""Emit composite VLE keys and click counts for duplicate classification."""

import csv
import sys

EXPECTED_COLUMNS = 6

for line in sys.stdin:
    try:
        row = next(csv.reader([line]))
    except (csv.Error, StopIteration):
        print("reporter:counter:EduPredictVLE,MalformedRows,1", file=sys.stderr)
        continue

    if not row:
        continue

    # Hadoop may start a mapper on a split that does not contain the header.
    if row[0].strip() == "code_module":
        continue

    if len(row) < EXPECTED_COLUMNS:
        print("reporter:counter:EduPredictVLE,MalformedRows,1", file=sys.stderr)
        continue

    module, presentation, student, site, day, clicks = (
        value.strip() for value in row[:EXPECTED_COLUMNS]
    )

    try:
        click_count = int(clicks)
        if click_count < 0:
            raise ValueError("negative click count")
    except ValueError:
        print("reporter:counter:EduPredictVLE,InvalidClickValues,1", file=sys.stderr)
        continue

    if not all((module, presentation, student, site, day)):
        print("reporter:counter:EduPredictVLE,MissingKeyFields,1", file=sys.stderr)
        continue

    # OULAD identifiers and dates do not contain the pipe character.
    key = "|".join((module, presentation, student, site, day))
    print(f"{key}\t{click_count}")
