# EduPredict — Architecture Decision Log

**Project:** EduPredict — Big Data Educational Analytics and Prediction System
**Academic deadline:** 6 January 2027
**Log started:** 19 December 2026
**Status:** Active

This file records why important technical and scope decisions were made. The project roadmap tracks milestones and completion; this log preserves the reasoning behind decisions. Do not silently rewrite an accepted decision. Add a superseding decision if circumstances change.

## Decision record format

For each decision, record:
- **Status:** Proposed, Accepted, Superseded, or Rejected
- **Context:** The problem or requirement
- **Decision:** What we will do
- **Reasoning:** Why this option was selected
- **Alternatives considered:** Other plausible choices
- **Consequences:** Trade-offs, constraints, and follow-up work
- **Verification:** Evidence required before marking implementation complete

---

## D-001 — Academic requirements take priority

- **Date:** 19 December 2026
- **Status:** Accepted
- **Context:** The academic submission deadline is 6 January 2027.
- **Decision:** Complete and verify the academic project before investing heavily in optional production features.
- **Reasoning:** A smaller working submission is more valuable than an ambitious but incomplete system.
- **Alternatives considered:** Build production-grade infrastructure before the academic workflow.
- **Consequences:** Prioritise required features, integration, documentation, and demonstration. Defer optional cloud, advanced streaming, and extensive hardening.
- **Verification:** All required project functions have a reproducible demonstration and documented test evidence.

## D-002 — Develop locally before adding deployment complexity

- **Date:** 19 December 2026
- **Status:** Accepted
- **Context:** The project must be portable, but container networking and multi-PC setup add risk.
- **Decision:** Keep a working single-PC baseline. Add container deployment and optional multi-PC Hadoop only after local workflows are verified.
- **Reasoning:** This protects the deadline and keeps a reliable presentation path.
- **Alternatives considered:** Start with a multi-PC cluster or containerise every component immediately.
- **Consequences:** Configuration must be externalised; the current local Hadoop installation must remain intact until alternatives are tested.
- **Verification:** The single-PC setup can be started and demonstrated from documented instructions.

## D-003 — Hybrid containerisation

- **Date:** 19 December 2026
- **Status:** Accepted
- **Context:** Infrastructure should be reproducible without slowing application development.
- **Decision:** Use Podman on Fedora and Compose-compatible definitions where practical. Develop FastAPI and analytics code as normal project components; containerise them when useful.
- **Reasoning:** This is a lower-risk progression than containerising everything at the outset.
- **Alternatives considered:** Install every dependency directly on every machine; containerise the entire stack immediately.
- **Consequences:** Pin versions, document service dependencies, externalise settings, and use persistent storage.
- **Verification:** Container services survive restart and pass the same functional checks as the local baseline.

## D-004 — Multi-PC Hadoop is optional before submission

- **Date:** 19 December 2026
- **Status:** Accepted
- **Context:** A second computer may be available, but networking and runtime compatibility are not yet verified.
- **Decision:** Single-PC Hadoop is the required baseline; a second-node cluster is an optional extension before the deadline.
- **Reasoning:** The project must remain demonstrable if the second PC is unavailable.
- **Alternatives considered:** Make a multi-PC cluster a prerequisite for completion.
- **Consequences:** Do not make application code depend on fixed hostnames or IP addresses.
- **Verification:** The single-PC demonstration works independently of the second computer.

## D-005 — Portability through configuration

- **Date:** 19 December 2026
- **Status:** Accepted
- **Context:** The project should be presentable on different computers.
- **Decision:** Avoid hardcoded personal home paths and machine IP addresses. Use environment variables, example configuration, setup scripts, sample data, and documented ports and versions.
- **Reasoning:** Configuration-based deployment is more reproducible and easier to transfer.
- **Alternatives considered:** Machine-specific paths and manual undocumented setup.
- **Consequences:** Provide `.env.example`, setup instructions, initialisation scripts, and a single-PC profile.
- **Verification:** A clean setup can be completed on a second machine using only documented steps.

## D-006 — Use real Hadoop HDFS and MapReduce

- **Date:** 19 December 2026
- **Status:** Accepted
- **Context:** The project requirements include distributed educational-data storage and processing using Hadoop.
- **Decision:** Use actual HDFS for the analytical datasets and actual Hadoop MapReduce for the required distributed-processing demonstration.
- **Reasoning:** A Pandas-only workflow or local simulation would not demonstrate the required Hadoop capabilities.
- **Alternatives considered:** Use local files or Pandas as a substitute for HDFS/MapReduce.
- **Consequences:** Ingestion must produce HDFS-compatible datasets and MapReduce jobs must read from and write to HDFS.
- **Verification:** A real job runs through Hadoop/YARN and its output is inspected in HDFS.

