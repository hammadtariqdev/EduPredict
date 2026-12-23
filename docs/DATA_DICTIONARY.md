# EduPredict — Data Dictionary and Dataset Contract

**Version:** 0.2
**Date:** 24 December 2026
**Status:** Proposed institutional schema with an audited OULAD research-dataset profile. See the validation status in Section 9.

## 1. Purpose and boundaries

EduPredict separates operational application records from educational analytics data:

- **MongoDB:** login accounts, role/permission definitions, and limited student/course master records needed by the application.
- **HDFS:** educational event and history datasets used for batch processing, analytics, and machine learning.
- **FastAPI:** validates requests, enforces permissions, manages application records, and coordinates approved ingestion operations.
- **Hadoop MapReduce:** processes analytical files stored in HDFS.

A student does not automatically need a login account. An application user does not automatically represent a student.

## 2. Identifier strategy

| Identifier | Meaning | Where used |
|---|---|---|
| `user_id` | Application account identifier (MongoDB ObjectId) | MongoDB and API |
| `student_id` | Institutional student identifier | Restricted MongoDB student master record |
| `student_key` | Pseudonymous, stable analytics identifier | HDFS CSV files and model features |
| `course_id` | Stable course identifier | MongoDB reference data and HDFS |
| `term_id` | Stable academic-term identifier | MongoDB reference data and HDFS |
| `assessment_id` | Stable assessment identifier | HDFS dataset joins |

Do not place names, email addresses, phone numbers, or direct institutional identifiers in analytical CSV files unless the institution explicitly requires it and access controls are documented.

## 3. MongoDB collections

MongoDB collection names are lowercase plural nouns. Use MongoDB `_id` as the internal document identifier. Store timestamps in UTC.

### 3.1 `users` — application login identities

| Field | Type | Required | Notes |
|---|---|---:|---|
| `_id` | ObjectId | Yes | MongoDB document ID |
| `username` | string | Yes | Normalised; unique index |
| `email` | string | Yes | Normalised; unique index |
| `password_hash` | string | Yes | Argon2id hash; never plaintext |
| `role_ids` | array[ObjectId] | Yes | References `roles`; default least-privilege role |
| `status` | string | Yes | `active`, `disabled`, `pending` |
| `student_ref` | ObjectId or null | No | Optional reference to `students` |
| `created_at` | datetime | Yes | UTC |
| `updated_at` | datetime | Yes | UTC |
| `last_login_at` | datetime or null | No | UTC |

Rules:
- Never return `password_hash` from an API response.
- Enforce unique indexes on normalised `username` and `email`.
- Do not permit public self-registration as an administrator.
- Do not store access tokens or plaintext passwords in this collection.

### 3.2 `roles` — configurable roles and permissions

| Field | Type | Required | Notes |
|---|---|---:|---|
| `_id` | ObjectId | Yes | Document ID |
| `name` | string | Yes | Unique slug, e.g. `admin` |
| `description` | string | Yes | Human-readable purpose |
| `permissions` | array[string] | Yes | Explicit permission keys |
| `is_system` | boolean | Yes | Protect built-in roles from accidental deletion |
| `created_at` | datetime | Yes | UTC |
| `updated_at` | datetime | Yes | UTC |

Initial proposed roles (not prescribed role names from the academic specification):

| Role | Initial permission intent |
|---|---|
| `admin` | Manage accounts, roles, student master records, courses, and application settings |
| `analyst` | Read permitted educational data and run approved analytics / prediction workflows |
| `viewer` | Read permitted dashboards and reports only |

Permission keys should describe actions, for example:
`users:read`, `users:manage`, `roles:read`, `roles:manage`, `students:read`, `students:manage`, `courses:read`, `courses:manage`, `analytics:run`, `predictions:read`, `reports:read`.

Implement endpoint checks against permissions, not scattered checks against role-name strings.

### 3.3 `students` — restricted student master records

| Field | Type | Required | Notes |
|---|---|---:|---|
| `_id` | ObjectId | Yes | MongoDB document ID |
| `student_id` | string | Yes | Institutional ID; unique and access-controlled |
| `student_key` | string | Yes | Stable pseudonymous key; unique |
| `given_name` | string | Per institution | Direct identifier; restrict access |
| `family_name` | string | Per institution | Direct identifier; restrict access |
| `programme_code` | string | Yes | Programme reference/code |
| `department_code` | string | Yes | Department reference/code |
| `admission_date` | date | Yes | ISO date |
| `academic_status` | string | Yes | Provisional controlled vocabulary; confirm institution values |
| `user_ref` | ObjectId or null | No | Optional linked login account |
| `created_at` | datetime | Yes | UTC |
| `updated_at` | datetime | Yes | UTC |

