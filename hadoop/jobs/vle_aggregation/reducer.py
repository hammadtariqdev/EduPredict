
#!/usr/bin/env python3
"""Aggregate repeated OULAD VLE keys using the maximum click count."""

import sys

COUNTER_GROUP = "EduPredictVLEAggregation"


def emit_counter(name, value=1):
    print(
        f"reporter:counter:{COUNTER_GROUP},{name},{value}",
        file=sys.stderr,
    )


def emit_group(key, values):
    """Emit one analytical record and account for its aggregation."""

    record_count = len(values)
    distinct_count = len(set(values))

    minimum = min(values)
    maximum = max(values)
    total = sum(values)

    selected = maximum

    if record_count == 1:
        classification = "UNIQUE"
        emit_counter("UniqueKeys")
    elif distinct_count == 1:
        classification = "IDENTICAL_REPEAT"
        emit_counter("IdenticalRepeatedKeys")
    else:
        classification = "CONFLICTING_REPEAT"
        emit_counter("ConflictingRepeatedKeys")

    if record_count > 1:
        emit_counter("RowsCollapsed", record_count - 1)

    emit_counter("OutputCompositeKeys")
    emit_counter("MinimumScenarioTotal", minimum)
    emit_counter("MaximumScenarioTotal", maximum)
    emit_counter("SumScenarioTotal", total)
    emit_counter("SelectedClickTotal", selected)

    # Output columns:
    # key, record_count, distinct_count, min, max, sum, selected, status
    print(
        f"{key}\t{record_count}\t{distinct_count}\t"
        f"{minimum}\t{maximum}\t{total}\t{selected}\t{classification}"
    )


current_key = None
current_values = []

for line in sys.stdin:
    line = line.rstrip("\n")

    if not line:
        continue

    try:
        key, raw_clicks = line.split("\t", 1)
        clicks = int(raw_clicks)

        if not key or clicks < 0:
            raise ValueError("Invalid key or click count")

    except ValueError:
        emit_counter("MalformedShuffleValues")
        continue

    if current_key is not None and key != current_key:
        emit_group(current_key, current_values)
        current_values = []

    current_key = key
    current_values.append(clicks)


if current_key is not None:
    emit_group(current_key, current_values)
