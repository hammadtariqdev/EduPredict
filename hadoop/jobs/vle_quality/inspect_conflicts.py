import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]

DEFAULT_INPUT = (
    PROJECT_ROOT / "data" / "raw" / "oulad" / "studentVle.csv"
)

KEY_FIELDS = (
    "code_module",
    "code_presentation",
    "id_student",
    "id_site",
    "date",
)

# Conflicting examples taken from our previous inspection report.
DEFAULT_KEYS = (
    "AAA|2013J|100893|546644|228",
    "AAA|2013J|100893|546644|243",
    "AAA|2013J|100893|546650|250",
    "AAA|2013J|100893|546650|37",
    "AAA|2013J|100893|546652|-9",
)


def parse_key(value):
    """Validate and return a composite key supplied on the command line."""
    parts = value.split("|")

    if len(parts) != len(KEY_FIELDS):
        raise argparse.ArgumentTypeError(
            f"Invalid key: {value!r}. Expected five fields separated by '|'."
        )

    if any(not part.strip() for part in parts):
        raise argparse.ArgumentTypeError(
            f"Invalid key: {value!r}. Key fields cannot be empty."
        )

    return value


def build_key(row):
    """Build the composite key from one original CSV record."""
    return "|".join(row[field] for field in KEY_FIELDS)


def inspect_conflicts(input_path, target_keys):
    """Stream the source CSV and print every record matching a target key."""
    targets = set(target_keys)
    matches = Counter()

    print("\n========== ORIGINAL CONFLICT INVESTIGATION ==========")
    print(f"Input file: {input_path}")
    print(f"Target keys: {len(targets)}")
    print("\n--- Matching Original Records ---")

    with input_path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as source_file:

        reader = csv.DictReader(source_file)

        if reader.fieldnames is None:
            raise RuntimeError("The input CSV has no header.")

        missing_fields = set(KEY_FIELDS) - set(reader.fieldnames)

        if missing_fields:
            raise RuntimeError(
                f"CSV is missing required key fields: {sorted(missing_fields)}"
            )

        for line_number, row in enumerate(reader, start=2):
            key = build_key(row)

            if key not in targets:
                continue

            matches[key] += 1

            print(f"\nSource CSV line: {line_number}")
            print(f"Composite key: {key}")
            print(
                json.dumps(
                    row,
                    indent=2,
                    ensure_ascii=False,
                )
            )

    print("\n--- Investigation Summary ---")

    for key in target_keys:
        count = matches[key]
        status = "FOUND" if count else "NOT FOUND"

        print(f"{status:9} | {count:2} records | {key}")

    print("\nTotal matching records:", sum(matches.values()))
    print("=====================================================\n")


def main():
    parser = argparse.ArgumentParser(
        description="Inspect original OULAD records for conflicting VLE keys."
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT,
        help="Path to the original studentVle.csv file.",
    )

    parser.add_argument(
        "--key",
        action="append",
        type=parse_key,
        help="Composite key to investigate. Can be supplied multiple times.",
    )

    args = parser.parse_args()

    if not args.input.is_file():
        print(
            f"Input CSV not found: {args.input}",
            file=sys.stderr,
        )
        return 1

    target_keys = args.key if args.key else list(DEFAULT_KEYS)

    try:
        inspect_conflicts(args.input, target_keys)
    except (OSError, csv.Error, RuntimeError, KeyError) as error:
        print(f"Investigation failed: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())