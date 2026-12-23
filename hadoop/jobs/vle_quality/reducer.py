#!/usr/bin/env python3
"""Classify repeated VLE composite keys without changing source records."""

import sys


def emit_counter(name, value=1):
    print(
        f"reporter:counter:EduPredictVLE,{name},{value}",
        file=sys.stderr,
    )


def emit_group(key, count, distinct_values, click_total):
    emit_counter("CompositeKeyGroups")
    if count == 1:
        emit_counter("UniqueKeyGroups")
        return

    emit_counter("RepeatedKeyGroups")
    emit_counter("RowsBeyondFirst", count - 1)

    classification = (
        "IDENTICAL_SUM_CLICK"
        if distinct_values == 1
        else "CONFLICTING_SUM_CLICK"
    )

    if distinct_values == 1:
        emit_counter("IdenticalRepeatedGroups")
    else:
        emit_counter("ConflictingRepeatedGroups")

    # One output record per repeated composite key.
    # click_total is descriptive only, not an approved aggregation policy.
    print(
        f"{key}\t{count}\t{distinct_values}\t"
        f"{click_total}\t{classification}"
    )


current_key = None
record_count = 0
click_total = 0
distinct_clicks = set()

for line in sys.stdin:
    line = line.rstrip("\n")
    if not line:
        continue

    try:
        key, raw_clicks = line.split("\t", 1)
        clicks = int(raw_clicks)
    except (ValueError, TypeError):
        emit_counter("MalformedShuffleValues")
        continue

    if current_key is not None and key != current_key:
        emit_group(
            current_key,
            record_count,
            len(distinct_clicks),
            click_total,
        )
        record_count = 0
        click_total = 0
        distinct_clicks.clear()

    current_key = key
    record_count += 1
    click_total += clicks
    distinct_clicks.add(clicks)

if current_key is not None:
    emit_group(
        current_key,
        record_count,
        len(distinct_clicks),
        click_total,
    )