## D-007 — Python application and analytics stack

- **Date:** 19 December 2026
- **Status:** Accepted
- **Context:** The project needs an API, data preparation, and machine-learning workflow.
- **Decision:** Use FastAPI for the backend, Pandas for data preparation, Scikit-learn for machine learning, and Jupyter for exploration. PySpark may be evaluated as an addition, not a replacement for the required MapReduce demonstration.
- **Reasoning:** This stack supports a clear separation between API, preparation, and model development.
- **Alternatives considered:** Put all logic in notebooks or use one framework for every layer.
- **Consequences:** Keep reusable code outside notebooks and expose application functionality through API services.
- **Verification:** API endpoints, data-preparation scripts, and model training scripts can be run independently.

## D-008 — Preserve the verified Hadoop baseline

- **Date:** 19 December 2026
- **Status:** Accepted
- **Context:** The local Hadoop 3.5.0 setup has been verified.
- **Decision:** Do not remove or overwrite the working local Hadoop setup until a replacement deployment has passed equivalent checks.
- **Reasoning:** The verified setup is the safest academic demonstration fallback.
- **Alternatives considered:** Replace the local setup immediately with containers.
- **Consequences:** Container work must use separate configuration and persistent directories.
- **Verification:** HDFS and MapReduce continue to work after any deployment experiment.

## D-009 — Separate application accounts from educational analytics data

- **Date:** 19 December 2026
- **Status:** Accepted
- **Context:** The specification names HDFS for distributed educational-data storage and lists MongoDB Compass and Shell in the software requirements. It does not prescribe the exact MongoDB data model.
- **Decision:** Use MongoDB with FastAPI for application accounts and operational application records. Use HDFS for large educational and analytical datasets, with Hadoop MapReduce for distributed processing.
- **Reasoning:** Both named technologies have distinct, non-duplicative responsibilities. MongoDB is suitable for application records; HDFS is the analytical data lake for the Hadoop workflow.
- **Alternatives considered:** Store all records in MongoDB; store all application and analytics data in HDFS; duplicate all student and academic records in both.
- **Consequences:** Keep application identity and limited student master records in MongoDB. Keep attendance, enrolments, assessments, results, activity events, and analytical feature datasets in HDFS. Use a pseudonymous `student_key` in analytical files and protect the mapping to the real student record.
- **Security constraints:** Never store plaintext passwords. Store only strong password hashes. Apply role-based authorization in FastAPI. Restrict access to identity mapping data.
- **Verification:** MongoDB CRUD and authentication tests pass; HDFS ingestion and MapReduce tests pass; the data flow does not unnecessarily duplicate personally identifiable information.

## D-010 — Keep application users distinct from student records

- **Date:** 19 December 2026
- **Status:** Accepted
- **Context:** Not every student needs an application login, and not every application user is a student.
- **Decision:** Model `users` (login identities) separately from `students` (student master records). A student may optionally be linked to a user account; staff accounts need not be linked to a student.
- **Reasoning:** This avoids assuming that every student is a system user and supports staff/admin access.
- **Alternatives considered:** One collection for both login accounts and student profiles.
- **Consequences:** Use separate identifiers. Enforce unique email/username for users and unique institutional student ID / analytics key for student records.
- **Verification:** Test creation of a student without a login, a staff user without a student profile, and an optional linked student account.

## D-011 — Use a minimal initial role model

- **Date:** 19 December 2026
- **Status:** Proposed for implementation
- **Context:** The requirements call for authentication and role management but do not define exact role names or permissions.
- **Decision:** Start with three configurable roles: `admin`, `analyst`, and `viewer`. Keep role definitions and permission names in MongoDB rather than hardcoding role names throughout endpoint logic.
- **Reasoning:** This covers administration, analytical work, and read-only demonstration access without inventing a large institutional hierarchy.
- **Alternatives considered:** Add separate teacher, student, department-head, and registrar roles immediately.
- **Consequences:** Additional roles can be introduced when the original specification or actual workflows justify them. A role grants permissions; FastAPI checks permissions on protected endpoints.
- **Verification:** Test allowed and denied actions for each role. Confirm an unauthorised user cannot read or modify protected student data.

## D-012 — Use pseudonymous keys in HDFS datasets

- **Date:** 19 December 2026
- **Status:** Accepted
- **Context:** Educational datasets may contain personal information, but analytical workflows generally need stable joins rather than names or contact details.
- **Decision:** Use a stable, non-meaningful `student_key` in HDFS files. Keep any mapping between that key and a real student profile in the access-controlled application data layer.
- **Reasoning:** This reduces unnecessary exposure of direct identifiers while preserving joins across academic datasets.
- **Alternatives considered:** Put names, email addresses, phone numbers, and institutional IDs in every analytical CSV.
- **Consequences:** Ingestion must generate or assign stable keys and validate referential integrity. Sample data should be synthetic unless a permitted dataset is confirmed.
- **Verification:** Check that analytical exports contain no direct personal identifiers and that joins remain consistent across files.

