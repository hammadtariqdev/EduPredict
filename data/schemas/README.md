# EduPredict — Dataset Schema Files

The authoritative first-pass column definitions are in [`../../docs/DATA_DICTIONARY.md`](../../docs/DATA_DICTIONARY.md).

## Initial analytical CSV files

| File | Purpose |
|---|---|
| `students.csv` | Pseudonymous student attributes |
| `courses.csv` | Course reference data |
| `terms.csv` | Academic-term reference data |
| `enrollments.csv` | Student-course-term enrolment history |
| `assessments.csv` | Assessment definitions and maximum marks |
| `assessment_results.csv` | Student assessment outcomes |
| `attendance.csv` | Student attendance events |
| `lms_activity.csv` | Learning-management activity events, if available |
| `academic_outcomes.csv` | Institutionally defined outcome labels |

## File conventions

- UTF-8 encoding, header row, comma delimiter.
- Dates: `YYYY-MM-DD`.
- Timestamps: ISO 8601 UTC, e.g. `2026-12-19T10:30:00Z`.
- Empty field means unknown/not recorded; it does not mean zero.
- `student_key` is a pseudonymous stable key, not a name or institutional ID.
- Do not place direct personal identifiers in analytical CSVs.
- Keep raw source files unchanged; write cleaned files to a separate HDFS path.
- Record schema version, source, ingestion timestamp, row counts, and validation result for every batch.

The column contracts are provisional until checked against the original institutional specification and actual dataset.

---

<!-- OULAD DATASET DOCUMENTATION UPDATE — 2026-12-19 -->
## Raw research dataset conventions

The initial OULAD source files are preserved without modification in:

- Archive: `data/raw/oulad_uci.zip`
- Extracted files: `data/raw/oulad/`

Treat these files as immutable source inputs. Do not clean, rename columns,
overwrite values, or save derived data into this directory.

Place cleaned and transformed outputs in `data/processed/`. Document each
transformation, validation rule, output schema, and source-to-output
mapping. Keep Hadoop infrastructure fixtures under `data/samples/`;
they are separate from the OULAD research dataset.

OULAD was downloaded from the UCI Machine Learning Repository and is
distributed under CC BY 4.0. Preserve attribution and licence information
when redistributing the dataset or derived materials.

The initial extraction has passed archive-integrity and seven-file
structural checks. Full data-quality and relationship validation is
still pending.
