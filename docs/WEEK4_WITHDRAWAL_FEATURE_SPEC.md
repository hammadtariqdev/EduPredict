# EduPredict — Week-Four Withdrawal Prediction
## Analytical Data Dictionary and Feature Specification

**Status:** Initial specification — pending implementation validation  
**Dataset:** Open University Learning Analytics Dataset (OULAD)  
**Prediction checkpoint:** End of day 28  
**Primary target:** Course withdrawal  
**Prediction unit:** One student in one course presentation

---

## 1. Objective

Predict whether a student will eventually withdraw from a course using information available by the end of the fourth week.

The model is intended to support early identification of students who may need academic assistance.

This predicts withdrawal from an individual course presentation, not permanent withdrawal from an institution.

## 2. Prediction definition

**Prediction question:**

Given a student's engagement, academic activity and available registration information through day 28, will their eventual course outcome be `Withdrawn`?

### Target variable

| Field | Definition |
|---|---|
| `withdrawal_risk` | Binary prediction target |
| `1` | Historical `final_result` is `Withdrawn` |
| `0` | Historical `final_result` is `Pass`, `Fail` or `Distinction` |

The target is derived from `studentInfo.csv`.

It must never be included as a model input.

### Prediction checkpoint

Use OULAD's presentation-relative day values.

- Include activity dated on or before day 28.
- Exclude activity after day 28.
- Use only assessment information available by the checkpoint.
- Exclude students who had already withdrawn by the checkpoint.
- Exclude cases where checkpoint enrolment status cannot be established reliably.

The exact day-28 boundary will remain fixed across preprocessing, training, evaluation and prediction.

## 3. Analytical record identity

Each analytical row represents one student in one course presentation.

**Composite identity:**

`code_module + code_presentation + id_student`

A student can participate in multiple modules and presentations. Therefore, `id_student` alone is not a unique analytical key.

For Hadoop processing, retain the composite identity throughout the pipeline.

For model training, use a pseudonymous `student_key` instead of exposing direct student identifiers in analytical outputs.

## 4. Source dataset mapping

| Source file | Purpose |
|---|---|
| `studentInfo.csv` | Student background and final outcome |
| `studentRegistration.csv` | Registration and withdrawal dates |
| `courses.csv` | Course presentation duration |
| `studentVle.csv` | Student learning-platform activity |
| `vle.csv` | Learning resource and activity categories |
| `assessments.csv` | Assessment dates and weights |
| `studentAssessment.csv` | Submission records and scores |

Original source files must remain unchanged in `data/raw/`.

Prepared datasets belong in `data/processed/`.

## 5. Feature definitions

### 5.1 Engagement features

Sources: `studentVle.csv`, `vle.csv`

| Feature | Definition |
|---|---|
| `total_clicks` | Sum of valid `sum_click` values through day 28 |
| `active_days` | Number of distinct days on which the student recorded activity |
| `unique_resources` | Number of distinct `id_site` resources accessed |
| `activity_type_diversity` | Number of distinct VLE `activity_type` categories accessed |
| `average_daily_clicks` | Total clicks divided by active days; zero if no active days |
| `weekly_clicks` | Click totals grouped into the explicitly defined day ranges below |

Weekly clicks should initially be represented as separate fields:

- `week_1_clicks`
- `week_2_clicks`
- `week_3_clicks`
- `week_4_clicks`

Use these fixed, inclusive presentation-relative day ranges:
- Week 1: days 0–6
- Week 2: days 7–13
- Week 3: days 14–20
- Week 4: days 21–28

For these four-week features, exclude activity before day 0 and after day 28.
**Data-quality and aggregation policy:**

OULAD's `studentVle.csv` contains repeated composite keys, including records with conflicting `sum_click` values. The Hadoop processing workflow classifies these records before aggregation.

The provisional primary policy is:
- Preserve single-occurrence values.
- Collapse identical repeated records.
- Use the maximum `sum_click` value for conflicting repeated records.
- Retain minimum, maximum and sum scenarios for sensitivity analysis.