## D-013 — Treat undefined academic labels and fields as explicit assumptions

- **Date:** 19 December 2026
- **Status:** Accepted
- **Context:** The roadmap does not define grade scales, dropout labels, attendance codes, or all source fields.
- **Decision:** Record provisional field definitions in the data dictionary and mark unknown institutional rules as assumptions requiring confirmation.
- **Reasoning:** Silent assumptions can produce misleading models and inaccurate academic claims.
- **Alternatives considered:** Guess institutional rules and treat them as official.
- **Consequences:** The first dataset version must document field meanings, allowed values, units, null handling, and limitations. Dropout labels must not be inferred from inactivity alone.
- **Verification:** Every field used in model training has a documented definition and source. Target labels are validated before model evaluation.

---

### D-014 — Use OULAD as the initial real-world learning analytics dataset

**Date:** 19 December 2026
**Status:** Selected; extraction and initial structural checks completed; semantic validation in progress

**Decision:** Use the Open University Learning Analytics Dataset (OULAD) as the initial real-world dataset for EduPredict's educational analytics and machine-learning work. Prefer the official Open University source or its official UCI repository mirror over third-party Kaggle copies.

**Reason:**
- OULAD provides real educational data covering student information, course presentations, registrations, assessments, assessment results, and virtual learning environment (VLE) interactions.
- Its student outcome labels support an initial investigation of academic performance and course-withdrawal risk.
- Using an established research dataset gives us a documented, reproducible starting point rather than relying entirely on invented records.

**Important limitations and assumptions:**
- A course withdrawal in OULAD must not automatically be described as permanent institutional dropout.
- VLE activity is not equivalent to physical class attendance; the dataset does not provide a conventional attendance table.
- OULAD is based on the Open University's context and must not be presented as representative of Pakistani institutions.
- Dataset fields and labels must be inspected before finalising our data dictionary, feature engineering, or prediction targets.
- The dataset is distributed under CC BY 4.0; attribution and licence requirements must be respected.

**Validation required before acceptance:**
1. Download the official archive successfully.
2. Verify archive integrity.
3. Confirm the expected seven CSV files are present.
4. Inspect headers, row counts, missing values, and relationships between files.
5. Document source, licence, field mappings, assumptions, and limitations.
6. Keep the small existing Hadoop test CSV files as infrastructure fixtures; do not replace them with OULAD.

**Implementation consequence:** Keep the original downloaded archive under `data/raw/` and place the extracted source files under `data/raw/oulad/`. Any cleaned or transformed versions must be stored separately under the project's processed-data structure. The dataset is not considered validated until the checks above pass.


## D-015 — Use day-28 course withdrawal risk as the first ML demonstration

- **Date:** 23 December 2026
- **Status:** Accepted as the initial modelling objective; implementation pending
- **Context:** EduPredict needs a concrete, reproducible prediction task using
  the selected OULAD research dataset.
- **Decision:** Use information available through presentation-relative day 28
  to predict the eventual `Withdrawn` course outcome for a student who is still
  enrolled at the checkpoint.
- **Prediction unit:** One student in one course presentation, identified by
  `(code_module, code_presentation, id_student)`.
- **Reasoning:** A fixed early checkpoint makes feature availability explicit
  and provides a measurable early-intervention use case.
- **Limitations:** This is course-withdrawal prediction in OULAD, not a claim
  to predict permanent institutional dropout. Cohort eligibility and
  withdrawal-date semantics must be validated. OULAD does not provide a
  score-publication timestamp, so assessment scores will not be assumed
  available at day 28 in the baseline model.
- **Data-quality consequence:** Repeated VLE composite keys must be classified
  before click aggregation. Original source files remain unchanged.
- **Verification:** Implement the day-28 cutoff consistently, validate the
  eligible cohort, document feature calculations, prevent target leakage and
  evaluate the model using held-out students.

## D-016 — Define a duplicate-resolution policy for VLE click aggregation

- **Date:** 24 December 2026
- **Status:** Proposed
- **Context:** The OULAD `studentVle.csv` dataset contains repeated records for the composite key `(code_module, code_presentation, id_student, id_site, date)`. Some repeated records have identical `sum_click` values, while others have conflicting values. These records must be handled consistently before VLE activity can be used for analytical features.
- **Decision:** Use the following provisional aggregation policy:
  1. Preserve the original `sum_click` value when a composite key occurs once.
  2. Collapse identical repeated records into one record.
  3. For conflicting repeated records, use the maximum `sum_click` value as the primary analytical value.
  4. Exclude invalid input records from the aggregated output and count them separately.
  5. Retain minimum, maximum, and sum scenarios as sensitivity-analysis alternatives.
