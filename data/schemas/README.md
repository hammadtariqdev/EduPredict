# EduPredict — Dataset Schema Files

The authoritative dataset definitions and analytical data contracts are
documented in [`../../docs/DATA_DICTIONARY.md`](../../docs/DATA_DICTIONARY.md).

## Initial analytical CSV files

The following files describe the proposed institutional analytical data
model. They are not all extracted directly from OULAD.

| File | Purpose |
|---|---|
| `students.csv` | Pseudonymous student attributes |
| `courses.csv` | Course reference data |
| `terms.csv` | Academic-term reference data |
| `enrollments.csv` | Student-course-term enrolment history |
| `assessments.csv` | Assessment definitions and maximum marks |
| `assessment_results.csv` | Student assessment outcomes |
| `attendance.csv` | Institutional student attendance events, if available |
| `lms_activity.csv` | Learning-management activity events, if available |
| `academic_outcomes.csv` | Institutionally defined outcome labels |

**Important:** OULAD does not provide a conventional physical-attendance
dataset. Its `studentVle.csv` records student interactions with virtual
learning environment resources. Do not rename or interpret those
interactions as physical attendance.

## File conventions

- UTF-8 encoding, header row, comma delimiter.
- Dates: `YYYY-MM-DD`.
- Timestamps: ISO 8601 UTC, e.g. `2026-12-19T10:30:00Z`.
- Empty field means unknown or not recorded; it does not mean zero.
- `student_key` is a pseudonymous stable key, not a name or institutional ID.
- Do not place direct personal identifiers in analytical CSV files.
- Keep raw source files unchanged; write cleaned files to a separate
  location in HDFS or `data/processed/`.
- Record schema version, source, ingestion timestamp, row counts and
  validation result for every batch.

The institutional analytical schema is a proposed application-level
contract. Validate it against the actual institution's requirements before
using it for production data.

## Raw research dataset conventions

The initial OULAD source files are preserved without modification in:

- Extracted files: `data/raw/oulad/`
- Original archive: not currently present in the working tree.

Treat the extracted CSV files as immutable source inputs. Do not clean,
rename columns, overwrite values or save derived data into this directory.

Place cleaned and transformed outputs in `data/processed/` and separate
HDFS paths. Document each transformation, validation rule, output schema
and source-to-output mapping.

OULAD was obtained from the UCI Machine Learning Repository and is
distributed under CC BY 4.0. Preserve attribution and licence information
when redistributing the dataset or derived materials.

The initial extraction and structural checks have been completed.
The dataset audit and referential integrity checks have also been run.
The VLE repeated-record classification and aggregation jobs have completed
and their full outputs have been validated.

## OULAD-derived analytical features

The initial OULAD-based withdrawal prediction dataset is specified in
[`../../docs/WEEK4_WITHDRAWAL_FEATURE_SPEC.md`](../../docs/WEEK4_WITHDRAWAL_FEATURE_SPEC.md).

Its proposed prediction checkpoint is the end of presentation-relative
day 28.

The source CSV files remain immutable under `data/raw/oulad/`.
Generated feature datasets belong under `data/processed/` and in separate
HDFS paths.

Do not treat the proposed feature schema as validated until the relevant
processing jobs, cohort checks and leakage checks have passed.