Do not add sensitive demographic fields unless the source specification and lawful purpose require them. Restrict access to names and the `student_id` ↔ `student_key` mapping.

### 3.4 `courses` — application course catalogue

| Field | Type | Required | Notes |
|---|---|---:|---|
| `_id` | ObjectId | Yes | MongoDB document ID |
| `course_id` | string | Yes | Stable unique code |
| `course_name` | string | Yes | Display name |
| `department_code` | string | Yes | Owning department |
| `credit_hours` | number | If applicable | Confirm institutional convention |
| `status` | string | Yes | `active` or `inactive` |
| `created_at` | datetime | Yes | UTC |
| `updated_at` | datetime | Yes | UTC |

Course and term reference values may also appear in HDFS files to support independent batch processing. Keep the values consistent through validation.

## 4. HDFS analytical datasets

Recommended initial layout:

```text
/edupredict/
  raw/
    students/
    courses/
    terms/
    enrollments/
    assessments/
    assessment_results/
    attendance/
    lms_activity/
    academic_outcomes/
  processed/
    performance/
    dropout/
    course_demand/
    anomalies/
  curated/
    model_features/
    reporting/
  output/
    mapreduce/
```

Use versioned or date-partitioned ingestion folders when the pipeline is implemented, for example:
`/edupredict/raw/attendance/ingest_date=YYYY-MM-DD/`.

Do not overwrite raw source files during cleaning. Store cleaned outputs separately and record source file, ingestion timestamp, schema version, and transformation version in a manifest or ingestion log.

## 5. CSV schema contracts

The following are proposed column names and types. CSV itself does not enforce types; ingestion code must validate them. Dates use ISO 8601 (`YYYY-MM-DD`); timestamps use UTC ISO 8601 with `Z`. Use UTF-8 and a header row. Empty values represent missing data, not zero.

### 5.1 `students.csv` — pseudonymous analytical student attributes

| Column | Type | Required | Meaning |
|---|---|---:|---|
| `student_key` | string | Yes | Pseudonymous stable student key |
| `programme_code` | string | Yes | Programme code |
| `department_code` | string | Yes | Department code |
| `admission_date` | date | Yes | Admission date |
| `cohort_year` | integer | Yes | Admission cohort year |

No names, email addresses, phone numbers, or direct institutional student IDs.

### 5.2 `courses.csv`

| Column | Type | Required | Meaning |
|---|---|---:|---|
| `course_id` | string | Yes | Stable course code |
| `course_name` | string | Yes | Course title |
| `department_code` | string | Yes | Owning department |
| `credit_hours` | decimal | No | Credits/hours; confirm local definition |

### 5.3 `terms.csv`

| Column | Type | Required | Meaning |
|---|---|---:|---|
| `term_id` | string | Yes | Stable term identifier |
| `term_name` | string | Yes | Human-readable term |
| `start_date` | date | Yes | Term start |
| `end_date` | date | Yes | Term end |

### 5.4 `enrollments.csv`

| Column | Type | Required | Meaning |
|---|---|---:|---|
| `student_key` | string | Yes | Pseudonymous student key |
| `course_id` | string | Yes | Course |
| `term_id` | string | Yes | Academic term |
| `enrollment_status` | string | Yes | Provisional: `enrolled`, `withdrawn`, `completed`; confirm institution values |
| `enrollment_date` | date | Yes | Date enrolled |

### 5.5 `assessments.csv`

| Column | Type | Required | Meaning |
|---|---|---:|---|
| `assessment_id` | string | Yes | Stable assessment identifier |
| `course_id` | string | Yes | Course |
| `term_id` | string | Yes | Term |
| `assessment_type` | string | Yes | e.g. quiz, assignment, midterm, final; confirm vocabulary |
| `max_marks` | decimal | Yes | Maximum possible marks |
| `assessment_date` | date | Yes | Assessment date |

### 5.6 `assessment_results.csv`

| Column | Type | Required | Meaning |
|---|---|---:|---|
| `student_key` | string | Yes | Pseudonymous student key |
| `assessment_id` | string | Yes | Assessment |
| `obtained_marks` | decimal | No | Marks obtained; null if not assessed |
| `submission_status` | string | Yes | Provisional controlled vocabulary; define missing/late/not-submitted separately |
| `recorded_at` | timestamp | Yes | When the result was recorded |

