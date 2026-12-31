# EduPredict — VLE Duplicate Aggregation (MapReduce Job 2)

## Execution
- Execution environment: Local Hadoop 3.5.0 cluster using YARN.
- Input: Job 1 classification output.
- Output: `/edupredict/output/vle-aggregation-max-run-1`
- Processing: Hadoop Streaming MapReduce.

## Verified results

| Metric | Result |
|---|---:|
| Total distinct composite keys (all groups) | 8,459,320 |
| Rows collapsed | 2,195,960 |
| Minimum aggregation total | 24,682,486 |
| Maximum aggregation total | 34,402,738 |
| Sum aggregation total | 39,605,099 |
| Selected maximum aggregation total | 34,402,738 |
| Failed shuffles | 0 |
| Validation errors | 0 |

Job 1 classified 6,844,815 keys as occurring exactly once and 1,614,505 as repeated-key groups. Job 2 emits one output record for every distinct composite key, so its 8,459,320 output keys include both categories.

## Aggregation policy
The current implementation selects the maximum `sum_click` value for
each repeated composite key.

**Decision status: Proposed.** Maximum aggregation is a provisional
policy, not a final claim about the correct interpretation of conflicting
source records. The minimum, maximum and sum alternatives remain
documented for later review against model behaviour and data semantics.

## Evidence and limitations
The original local Hadoop execution log is retained outside Git.
The HDFS output and recorded validation results are preserved. This
summary does not independently re-run the job.
