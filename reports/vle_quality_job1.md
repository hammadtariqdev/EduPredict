# EduPredict — VLE Data Quality (MapReduce Job 1)

## Execution
- Execution environment: Local Hadoop 3.5.0 cluster using YARN.
- Input: `/edupredict/input/oulad/studentVle.csv`
- Output: `/edupredict/output/vle-quality-run-1`
- Processing: Hadoop Streaming MapReduce.

## Verified results

| Metric | Result |
|---|---:|
| Input rows | 10,655,280 |
| Keys occurring exactly once (UNIQUE) | 6,844,815 |
| Identical repeated-key groups | 435,431 |
| Conflicting repeated-key groups | 1,179,074 |
| Total repeated-key groups | 1,614,505 |
| Rows beyond first occurrence | 2,195,960 |
| Invalid rows | 0 |
| Failed shuffles | 0 |

## Purpose
Classify repeated VLE records using their composite key and distinguish
identical repeated records from records with conflicting values.

## Interpretation
The dataset contains substantial repeated composite keys. Conflicting
groups require an explicit aggregation policy before producing a
deduplicated analytical dataset.

This job identifies and classifies repeated records; it does not establish
that one aggregation policy is universally correct.

## Evidence and limitations
The original local Hadoop execution log is retained outside Git.
The figures above are recorded execution results. This summary does not
replace the original log or independently re-run the job.