Validation: `obtained_marks` must be between zero and the matching assessment's `max_marks`, unless the institutional source defines another rule. Do not silently convert missing marks to zero.

### 5.7 `attendance.csv`

| Column | Type | Required | Meaning |
|---|---|---:|---|
| `student_key` | string | Yes | Pseudonymous student key |
| `course_id` | string | Yes | Course |
| `term_id` | string | Yes | Term |
| `class_date` | date | Yes | Class date |
| `attendance_status` | string | Yes | Provisional: `present`, `absent`, `late`, `excused`; confirm institution values |

### 5.8 `lms_activity.csv`

| Column | Type | Required | Meaning |
|---|---|---:|---|
| `event_id` | string | Yes | Unique event identifier |
| `student_key` | string | Yes | Pseudonymous student key |
| `course_id` | string | Yes | Course |
| `event_type` | string | Yes | Activity category from source |
| `event_timestamp` | timestamp | Yes | UTC event time |
| `duration_seconds` | integer | No | Duration if reliably measured |

Avoid collecting unnecessary message content, IP addresses, or device identifiers for the academic prototype.

### 5.9 `academic_outcomes.csv` — validated target labels

| Column | Type | Required | Meaning |
|---|---|---:|---|
| `student_key` | string | Yes | Pseudonymous student key |
| `term_id` | string | Yes | Outcome term |
| `outcome_type` | string | Yes | Defined outcome, e.g. term completion |
| `outcome_value` | string | Yes | Institution-defined label/value |
| `outcome_recorded_date` | date | Yes | When the outcome became known |
| `label_definition_version` | string | Yes | Version of the approved label rule |

Do not label a student as a dropout solely because activity stopped. Dropout/withdrawal must use an institutionally defined outcome and an observation window.

## 6. Dataset validation rules

At ingestion, validate:
1. Required columns exist; unexpected columns are reported.
2. IDs are non-empty and unique where specified.
3. Foreign keys resolve (`student_key`, `course_id`, `term_id`, `assessment_id`).
4. Dates and timestamps parse correctly and follow the agreed format.
5. Numeric values are within valid ranges.
6. Enumerated values match the current data dictionary.
7. Missing values remain distinguishable from valid zero values.
8. Direct identifiers are absent from analytical exports.
9. Duplicate records are detected and reported, not silently discarded.
10. Each batch has a manifest with source, ingestion time, schema version, row counts, and validation outcome.

## 7. ML target and leakage rules

- **Academic performance:** define the target first (for example, final course marks or a grade category). Use only information available before the prediction cut-off.
- **Dropout risk:** use an institutionally approved dropout definition. Do not equate inactivity with dropout. Exclude post-outcome information from features.
- **Course demand:** aggregate historical enrolments by course and term; forecast a future term. Do not use future enrolment counts as predictors.
- **Anomaly detection:** define which observations are being checked and what constitutes an anomaly. Treat model flags as review indicators, not proof of misconduct.

## 8. Unresolved items requiring confirmation

1. Original Aptech specification's exact student fields and role names.
2. Institutional programme, department, course, and term codes.
3. Grade scale and pass/fail rules.
4. Attendance vocabulary and calculation rules.
5. Dropout/withdrawal definition and label observation window.
6. Whether LMS data is available and which event fields it contains.
7. Whether real-time processing means streaming events or simply timely/batch updates.
8. Whether sample data will be synthetic, public, or institution-provided with permission.

*This is a first schema contract, not a claim that these fields are mandated by the institution. Revise it when the original specification or actual source dataset is available.*

---
## 9. OULAD source dataset and validation profile

### 9.1 Dataset source and inventory

**Dataset:** Open University Learning Analytics Dataset (OULAD)
**Source:** UCI Machine Learning Repository
**Licence:** CC BY 4.0
**Extracted source directory:** `data/raw/oulad/`
**Original ZIP archive:** Not currently present in the working tree.

The extracted dataset contains seven CSV files:

| File | Data rows | Main contents |
|---|---:|---|
| `assessments.csv` | 206 | Assessment definitions, types, dates and weights |
| `courses.csv` | 22 | Course module presentations and duration |
| `studentAssessment.csv` | 173,912 | Student assessment submissions and scores |
| `studentInfo.csv` | 32,593 | Student attributes and final results |
| `studentRegistration.csv` | 32,593 | Registration and unregistration dates |
| `studentVle.csv` | 10,655,280 | Student VLE interactions and click counts |
| `vle.csv` | 6,364 | VLE activity-site metadata |

The row counts above refer to data rows, excluding CSV headers.

