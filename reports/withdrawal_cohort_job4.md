# EduPredict — Day-28 Withdrawal Cohort (MapReduce Job 4)

## Execution
- Execution environment: Local Hadoop 3.5.0 cluster using YARN.
- Inputs:
  - OULAD `studentInfo.csv`
  - OULAD `studentRegistration.csv`
  - OULAD `courses.csv`
  - Job 3 day-28 engagement output
- Output: `/edupredict/output/withdrawal-cohort-day28-run-1`
- Processing: Hadoop Streaming MapReduce.

## Verified results

| Metric | Result |
|---|---:|
| Map input records | 32,594 |
| Eligible output records | 27,421 |
| Excluded records | 5,172 |
| Eligible records with VLE activity | 26,544 |
| Eligible records without VLE activity | 877 |
| Non-withdrawn target (0) | 22,409 |
| Withdrawn target (1) | 5,012 |
| Failed shuffles | 0 |

## Eligibility and target definition
- Registration date must exist and be on or before day 28.
- A `Withdrawn` record is included with target 1 only when its
  unregistration date is after day 28.
- `Pass`, `Fail` and `Distinction` records are included with target 0
  only when their unregistration date is missing.
- Records that do not satisfy these rules are excluded.

## Exclusion counts

| Reason | Records |
|---|---:|
| Missing registration date | 45 |
| Non-withdrawn with unregistration date | 9 |
| Registered after day 28 | 16 |
| Withdrawn by day 28 | 5,009 |
| Withdrawn with missing unregistration date | 93 |
| **Total excluded** | **5,172** |

## Output and privacy
The output contains 19 headerless TSV fields, including a pseudonymous
student key, course identifiers, day-28 engagement features, registration
and demographic-band fields, course duration, and the withdrawal target.

The student key is derived using HMAC-SHA256 from the source student
identifier and a separately managed secret. The secret is not stored in
the repository or included in this report.

Gender, disability, region and IMD band are excluded from the baseline
feature set. Assessment scores are also excluded because their
publication-time availability was not established.

The withdrawal target is not a model input. Unregistration date is used
for eligibility and target derivation only. Post-day-28 activity and
full-course statistics are prohibited from the baseline feature set.

## Validation
The independent validator passed:
- 27,421 records.
- 27,421 unique keys.
- Target 0: 22,409.
- Target 1: 5,012.
- Zero duplicate keys.
- Zero schema, numeric or feature-consistency errors.

## Evidence and limitations
The original local Hadoop execution log is retained outside Git.
The validator checks output structure and consistency; it does not
independently prove that each pseudonymous key matches the original
source identifier and secret.
