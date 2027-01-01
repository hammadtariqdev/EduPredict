# EduPredict — Initial ML Baseline Evaluation

**Evaluation date:** 31 December 2026
**Status:** Initial baseline evaluated
**Prediction task:** Day-28 course-presentation withdrawal risk
**Dataset:** `data/processed/withdrawal_cohort_day28.csv`

## 1. Dataset and split

The validated day-28 cohort contains 27,421 records:

- Negative target: 22,409
- Positive withdrawal target: 5,012
- Overall withdrawal rate: approximately 18.28%

A grouped holdout split was created using pseudonymised student identity.

| Partition | Records |
|---|---:|
| Development | 21,937 |
| Held-out test | 5,484 |
| Student overlap | 0 |

The held-out test partition was not used for model training or threshold selection.

## 2. Candidate comparison

Three candidates were evaluated using five-fold student-grouped cross-validation on the development partition:

| Model | ROC-AUC | Average precision | Precision | Recall | F1 | Balanced accuracy |
|---|---:|---:|---:|---:|---:|---:|
| Dummy prior | 0.5000 | 0.1828 | 0.0000 | 0.0000 | 0.0000 | 0.5000 |
| Logistic Regression | 0.6757 | 0.3172 | 0.2754 | 0.6237 | 0.3821 | 0.6284 |
| Random Forest | 0.6562 | 0.2960 | 0.3709 | 0.1933 | 0.2540 | 0.5599 |

Logistic Regression led in ROC-AUC, average precision, recall, F1 and balanced accuracy. Random Forest had higher precision but substantially lower recall.

**Selection:** Logistic Regression is the provisional leading baseline based on the overall cross-validation results. This is not a claim that it is universally superior.

## 3. Threshold assessment

Out-of-fold development predictions were used to examine thresholds. Among the tested thresholds (0.20 to 0.70), 0.50 produced the highest F1 and balanced accuracy:

- Precision: 0.2754
- Recall: 0.6237
- F1: 0.3821
- Balanced accuracy: 0.6284
- Records flagged: 41.39%

The threshold comparison is exploratory: the same out-of-fold predictions were used to compare these thresholds. The final test evaluation therefore uses the fixed 0.50 threshold and does not tune it against test results.

## 4. Final held-out test results

The Logistic Regression pipeline was fitted on the development partition and evaluated once at threshold 0.50.

| Metric | Held-out test |
|---|---:|
| ROC-AUC | 0.6593 |
| Average precision | 0.2934 |
| Precision | 0.2694 |
| Recall | 0.5988 |
| F1 | 0.3716 |
| Balanced accuracy | 0.6179 |

### Confusion matrix

| | Predicted non-withdrawal | Predicted withdrawal |
|---|---:|---:|
| Actual non-withdrawal | 2,855 | 1,627 |
| Actual withdrawal | 402 | 600 |

At this threshold, 2,227 of 5,484 records (40.61%) are flagged.

The model identifies 600 of the 1,002 actual withdrawals in the test partition, while missing 402. Of the 2,227 flagged records, 1,627 are false positives.

## 5. Interpretation and limitations

The held-out metrics are somewhat lower than the cross-validation means, but the difference is not a dramatic performance collapse.

The baseline has moderate ranking and recall performance, but low precision. A substantial proportion of flagged students did not withdraw. Predictions must therefore be treated as indicators for further human review, not definitive classifications or automated decisions.

The target represents withdrawal from an individual OULAD course presentation. It does not establish permanent departure from a university.

The model is based on OULAD and should not be assumed to generalise to another institution or population without further validation.

The 0.50 threshold is a provisional baseline setting, not an institutionally approved intervention threshold. It should remain configurable in the application.

## 6. Reproducibility and next work

The evaluation uses the existing modules:

- `ml/src/preprocessing.py`
- `ml/src/splitting.py`
- `ml/src/evaluation.py`

The model uses the existing preprocessing pipeline and class-weight-balanced Logistic Regression candidate.

Next work:

1. Preserve the model training and evaluation workflow as reproducible project code.
2. Integrate predictions into the application workflow.
3. Expose the threshold as a configurable setting.
4. Present risk indicators with appropriate limitations and human-review guidance.
5. Evaluate on additional institutional data before making deployment claims.

**Milestone conclusion:** The initial student-grouped Logistic Regression baseline has completed cross-validation and held-out test evaluation. Further model development and application integration remain separate tasks.

## Implementation verification — 1 January 2027

The baseline ML implementation and its unit tests have been verified.

- All 60 ML unit tests pass.
- Ruff lint passes across `ml/src` and `ml/tests`.
- Ruff format check passes across `ml/src` and `ml/tests`.
- HDFS cohort loading, record validation, typed DataFrame conversion and atomic CSV saving are covered by tests.
- Preprocessing, student-grouped holdout, grouped cross-validation, out-of-fold predictions, model evaluation and artifact saving are covered by tests.
- Student grouping is retained to prevent the same student appearing across training and validation/test partitions.
- The HDFS loader remains unchanged in this milestone; its existing 10 tests pass.

These checks verify the implementation and its tested behavior. They do not establish production readiness or replace end-to-end application testing.