This is a project-level analytical assumption, not an aggregation rule prescribed by OULAD. Maximum-based aggregation may underestimate activity if conflicting observations represent additive partial records. See D-016 in the Architecture Decision Log.

The feature pipeline must consume the validated aggregated output rather than independently deduplicating the original CSV.

### 5.2 Academic features

Sources: `studentAssessment.csv`, `assessments.csv`

| Feature | Definition |
|---|---|
| `mean_assessment_score` | Mean of valid numeric scores available by the checkpoint |
| `submitted_assessment_count` | Number of qualifying assessment submissions by day 28 |
| `scored_assessment_count` | Number of qualifying submissions with valid numeric scores |
| `missing_score_count` | Number of qualifying submissions without an available numeric score |
| `late_submission_count` | Number of qualifying submissions made after the assessment due date |

Rules:

- Join assessment records using `id_assessment`.
- Use the assessment due date from `assessments.csv`.
- Use `date_submitted` to establish submission timing.
- Exclude submissions made after day 28.
- Exclude `?` score values from numeric averages.
- Accept valid numeric scores from 0 to 100.
- Do not silently convert missing scores into zero.
- Treat banked assessments carefully and document their inclusion policy.

**Availability limitation:** OULAD does not provide an explicit score-publication timestamp. Therefore, the baseline model must not depend on assessment scores being available at day 28. Score-derived features may be tested separately as an experimental sensitivity model, with the availability assumption clearly disclosed. Submission counts and timing features also require the submission to have occurred by day 28.

### 5.3 Registration and background features

Sources: `studentRegistration.csv`, `studentInfo.csv`

| Feature | Definition |
|---|---|
| `registration_day` | Presentation-relative registration date |
| `previous_attempts` | Number of previous attempts |
| `studied_credits` | Student's recorded studied credits |
| `age_band` | Recorded age category |
| `highest_education` | Recorded education category |

Background fields such as gender, disability, region and deprivation band will be retained in the source data dictionary but will not automatically enter the first model.

Their use requires separate fairness, privacy and predictive-value consideration.

### 5.4 Course features

Source: `courses.csv`

| Feature | Definition |
|---|---|
| `module_duration` | Length of the course presentation in days |
| `code_module` | Course/module identifier |
| `code_presentation` | Course presentation identifier |

The categorical course identifiers may be encoded during model preparation.

## 6. Target and cohort eligibility

A student should be included only if they were still enrolled at the end of day 28.

Initial cohort rules:

1. The student must have a valid student-course presentation record.
2. The historical final outcome must be known.
3. A student with a valid withdrawal date on or before day 28 must be excluded.
4. A student with a withdrawal date after day 28 and final outcome `Withdrawn` receives target 1.
5. A student with a non-withdrawal final outcome receives target 0, provided checkpoint eligibility is established.
6. A withdrawn student with an unavailable withdrawal date must be excluded from the initial cohort until eligibility can be established.

These rules must be implemented and verified before model training.

## 7. Missing values and data-quality rules

OULAD uses `?` to represent missing values in certain columns.

Initial treatment:

- Convert `?` to missing/null during preparation.
- Do not treat missing numeric values as zero.
- Preserve source data unchanged.
- Record missing-value counts in the cleaning report.
- Validate numeric ranges before feature generation.
- Record rejected or unresolved records rather than silently discarding them.

Known data-quality considerations:

- Repeated records exist in `studentVle.csv`.
- Some assessment scores are unavailable.
- Some registration and assessment dates are unavailable.
- Negative presentation-relative dates exist and are not automatically invalid.
- Referential integrity must be checked using both `code_module` and `code_presentation` where applicable.

## 8. Leakage prevention

The model must not receive information that reveals the future outcome.

Prohibited input fields include:

- `final_result`
- `withdrawal_risk`
- `date_unregistration`
- Any activity after day 28
- Any assessment submission after day 28
- Any derived statistic calculated using the entire course duration

`date_unregistration` is permitted only for cohort eligibility and historical target derivation, never as a predictive feature.

## 9. Initial ML dataset schema

The first prepared analytical dataset should contain:

| Field | Type | Role |
|---|---|---|
| `student_key` | String | Analytical identity |
| `code_module` | String | Course identifier |
| `code_presentation` | String | Presentation identifier |
| `total_clicks` | Integer | Feature |
| `active_days` | Integer | Feature |
| `unique_resources` | Integer | Feature |
| `average_daily_clicks` | Float | Feature |
| `activity_type_diversity` | Integer | Feature |
| `week_1_clicks` | Integer | Feature |
| `week_2_clicks` | Integer | Feature |
| `week_3_clicks` | Integer | Feature |
| `week_4_clicks` | Integer | Feature |
| `mean_assessment_score` | Float/null | Conditional feature |
| `submitted_assessment_count` | Integer | Feature |
| `scored_assessment_count` | Integer | Feature |
| `missing_score_count` | Integer | Feature |
| `late_submission_count` | Integer | Feature |
| `registration_day` | Integer | Feature |
| `previous_attempts` | Integer | Feature |
| `studied_credits` | Integer | Feature |
| `module_duration` | Integer | Feature |
| `withdrawal_risk` | Integer | Target |

The final schema may change after validation of the source data and the assessment-availability assumption.

## 10. Planned Hadoop processing jobs

The processing workflow separates source-data quality, aggregation, prediction-window feature generation, and final dataset integration.

| Job | Responsibility | Output |
|---|---|---|
| Job 1 — VLE quality | Classify repeated VLE composite keys and investigate conflicting values | VLE data-quality report |
| Job 2 — VLE aggregation | Apply the documented duplicate-resolution policy across the source VLE records | Validated aggregated VLE records |
| Job 3 — Day-28 engagement | Filter aggregated VLE records to days 0–28 and calculate student-level engagement features | Day-28 engagement features |
| Job 4 — Academic features | Calculate eligible assessment submission and timing features using the day-28 cutoff | Day-28 academic features |
| Job 5 — Dataset integration | Integrate eligible student-course records, features, and historical outcomes | ML-ready dataset |

**Implementation status:**
- Job 1: Implemented and validated.
- Job 2: Implemented and validated using the provisional maximum-based policy.
- Jobs 3–5: Pending implementation.

Each job must read its inputs from HDFS and write to a separate output directory. Existing source datasets and validated outputs must not be overwritten.

The day-28 cutoff must be enforced during feature generation, not assumed merely because an upstream aggregation job has completed.

## 11. Model development and evaluation

The initial model will be a binary classification model.

Proposed first candidates:

- Logistic Regression
- Random Forest Classifier

Evaluation should include:

- Precision
- Recall
- F1-score
- Confusion matrix
- ROC-AUC where appropriate
- Class distribution

Because missing a student who needs assistance is important, withdrawal-class recall will receive particular attention.

Training and test data must be separated by student where possible, preventing records for the same student from leaking across splits.

Any preprocessing, encoding and imputation must be fitted on training data only.

## 12. Implementation acceptance criteria

This specification is ready for implementation when:

- The prediction checkpoint is consistently enforced.
- The cohort eligibility rules are implemented.
- VLE duplicate handling is documented and verified.
- Missing values are handled explicitly.
- Every feature has a reproducible definition.
- No future information enters model inputs.
- Every analytical row has a valid student-course presentation identity.
- The target is separated from the features.
- The resulting dataset can be reproduced from the original OULAD files.

---
**Original specification status at drafting:** Source dataset audit and VLE quality/aggregation jobs were completed. The maximum-based aggregation policy remains provisional under D-016. Day-28 feature calculations, cohort eligibility, assessment-feature availability and final dataset integration were pending at that stage. See the implementation update below for the current status.

---

<!-- JOB4-IMPLEMENTATION-UPDATE -->

## Implementation Update — 30 December 2026

**Status:** Day-28 withdrawal cohort generation is implemented and validated through Hadoop Streaming on YARN. Baseline model development remains pending.

### Implemented Hadoop pipeline

The current analytical pipeline consists of four Hadoop jobs:

