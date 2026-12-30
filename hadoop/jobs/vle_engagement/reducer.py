#!/usr/bin/env python3
"""Reduce VLE interactions into student-level engagement features."""

import json
import sys

COUNTER_GROUP = "EduPredictVLEEngagement"
MAX_ACTIVITY_DAY = 28


def report_counter(counter_name):
    """Report a Hadoop Streaming counter."""
    print(
        f"reporter:counter:{COUNTER_GROUP},{counter_name},1",
        file=sys.stderr,
    )


def parse_student_key(key):
    """Validate and parse module|presentation|student grouping keys."""
    parts = key.split("|")

    if len(parts) != 3 or any(not part.strip() for part in parts):
        raise ValueError(f"Invalid student key: {key!r}")

    return tuple(parts)


def parse_interaction(value):
    """Parse and validate one JSON interaction emitted by the mapper."""
    try:
        interaction = json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValueError("Invalid interaction JSON") from exc

    if not isinstance(interaction, dict):
        raise ValueError("Interaction must be a JSON object")

    required_fields = {
        "date",
        "id_site",
        "activity_type",
        "selected_clicks",
    }

    if not required_fields.issubset(interaction):
        raise ValueError("Interaction is missing required fields")

    date = interaction["date"]
    id_site = interaction["id_site"]
    activity_type = interaction["activity_type"]
    selected_clicks = interaction["selected_clicks"]

    if isinstance(date, bool) or not isinstance(date, int):
        raise ValueError("Interaction date must be an integer")

    if id_site is None or not str(id_site).strip():
        raise ValueError("Interaction id_site cannot be empty")

    if activity_type is not None and not isinstance(activity_type, str):
        raise ValueError("Interaction activity_type must be a string or null")

    if (
        isinstance(selected_clicks, bool)
        or not isinstance(selected_clicks, int)
        or selected_clicks < 0
    ):
        raise ValueError("selected_clicks must be a non-negative integer")

    return {
        "date": date,
        "id_site": str(id_site),
        "activity_type": activity_type,
        "selected_clicks": selected_clicks,
    }


def create_accumulator():
    """Create the state used to aggregate one student's interactions."""
    return {
        "total_clicks": 0,
        "active_days": set(),
        "unique_resources": set(),
        "activity_types": set(),
        "week_1_clicks": 0,
        "week_2_clicks": 0,
        "week_3_clicks": 0,
        "week_4_clicks": 0,
        "valid_records": 0,
    }


def add_interaction(accumulator, interaction):
    """Add an eligible interaction to a student's aggregate features."""
    date = interaction["date"]

    if date > MAX_ACTIVITY_DAY:
        return False

    clicks = interaction["selected_clicks"]

    accumulator["total_clicks"] += clicks
    accumulator["active_days"].add(date)
    accumulator["unique_resources"].add(interaction["id_site"])

    activity_type = interaction["activity_type"]
    if activity_type is not None and activity_type.strip():
        accumulator["activity_types"].add(activity_type)

    if 0 <= date <= 6:
        accumulator["week_1_clicks"] += clicks
    elif 7 <= date <= 13:
        accumulator["week_2_clicks"] += clicks
    elif 14 <= date <= 20:
        accumulator["week_3_clicks"] += clicks
    elif 21 <= date <= 28:
        accumulator["week_4_clicks"] += clicks

    accumulator["valid_records"] += 1
    return True


def emit_student_features(student_key, accumulator):
    """Write one tab-separated student feature record."""
    code_module, code_presentation, id_student = student_key

    total_clicks = accumulator["total_clicks"]
    active_days = len(accumulator["active_days"])

    average_daily_clicks = total_clicks / active_days if active_days else 0.0

    output_fields = [
        code_module,
        code_presentation,
        id_student,
        str(total_clicks),
        str(active_days),
        str(len(accumulator["unique_resources"])),
        str(len(accumulator["activity_types"])),
        f"{average_daily_clicks:.6f}",
        str(accumulator["week_1_clicks"]),
        str(accumulator["week_2_clicks"]),
        str(accumulator["week_3_clicks"]),
        str(accumulator["week_4_clicks"]),
    ]

    print("\t".join(output_fields))


def main():
    """Process Hadoop's sorted intermediate records one student at a time."""
    current_key = None
    current_student_key = None
    accumulator = None

    for line in sys.stdin:
        line = line.rstrip("\n")

        if not line:
            continue

        try:
            key, value = line.split("\t", 1)
            student_key = parse_student_key(key)
        except ValueError:
            report_counter("ReducerInvalidInputRecords")
            continue

        # A key change means the previous student's group is complete.
        if current_key is not None and key != current_key:
            emit_student_features(current_student_key, accumulator)
            accumulator = None

        if current_key != key:
            current_key = key
            current_student_key = student_key
            accumulator = create_accumulator()

        try:
            interaction = parse_interaction(value)
        except ValueError:
            report_counter("ReducerInvalidInteractionRecords")
            continue

        if add_interaction(accumulator, interaction):
            report_counter("ReducerValidInteractionRecords")

    # Flush the final student group after input ends.
    if current_key is not None and accumulator is not None:
        emit_student_features(current_student_key, accumulator)

    return 0


if __name__ == "__main__":
    sys.exit(main())
