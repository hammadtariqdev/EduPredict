# EduPredict — Day-28 VLE Engagement (MapReduce Job 3)

## Execution
- Execution environment: Local Hadoop 3.5.0 cluster using YARN.
- Input: Job 2 selected-aggregation output and the OULAD VLE lookup.
- Output: `/edupredict/output/vle-engagement-day28-run-1`
- Processing: Hadoop Streaming MapReduce.

## Verified results

| Metric | Result |
|---|---:|
| Map input records | 8,459,320 |
| Map output records | 2,307,032 |
| Records excluded after day 28 | 6,152,288 |
| VLE lookup entries | 25,456 |
| Reducer groups/output records | 28,792 |
| Total clicks in output | 8,661,903 |
| Failed shuffles | 0 |
| Validation errors | 0 |

## Feature definition
One output record represents a student-course-presentation combination.
The output contains:

- Total clicks
- Active days
- Unique resources
- Activity-type diversity
- Average daily clicks
- Clicks in weeks 1–4

The weekly buckets are days 0–6, 7–13, 14–20 and 21–28.

## Day-28 cutoff rules
- Activity dated on or before day 28 is eligible.
- Activity after day 28 is excluded.
- Negative activity dates are included in overall engagement metrics,
  but not in weekly buckets.
- Zero-click activity can still contribute to active-day and resource
  counts.
- Unknown activity types do not contribute to activity-type diversity.

Average daily clicks are calculated as total clicks divided by distinct
active days, with zero used when there are no active days.

## Validation
The independent validator passed:
- 28,792 records.
- 28,792 unique keys.
- 8,661,903 total clicks.
- Zero validation errors.

Average-value validation accounts for six-decimal output rounding.

## Evidence and limitations
The original local Hadoop execution log is retained outside Git.
This summary records the verified pipeline results; it does not
independently re-run the job.