The extracted source files are preserved as immutable inputs. Do not
overwrite, rename, or directly clean these files. Store transformed data
separately under `data/processed/` and in separate HDFS paths.

### 9.2 Source-to-project mapping cautions

- OULAD's `id_student` is a source dataset identifier. Analytical outputs
  should use a pseudonymous `student_key` rather than expose source
  identifiers unnecessarily.
- `final_result` contains OULAD course-presentation outcome categories.
  Define the prediction target and observation window before model training.
- A `Withdrawn` outcome represents withdrawal from the relevant course
  presentation. It does not establish permanent institutional dropout.
- `studentVle.sum_click` represents recorded VLE interaction counts.
  It is not a measure of physical class attendance.
- OULAD does not provide a conventional physical-attendance table.
- OULAD source fields do not necessarily map one-to-one to the proposed
  institutional CSV contracts in Sections 3–5.
- Treat `?` as a missing-value marker where it occurs. Do not convert it
  automatically to zero.
- Negative presentation-relative dates are valid source values and must
  not automatically be discarded.

### 9.3 Important source relationships and identifiers

Use the following source relationships when validating OULAD records:

| Purpose | Source fields |
|---|---|
| Course presentation identity | `code_module`, `code_presentation` |
| Student-course presentation identity | `code_module`, `code_presentation`, `id_student` |
| VLE activity-site reference | `id_site` |
| VLE interaction date | `date` |
| VLE interaction count | `sum_click` |

The composite key examined for repeated VLE records is:

`(code_module, code_presentation, id_student, id_site, date)`

The source's `studentVle.csv` file contains 10,655,280 data rows and
has a recorded size of 453,836,331 bytes.

### 9.4 Initial data-quality audit findings

The initial audit identified the following missing-value counts:

| File / field | Missing-value count |
|---|---:|
| `studentInfo.csv` — `imd_band` | 1,111 |
| `studentRegistration.csv` — `date_unregistration` | 22,521 |
| `studentRegistration.csv` — `date_registration` | 45 |
| `assessments.csv` — `date` | 11 |
| `studentAssessment.csv` — `score` | 173 |
| `vle.csv` — `week_from` | 5,243 |
| `vle.csv` — `week_to` | 5,243 |

Additional findings:

- Referential integrity checks across the audited source relationships
  passed.
- `studentVle.sum_click` has a minimum observed value of 1 and a maximum
  observed value of 6,977.
- The repeated-record investigation found that the VLE source contains
  repeated composite keys, including groups with differing click values.
- Repeated records must be detected and classified before downstream
  aggregation. They must not be silently discarded or assumed to be
  additive.

These findings describe the audited dataset. They do not establish that
every source value is error-free or that every missing value should be
imputed.

### 9.5 VLE repeated-record classification — Hadoop Job 1

The first Hadoop Streaming job classified records sharing the VLE
composite key.

**HDFS input:**

`/edupredict/input/oulad/studentVle.csv`

**HDFS output:**

`/edupredict/output/vle-quality-run-1`

Verified results:

| Metric | Result |
|---|---:|
| Input data rows | 10,655,280 |
| Unique composite keys | 6,844,815 |
| Identical repeated groups | 435,431 |
| Conflicting repeated groups | 1,179,074 |
| Total repeated groups | 1,614,505 |
| Rows beyond the first occurrence | 2,195,960 |

The inspection program verified that the output contained no invalid
classification rows. Conflicting examples were also checked against the
original source CSV.

This job establishes that repeated records are present in the source
dataset and distinguishes identical repeats from conflicting repeats.

### 9.6 VLE aggregation — Hadoop Job 2

The second Hadoop Streaming job processed the VLE source using the
aggregation pipeline.

**HDFS input:**

`/edupredict/input/oulad/studentVle.csv`

**HDFS output:**

`/edupredict/output/vle-aggregation-max-run-1`

The completed job produced two reducer part files and an HDFS `_SUCCESS`
marker.

Verified counters:

| Metric | Result |
|---|---:|
| Valid input rows | 10,655,280 |
| Unique keys | 6,844,815 |
| Identical repeated keys | 435,431 |
| Conflicting repeated keys | 1,179,074 |
| Output composite-key records | 8,459,320 |
| Rows collapsed | 2,195,960 |
| Minimum scenario total | 24,682,486 |
| Maximum scenario total | 34,402,738 |
| Sum scenario total | 39,605,099 |
| Selected click total | 34,402,738 |

The complete HDFS output was independently inspected using the
aggregation inspection program.

**Validation result:** zero validation errors. The output key counts,
input counts, repeated-record classifications and aggregate totals
matched the expected validation results.