| Job | Purpose | Status |
|---|---|---|
| Job 1 | VLE duplicate classification | Completed |
| Job 2 | VLE duplicate aggregation | Completed |
| Job 3 | Day-28 VLE engagement aggregation | Completed |
| Job 4 | Day-28 withdrawal cohort integration | Completed |

Job 4 is a map-only Hadoop Streaming job. It integrates student, registration, course and Job 3 engagement information into a pseudonymised cohort.

### Day-28 eligibility rules implemented

A student-course-presentation record is eligible when:

- A registration date exists and is on or before day 28.
- A withdrawn record has an unregistration date strictly after day 28.
- A non-withdrawn record has no recorded unregistration date and has a supported final outcome.

The following records are excluded:

- Missing registration date.
- Registration after day 28.
- Withdrawal on or before day 28.
- Withdrawn outcome with missing unregistration date.
- Non-withdrawn outcome with a recorded unregistration date.
- Unsupported outcomes.

`date_unregistration` is used only for eligibility and target derivation. It is not emitted as a model feature.

### Job 3 feature semantics

- Interactions after day 28 are excluded.
- Negative-day interactions contribute to total clicks, active days, unique resources and activity-type diversity.
- Negative-day interactions are excluded from weekly click features.
- Zero-click interactions still contribute to active days and unique resources.
- Unknown activity types are excluded from activity-type diversity, while their interactions remain available to other metrics.
- Students without qualifying VLE activity are retained by Job 4 with zero-filled engagement features.

Weekly click windows are days 0–6, 7–13, 14–20 and 21–28.

### Assessment feature decision

Assessment-derived features are excluded from the initial baseline. The available assessment data does not provide a suitable publication timestamp to establish whether each assessment result would have been available at the day-28 prediction point. Including these features without resolving that timing could introduce temporal leakage.

### Output schema

Job 4 emits 19 headerless TSV fields:

1. `student_key`
2. `code_module`
3. `code_presentation`
4. `total_clicks`
5. `active_days`
6. `unique_resources`
7. `activity_type_diversity`
8. `average_daily_clicks`
9. `week_1_clicks`
10. `week_2_clicks`
11. `week_3_clicks`
12. `week_4_clicks`
13. `registration_day`
14. `previous_attempts`
15. `studied_credits`
16. `age_band`
17. `highest_education`
18. `module_duration`
19. `withdrawal_risk`

Missing `age_band` and `highest_education` values are normalised to `Unknown`.

### Student identity protection

The raw OULAD `id_student` is not emitted. Job 4 generates a stable student-level pseudonym using HMAC-SHA256 and a locally stored secret. The same student receives the same pseudonym across course presentations, supporting student-level grouping during later model evaluation.

The secret is stored outside the repository and is not hardcoded into the mapper or committed to Git.

### Job 4 execution and validation results

HDFS output:

`/edupredict/output/withdrawal-cohort-day28-run-1`

The actual Hadoop Streaming job completed successfully through YARN.

| Metric | Validated result |
|---|---:|
| Input student records | 32,593 |
| Eligible cohort records | 27,421 |
| Eligible records with VLE activity | 26,544 |
| Eligible records without VLE activity | 877 |
| Excluded records | 5,172 |
| Withdrawn target (`1`) | 5,012 |
| Non-withdrawn target (`0`) | 22,409 |
| Duplicate cohort keys | 0 |
| Schema errors | 0 |
| Numeric validation errors | 0 |
| Feature consistency errors | 0 |

The independent HDFS output validator passed with 27,421 records and 27,421 unique student-course-presentation keys.

The validator checks output structure, pseudonym format, numeric constraints, duplicate keys and selected feature consistency. It does not independently prove every semantic property of the source data or verify pseudonyms against the original student identifiers.

### Remaining work

- Develop and evaluate the initial day-28 withdrawal-risk model.
- Use student-level grouping when splitting data to prevent the same pseudonym appearing across training and test sets.
- Evaluate class imbalance and suitable metrics.
- Document model limitations and prediction interpretation.
- Connect the validated cohort to the remaining application and dashboard workflow.

No additional Hadoop job beyond Job 4 is part of the current baseline pipeline.