- **Reasoning:** Collapsing identical repetitions prevents exact duplicate records from inflating activity totals. Selecting the maximum for conflicting repetitions avoids automatically adding potentially duplicated observations together. Retaining alternative scenarios makes the effect of this assumption measurable.
- **Important limitation:** OULAD does not prescribe a conflict-resolution rule for these records. The maximum is an analytical assumption, not verified source truth. If conflicting records represent additive partial observations, maximum-based aggregation may underestimate activity. The results must therefore be interpreted with this limitation in mind.
- **Alternatives considered:** Keep the minimum conflicting value; keep the maximum; sum conflicting values; or defer conflict resolution until further source investigation.
- **Consequences:** The current Hadoop aggregation job implements the maximum scenario as its primary output. Its policy must be documented consistently in the data dictionary and feature-generation workflow. Any later policy change must be recorded as a superseding decision, and affected analytical outputs must be regenerated.
- **Verification:** The Hadoop aggregation job completed successfully against the full HDFS input. It processed 10,655,280 valid rows and produced 8,459,320 composite-key records. The results were:
  - Unique keys: 6,844,815
  - Identical repeated keys: 435,431
  - Conflicting repeated keys: 1,179,074
  - Rows collapsed: 2,195,960
  - Minimum scenario total: 24,682,486
  - Maximum scenario total: 34,402,738
  - Sum scenario total: 39,605,099
  - Selected maximum scenario total: 34,402,738
  - Output validation errors: 0
- **Verification status:** Hadoop execution and output validation passed. The analytical assumption still requires explicit project approval and interpretation.


## Change history

| Date | Change |
|---|---|
| 19 Dec 2026 | Initial decision log created; D-001 through D-013 recorded. |
| 19 Dec 2026 | D-014 added after selecting OULAD as the initial research dataset. |
| 23 Dec 2026 | D-015 added; day-28 course withdrawal risk selected as the initial ML objective. |
| 24 Dec 2026 | D-016 proposed; VLE duplicate-resolution and click aggregation policy documented following full Hadoop execution and validation. |


*Update this file whenever a material architecture, security, scope, or deployment decision is made. Update the roadmap separately when milestone status changes.*

---

## D-017 — Day-28 Withdrawal Cohort Implementation

**Status:** Accepted
**Date:** 30 December 2026

### Context

The project requires a reproducible, day-28 dataset for predicting whether a student will subsequently withdraw from an individual OULAD course presentation.

### Decision

Implement the day-28 cohort as Job 4, a map-only Hadoop Streaming job consuming the Job 3 VLE engagement output and the relevant OULAD student, registration and course data.

Eligibility and target derivation follow these rules:

- Registration date must exist and be on or before day 28.
- A `Withdrawn` record is a positive target only when its unregistration date is after day 28.
- A supported non-withdrawn outcome is a negative target only when its unregistration date is missing.
- Records that do not satisfy these rules are excluded.
- Unregistration date is used for eligibility and target derivation only; it is not a model feature.

The output uses a stable HMAC-SHA256 pseudonym derived from the raw student identifier and a locally stored secret. Raw student identifiers are not emitted.

Assessment-derived features are excluded from the initial baseline because their availability at the day-28 prediction point cannot currently be established from the available publication-timing information.

### Validation evidence

The real Hadoop Streaming job completed successfully through YARN on 30 December 2026.

Output:

`/edupredict/output/withdrawal-cohort-day28-run-1`

The independent validator confirmed:

- 27,421 cohort records.
- 27,421 unique student-course-presentation keys.
- 5,012 positive withdrawal targets.
- 22,409 negative targets.
- Zero duplicate keys.
- Zero schema errors.
- Zero numeric validation errors.
- Zero feature consistency errors.

### Consequences

- The day-28 cohort-generation pipeline is implemented.
- Subsequent model evaluation must use student-level grouping to avoid leakage across presentations.
- The HMAC secret must remain outside version control.
- The baseline model and its evaluation remain outstanding.

---

### Implementation clarification — D-015 and D-016

D-015's day-28 withdrawal-risk objective has now been implemented as the Job 4 cohort-generation pipeline. This does not mean the predictive model itself has been trained or evaluated.

D-016's maximum-value VLE duplicate aggregation policy remains **Proposed**. Its implementation in the current pipeline does not constitute final approval of the policy. The minimum, maximum and sum sensitivity figures remain documented for later review.