The aggregation policy and the rationale for selecting the primary
analytical scenario are documented separately in the project decision
log. The alternative totals are retained for analytical comparison.

### 9.7 Week-four withdrawal prediction contract

The initial OULAD-based withdrawal prediction feature specification is
maintained separately in:

[`WEEK4_WITHDRAWAL_FEATURE_SPEC.md`](WEEK4_WITHDRAWAL_FEATURE_SPEC.md)

It defines a proposed prediction checkpoint at the end of
presentation-relative day 28.

The feature specification must be validated against the actual source
fields, cohort rules, processing outputs and leakage checks before its
features are treated as production-ready.

Do not use information recorded after the prediction checkpoint to
predict an outcome at that checkpoint.

### 9.8 Current validation status

| Area | Status |
|---|---|
| Seven source CSV files extracted | Completed |
| Initial file structure and row-count checks | Completed |
| Missing-value profiling | Completed |
| Audited referential integrity checks | Passed |
| VLE repeated-record classification | Completed and inspected |
| VLE aggregation Hadoop job | Completed |
| Full aggregation output validation | Passed |
| Withdrawal feature engineering | Requires implementation and validation |
| Prediction model training and evaluation | Pending |
| Production ingestion and application integration | Pending |

The OULAD audit and Hadoop processing results provide a verified
foundation for subsequent feature engineering. They do not mean that
the full EduPredict application or prediction system is complete.



<!-- OULAD DATASET DOCUMENTATION UPDATE — 2026-12-19 -->
## OULAD source dataset inventory

**Source:** Open University Learning Analytics Dataset (OULAD), obtained
from the UCI Machine Learning Repository.

**Local archive:** `data/raw/oulad_uci.zip`
**Extracted source directory:** `data/raw/oulad/`
**Licence:** CC BY 4.0.

The initial extraction contains these source files:

| File | Rows | Main contents |
|---|---:|---|
| `assessments.csv` | 206 | Assessment definitions, types, dates and weights |
| `courses.csv` | 22 | Course module presentations and duration |
| `studentAssessment.csv` | 173,912 | Assessment submissions and scores |
| `studentInfo.csv` | 32,593 | Student demographic attributes and final result |
| `studentRegistration.csv` | 32,593 | Registration and unregistration dates |
| `studentVle.csv` | 10,655,280 | Student VLE interactions and click counts |
| `vle.csv` | 6,364 | VLE activity-site metadata |

These counts and headers were observed during extraction on 19 December 2026.
They are an initial inventory, not a complete data-quality report.

### Source-to-project mapping cautions

- OULAD's `id_student` is a source dataset identifier. Do not expose it as a
  direct identity in analytical outputs; define a pseudonymous `student_key`.
- `final_result` contains OULAD course outcome categories. Document the
  precise target definition before using it for prediction.
- A `Withdrawn` outcome represents withdrawal in the relevant course
  presentation; it does not establish permanent institutional dropout.
- `studentVle.sum_click` represents recorded VLE interaction counts, not
  physical class attendance.
- OULAD does not provide a conventional physical attendance table.
- Do not assume that OULAD's source fields map one-to-one to the proposed
  institutional data contracts elsewhere in this document.

### Validation status

Archive integrity, expected file presence, initial row counts, and headers
have been checked. Missing-value profiling, duplicate checks, referential
integrity, field semantics, and final mappings remain pending.


---

## OULAD audit status and week-four prediction contract

The seven extracted OULAD CSV files are present under `data/raw/oulad/`.
Initial row counts, headers, missing-value markers and selected relationships
have been inspected. The detailed audit reports are retained in `reports/`.

Important findings and handling rules:

- Use `(code_module, code_presentation)` when validating course/presentation
  references.
- Use `(code_module, code_presentation, id_student)` as the student-course
  presentation identity.
- Treat `?` as missing where it occurs; do not convert it to zero.
- Negative presentation-relative dates are not automatically invalid.
- Repeated `studentVle.csv` keys require classification before aggregation.
  The composite key under investigation is
  `(code_module, code_presentation, id_student, id_site, date)`.
- Do not silently remove repeated VLE records or assume conflicting
  `sum_click` values should be summed.

The week-four withdrawal prediction specification is maintained separately in
[`WEEK4_WITHDRAWAL_FEATURE_SPEC.md`](WEEK4_WITHDRAWAL_FEATURE_SPEC.md).
It defines a day-28 prediction checkpoint. Its feature calculations and
cohort rules remain subject to implementation validation.
