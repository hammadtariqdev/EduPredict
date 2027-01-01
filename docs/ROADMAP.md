# EduPredict — Project Decisions, Roadmap & Progress Tracker

**Project:** EduPredict — Big Data Educational Analytics and Prediction System
**Academic deadline:** **6 January 2027**
**Roadmap updated:** 29 December 2026

**Current development machine:** Yoga Book 370 — Fedora 44 KDE
**Potential second cluster machine:** ThinkPad W530 — Windows 10

---

## 1. Project objective

Build EduPredict to satisfy the Aptech academic project requirements first, while developing it in a disciplined way that can later become a serious, portfolio-quality project.

The project will bring together educational data ingestion, distributed storage and processing, analytics, machine-learning predictions, dashboards, and user-facing application functionality.

### Main functional areas

1. User authentication and role management
2. Student records management
3. Educational data ingestion and cleaning
4. Distributed data storage with Hadoop HDFS
5. Big Data processing with Hadoop MapReduce
6. Batch and real-time data processing
7. Academic performance prediction
8. Student dropout-risk prediction
9. Course-demand forecasting
10. Anomaly detection
11. Big Data querying with Apache Impala
12. Statistical analysis with R
13. Dashboards and visualisation with Tableau
14. Notifications and alerts
15. Feedback and support

The exact interpretation of ambiguous requirements, especially "Apache Server" and the real-time processing requirement, must be checked against the original project specification before implementation decisions are finalised.

---

## 2. Decisions we have made

This section is the project's decision record. New decisions should be added with a date rather than silently replacing earlier decisions.

### D-001 — Academic requirements take priority

**Decision:** Complete a working, demonstrable academic version before spending time on optional production features.

**Reason:** The deadline is 6 January 2027. A complete and verified submission is more important than an ambitious architecture that remains unfinished.

### D-002 — Use a staged architecture

**Decision:** Develop and verify the local system first. Introduce containers and multi-PC deployment in stages.

**Reason:** This reduces the number of moving parts while core Hadoop functionality is still being established.

### D-003 — Hybrid containerisation strategy

**Decision:** Containerise infrastructure where it provides clear value, while keeping application and analytics development straightforward.

Planned approach:

- Podman on Fedora for local container development.
- A Compose-compatible deployment definition where practical.
- Docker-compatible deployment on other machines where supported.
- Python/FastAPI and analytics code developed as normal project components, then containerised when useful.
- Persistent storage for MongoDB and HDFS data.
- Environment variables and configuration files for machine-specific settings.

**Reason:** This is expected to be easier and lower-risk before the deadline than containerising every component immediately.

### D-004 — Multi-PC Hadoop is optional before submission

**Decision:** A working single-PC Hadoop environment is the baseline. A genuine multi-PC cluster is an additional capability, not a condition for completing the academic project.

**Reason:** Multi-PC networking, firewall configuration, host discovery, and container networking can consume time. The project must remain demonstrable if the second PC is unavailable.

### D-005 — Preserve portability

**Decision:** The project must not depend on one particular PC or a developer's home-directory paths.

Requirements:

- No hardcoded personal home paths or fixed machine IP addresses in application code.
- Use environment variables and example configuration files.
- Keep setup and startup instructions in the repository.
- Provide sample datasets and database/HDFS initialisation scripts.
- Document required ports, services, versions, and resource expectations.
- Provide a reproducible single-PC presentation mode.
- Keep a path toward multi-PC deployment.

### D-006 — Keep real Hadoop in the solution

**Decision:** Use actual Hadoop HDFS and MapReduce for the required distributed-storage and processing functionality. Pandas or a local simulation must not be presented as a replacement for Hadoop.

### D-007 — Python framework and libraries

**Decision:**

- FastAPI: Python API/backend.
- Pandas: data preparation and cleaning.
- Scikit-learn: machine-learning models.
- Jupyter Notebook: exploration and model experimentation.
- PySpark may be considered for additional distributed analytics, but it does not replace the required Hadoop MapReduce demonstration.

### D-008 — Protect the working baseline

**Decision:** Keep the current local Hadoop installation available until the container-based deployment has been verified. Do not remove a working setup merely because a container alternative is planned.

### Companion architecture decision log

The detailed, continuously maintained decision record is stored separately at `docs/DECISION_LOG.md` in the project repository. The roadmap remains the milestone/progress tracker; the companion log records each decision's context, reason, alternatives, consequences, and verification criteria. Update both when a material decision changes project scope or implementation.

### D-009 — Separate application accounts from educational data

**Decision (19 December 2026):** Use MongoDB with FastAPI for application accounts and authentication-related records. Use Hadoop HDFS for the educational datasets required by the project, and Hadoop MapReduce for distributed processing of those datasets.

MongoDB will hold application user identities, password hashes, roles, permissions, account status, and relevant application metadata. FastAPI will enforce authentication and authorization. Passwords must never be stored in plain text; use a suitable password-hashing algorithm.

HDFS will hold large educational/analytical datasets such as academic records, attendance, LMS activity, and prepared feature datasets. Where practical, analytical files should use student IDs or pseudonymous keys rather than direct personal identifiers. Keep any identity-to-analytics mapping access-controlled in the application data layer.

**Reason:** The EduPredict specification explicitly names HDFS for scalable educational-data storage and lists MongoDB Compass and Shell in the software requirements. This gives both technologies a clear, non-duplicative responsibility. The specification does not prescribe MongoDB's exact data model, so this division is a documented design choice.

---

## 3. Planned technology stack

| Area | Planned technology | Purpose |
|---|---|---|
| Backend API | Python, FastAPI | Application endpoints and business logic |
| Application data | MongoDB | User accounts, authentication-related records, roles and application metadata |
| Distributed storage | Hadoop HDFS | Large educational and analytical datasets |
| Distributed processing | Hadoop MapReduce | Demonstrate distributed batch processing |
| Resource management | YARN | Manage Hadoop processing jobs |
| Data preparation | Pandas | Clean and transform datasets |
| Machine learning | Scikit-learn | Performance, dropout and demand models |
| Exploration | Jupyter Notebook | Data exploration and model development |
| Big Data SQL | Apache Impala | Query compatible Hadoop datasets |
| Statistical analysis | R / RStudio | Statistical analysis |
| Dashboards | Tableau | Academic and operational visualisation |
| Infrastructure packaging | Podman / Compose; Docker-compatible deployment | Reproducible services |
| Version control | Git | Source history and collaboration |
| Documentation | Markdown | Setup, architecture, usage and decisions |

**Architecture boundary:** MongoDB is the application/account store; HDFS is the educational analytics store. Avoid duplicating full student records in both systems without a specific requirement. Define the student identifier and any identity mapping carefully in the data dictionary.

**Open requirement:** Confirm what the academic specification means by "Apache Server." Do not assume this means Apache HTTP Server until the specification is checked.

**Open requirement:** Confirm what level of real-time processing is expected. Hadoop MapReduce is batch-oriented; a separate streaming technology may be needed if the specification requires genuine event streaming.

---

## 4. Current machine and deployment plan

### Development machine — Yoga Book 370

- Fedora 44 KDE
- Intel Core i5, 7th generation
- 16 GB RAM
- 256 GB SSD
- Podman installed
- Primary environment for development and the initial Hadoop cluster

### Potential worker machine — ThinkPad W530

- Windows 10
- Intel Core i7-3720QM
- 16 GB RAM
- SSD
- Potential second Hadoop worker

The ThinkPad may need a Linux/container environment and additional configuration. Its suitability for Docker Desktop, WSL2, or another runtime must be checked before committing to it.

### Intended cluster progression

1. Local pseudo-distributed Hadoop cluster on Fedora.
2. Reproducible container-based cluster on one PC.
3. Optional multi-PC cluster with the ThinkPad as a worker.
4. Keep single-PC mode available as the reliable presentation fallback.

A multi-PC deployment will require private network connectivity, stable hostnames or configurable addresses, compatible Hadoop configuration, accessible service ports, and persistent worker storage. Do not expose an unsecured Hadoop cluster directly to the public internet.

---

## 5. What we have completed

Progress below reflects work verified through **24 December 2026**. A checked item means the work was implemented or inspected with evidence; it does not imply that the entire EduPredict system is complete.

### Project repository foundation

- [x] Initial Git repository created in `~/EduPredict` (branch: `master`).
- [x] Agreed top-level project directories created: `backend/`, `data/`, `hadoop/`, `ml/`, `dashboards/`, `docs/`, `scripts/`, `deployment/`, and `tests/`.
- [x] `.gitignore` created for Python caches, virtual environments, secrets, generated data/model artefacts, logs and IDE/OS files.
- [x] Initial `README.md` created with project objectives, planned technology stack, repository layout, progress and portability approach.
- [x] Hadoop test CSV files retained in `data/samples/`.
- [x] Initial commit recorded: `f5f4b80`.
- [x] Roadmap and architecture documentation commit recorded: `81e1c17`.

### System prerequisites

- [x] Fedora development environment selected.
- [x] OpenJDK 25.0.5 installed.
- [x] Python 3.14.10 installed.
- [x] pip 26.0.1 installed.
- [x] Git 2.56.0 installed.
- [x] Podman 5.8.9 installed.
- [x] OpenSSH installed and SSH service enabled.
- [x] Podman `hello-world` test passed.

### Hadoop installation and configuration

- [x] Hadoop 3.5.0 binary downloaded and extracted.
- [x] Hadoop installed at `~/apps/hadoop`.
- [x] `JAVA_HOME` and `HADOOP_HOME` configured in `~/.bashrc`.
- [x] Hadoop `hadoop version` command verified.
- [x] Hadoop `hadoop-env.sh` configured with Java path.
- [x] HDFS NameNode and DataNode directories created.
- [x] `core-site.xml` configured with `hdfs://localhost:9000`.
- [x] `hdfs-site.xml` configured with replication factor 1 and local storage directories.
- [x] `mapred-site.xml` configured to use YARN and `HADOOP_MAPRED_HOME` propagated to the ApplicationMaster, map and reduce containers.
- [x] `yarn-site.xml` configured with the MapReduce shuffle service and ResourceManager hostname.
- [x] Passwordless SSH to localhost configured and verified.
- [x] `hdfs getconf -confKey fs.defaultFS` returned `hdfs://localhost:9000`.
- [x] `ssh -o BatchMode=yes localhost 'echo SSH_OK'` returned `SSH_OK`.
- [x] Java 25 and Hadoop 3.5.0 CLI checks passed.

### Important compatibility note

The Hadoop CLI running successfully on Java 25 does **not** prove that every Hadoop service and workload is fully compatible with Java 25. The actual NameNode, DataNode, YARN and MapReduce functionality has been exercised. If a real compatibility issue appears, investigate the logs and make a deliberate runtime decision rather than downgrading pre-emptively.

### Verified local Hadoop milestones

- [x] NameNode formatted once; do not format again.
- [x] HDFS services started successfully.
- [x] NameNode, DataNode and SecondaryNameNode process checks passed.
- [x] HDFS test directory created.
- [x] HDFS upload, listing, read and download tests passed; downloaded CSV matched the original with `diff`.
- [x] YARN services started successfully.
- [x] ResourceManager and NodeManager process checks passed.
- [x] Hadoop MapReduce WordCount example completed successfully through YARN (one map task and one reduce task; zero failed shuffles).
- [x] NameNode web interface (`http://localhost:9870`) and YARN ResourceManager interface (`http://localhost:8088`) opened and checked.

### OULAD dataset acquisition and audit

The project uses the Open University Learning Analytics Dataset (OULAD) from the UCI Machine Learning Repository.

- [x] Downloaded and extracted all seven expected CSV files into `data/raw/oulad/`.
- [x] Verified the original ZIP archive integrity when it was available.
- [x] Recorded row counts, headers, missing-value markers and key structures.
- [x] Profiled missing values, repeated keys and basic numeric ranges using a streamed audit.
- [x] Checked important relationships across the seven files using composite course/presentation keys where appropriate.
- [x] Confirmed `?` is used as a missing-value marker in several source fields.
- [x] Documented source fields, mappings, assumptions and limitations in the OULAD field guide and data dictionary.
- [x] Retained audit reports under `reports/`.
- [x] Preserved the extracted source CSV files under `data/raw/oulad/`.

The original ZIP archive was previously downloaded and integrity-checked, but is not currently present in the working tree. The extracted source CSV files remain available. Initial profiling and referential checks do not establish that every source field has been semantically validated.

### Hadoop VLE duplicate-classification job

The first full-data MapReduce job classifies repeated `studentVle.csv` composite keys. Its purpose is to distinguish unique records, identical repeated records and conflicting repeated records before choosing an aggregation policy.

- [x] Implemented the mapper, reducer and job runner under `hadoop/jobs/vle_quality/`.
- [x] Added a small test input and inspection utilities.
- [x] Tested the job locally and ran it against the full HDFS input.
- [x] Inspected the output and checked representative conflicts against the original source data.
- [x] Verified zero invalid output rows during inspection.

**Full-dataset run:**

- HDFS input: `/edupredict/input/oulad/studentVle.csv`
- HDFS output: `/edupredict/output/vle-quality-run-1`
- Input data rows: **10,655,280**
- Unique composite keys: **6,844,815**
- Identical repeated-key groups: **435,431**
- Conflicting repeated-key groups: **1,179,074**
- Total repeated-key groups: **1,614,505**
- Rows beyond the first occurrence in repeated groups: **2,195,960**
- Reducer output groups: **1,614,505**
- Failed shuffles: **0**
- Invalid inspected output rows: **0**

The job completed successfully. Three map attempts were killed/retried during execution; this did not prevent successful completion.

### Hadoop VLE aggregation job

The second full-data MapReduce job aggregates VLE records by the composite key:

`(code_module, code_presentation, id_student, id_site, date)`

- [x] Implemented mapper, reducer and job runner under `hadoop/jobs/vle_aggregation/`.
- [x] Added a small integration fixture and mapper/reducer pipeline test.
- [x] Passed the local mapper/reducer integration test.
- [x] Ran the aggregation job against the full HDFS `studentVle.csv` input.
- [x] Validated the complete HDFS output and inspected job counters.
- [x] Confirmed zero validation errors in the full output inspection.

**Local integration test result:**

- Valid input rows: 6
- Output composite keys: 4
- Primary selected total: 19
- Minimum scenario total: 14
- Maximum scenario total: 19
- Sum scenario total: 26
- Result: **PASS**

**Full-dataset run:**

- HDFS input: `/edupredict/input/oulad/studentVle.csv`
- HDFS output: `/edupredict/output/vle-aggregation-max-run-1`
- Valid input rows: **10,655,280**
- Unique keys: **6,844,815**
- Identical repeated keys: **435,431**
- Conflicting repeated keys: **1,179,074**
- Output composite keys: **8,459,320**
- Rows collapsed: **2,195,960**
- Minimum-scenario total: **24,682,486**
- Maximum-scenario total: **34,402,738**
- Sum-scenario total: **39,605,099**
- Selected maximum-scenario total: **34,402,738**
- Map input records including header: **10,655,281**
- Map output records: **10,655,280**
- Reduce output records: **8,459,320**
- Failed shuffles: **0**
- Validation errors: **0**
- Result: **PASS — full HDFS aggregation output validated.**

The HDFS output contains `_SUCCESS` and two reducer part files. The successful run demonstrates full-dataset Hadoop processing; it does not mean the downstream day-28 feature dataset or prediction models are complete.

### Aggregation-policy status and caveat

The current aggregation job retains scenario totals and uses the maximum `sum_click` value for a conflicting repeated key as its primary selected value. Exact repeated rows collapse to one value; unique keys retain their value.

This is a provisional analytical policy, not a fact prescribed by OULAD. Maximum is conservative against double-counting, but it may undercount if repeated records represent additive partial observations. Minimum, maximum and sum alternatives have been retained for sensitivity analysis. The provisional policy is recorded as D-016 in `docs/DECISION_LOG.md`.
Its status remains Proposed until the rationale and limitations have
been reviewed and the policy is explicitly approved or revised.

### Not yet verified or completed



- [ ] Review and approve or revise the provisional aggregation policy recorded in D-016 of `docs/DECISION_LOG.md`.

- [x] Day-28 cohort definition and withdrawal-feature rules implemented and validated through Jobs 3 and 4.
- [ ] Academic performance prediction model trained and evaluated.
- [ ] Withdrawal-risk prediction model trained and evaluated.
- [ ] Course-demand forecasting implemented, if time and data permit.
- [ ] Anomaly detection implemented at an achievable scope.
- [ ] MongoDB integration and CRUD operations verified.
- [ ] FastAPI integration verified.
- [ ] Authentication, roles and permissions implemented and tested.
- [ ] Institutional student-record schema confirmed against the Aptech specification.
- [ ] Required application workflow integrated with analytics.
- [ ] Apache Impala configured and demonstrated, if compatible environment is available.
- [ ] R statistical analysis completed.
- [ ] Tableau dashboard connected to project data.
- [ ] Real-time processing requirement clarified and addressed.
- [ ] Full project workflow tested end to end.
- [ ] Container-based Hadoop deployment built and tested.
- [ ] Optional multi-PC Hadoop cluster verified.

### Documentation status

The project has draft and working documents for decisions, data definitions, API/authentication design, dataset conventions, the OULAD field guide and the day-28 withdrawal-feature specification. Documentation does not count as implementation evidence: application services, model training, dashboards and end-to-end integration must be separately tested before their milestones are marked complete.

---

## 6. Roadmap to the academic deadline

**Deadline: 6 January 2027**

The following is a revised priority-based roadmap based on work verified through 24 December. Dates are planning targets, not claims that tasks are already complete. The remaining time is limited; protect the minimum complete academic demonstration and reduce optional scope when necessary.

### Phase 1 — Hadoop foundation

**Status: Complete**

- [x] Verify Hadoop configuration.
- [x] Start and verify HDFS.
- [x] Start and verify YARN.
- [x] Test HDFS upload, listing, reading and downloading.
- [x] Run a real MapReduce WordCount job through YARN.
- [x] Inspect output stored in HDFS.
- [x] Check NameNode and YARN web interfaces.
- [x] Record the verified foundation.

**Caution:** `hdfs namenode -format` is an initialisation operation. Do not repeat it after the cluster contains data unless intentionally resetting the HDFS namespace.

### Phase 2 — Dataset audit and analytical data foundation

**Status: OULAD audit and initial VLE HDFS processing complete; institutional application data and ingestion remain pending.**

- [x] Create the Git repository and agreed project folder structure.
- [x] Create the initial `.gitignore` and `README.md`.
- [x] Preserve Hadoop test input and verification samples under `data/samples/`.
- [x] Download and extract the OULAD dataset.
- [x] Audit all seven OULAD CSV files for row counts, missing values, repeated keys, basic ranges and important relationships.
- [x] Document OULAD source fields, mappings, assumptions and limitations.
- [x] Retain audit reports and the extracted source files.
- [x] Upload `studentVle.csv` to HDFS at `/edupredict/input/oulad/studentVle.csv`.
- [x] Implement and run the VLE duplicate-classification MapReduce job.
- [x] Implement, test and run the VLE aggregation MapReduce job.
- [x] Implement and run day-28 VLE engagement aggregation through Hadoop Streaming/YARN.
- [x] Integrate the eligible day-28 withdrawal cohort and validate its HDFS output through Hadoop Streaming/YARN.
- [ ] Review and approve or revise the provisional VLE aggregation policy recorded in D-016.
- [ ] Review the institutional student/application schema against the original Aptech specification.
- [ ] Set up MongoDB and verify required CRUD operations.
- [ ] Build the initial FastAPI service.
- [ ] Implement the required authentication and role structure.
- [ ] Implement the required student-record workflow.
- [ ] Build the institutional data ingestion and cleaning workflow.
- [ ] Prepare and upload the required derived analytical datasets to separate HDFS paths.

### Phase 3 — Cohort features, Big Data processing and machine learning

**Status: Four Hadoop jobs complete, including the validated day-28 engagement dataset and withdrawal cohort. Model development and evaluation remain pending.**

- [x] Demonstrate full OULAD VLE input and output through HDFS.
- [x] Classify repeated VLE composite keys using Hadoop MapReduce.
- [x] Aggregate VLE records using Hadoop MapReduce.
- [x] Validate aggregation output and retain alternative totals for sensitivity analysis.
- [x] Implement and validate day-28 VLE engagement aggregation (Job 3).
- [x] Finalise and implement the day-28 cohort eligibility, withdrawal target and feature-generation rules (Job 4).
- [x] Validate the integrated day-28 analytical dataset, including zero-filled eligible records without VLE activity.
- [x] Define the prediction target and exclude post-outcome information from model features.
- [ ] Review and approve or revise the provisional VLE aggregation policy recorded in D-016.
- [ ] Build a baseline withdrawal-risk prediction model.
- [ ] Build academic performance prediction if the required labels and time permit.
- [ ] Evaluate models with suitable metrics and a defensible validation strategy.
- [ ] Save model artefacts and document reproducible prediction steps.
- [ ] Implement course-demand forecasting only if the core prediction workflow is complete.
- [ ] Implement anomaly detection at a realistic academic scope.
- [ ] Clarify the real-time processing requirement against the original specification; implement the smallest valid solution or document the constraint and proposed design.

### Phase 4 — Querying, statistics and visualisation

**Target: 30 December 2026–2 January 2027**

- [ ] Configure Apache Impala if a compatible environment is available.
- [ ] Demonstrate queries against the appropriate Hadoop data.
- [ ] Perform statistical analysis in RStudio.
- [ ] Build the required Tableau dashboards using validated data.
- [ ] Integrate prediction results with the application or dashboard.
- [ ] Implement a basic notification/alert workflow if required.
- [ ] Implement feedback/support functionality at the required academic scope.

Do not spend the remaining time forcing an incompatible optional service to work at the expense of core requirements. Record genuine environment limitations rather than claiming an integration that has not been tested.

### Phase 5 — Integration, testing and submission

**Target: 3–6 January 2027**

- [ ] Run the smallest complete end-to-end demonstration.
- [ ] Test required roles and permissions.
- [ ] Test invalid inputs and important failure cases.
- [ ] Verify that data can be ingested, stored, processed and visualised.
- [ ] Prepare installation and configuration instructions.
- [ ] Prepare architecture diagrams, flowcharts and DFDs.
- [ ] Prepare the user guide and technical documentation.
- [ ] Document assumptions, known limitations and actual test results.
- [ ] Prepare sample datasets and reproducible scripts.
- [ ] Create the final source-code ZIP/repository snapshot.
- [ ] Record a demonstration video.
- [ ] Perform a clean setup test if time allows.
- [ ] Freeze scope and prepare final submission by **6 January 2027**.

---

## 7. Containerisation and multi-PC roadmap

These tasks support portability, but must not block the academic baseline.

### Container milestone

- [ ] Identify which Hadoop services need separate containers.
- [ ] Build a version-pinned Hadoop 3.5.0 image.
- [ ] Create a Compose-compatible deployment definition.
- [ ] Configure service names and internal networking.
- [ ] Add persistent volumes for HDFS metadata and data.
- [ ] Externalise machine-specific settings.
- [ ] Add health checks and startup ordering where practical.
- [ ] Verify HDFS and a MapReduce job in the container environment.
- [ ] Document start, stop, reset and troubleshooting commands.

### Multi-PC milestone

Only proceed once the local and container-based cluster works.

- [ ] Check ThinkPad virtualisation and container-runtime compatibility.
- [ ] Decide on a supported Linux/container runtime for the ThinkPad.
- [ ] Ensure both PCs can communicate over a trusted private network.
- [ ] Configure the master and worker hostnames.
- [ ] Configure Hadoop worker roles and data directories.
- [ ] Configure firewall access only for required cluster services.
- [ ] Start the worker services.
- [ ] Verify that the master recognises the remote worker.
- [ ] Run a distributed HDFS and MapReduce test.
- [ ] Document how to reproduce the cluster on another network.

---

## 8. After the deadline — production and portfolio phase

After 6 January 2027, the focus changes from meeting the academic specification to engineering quality, reliability and portfolio presentation.

### Priority A — Make the project production-grade

- [ ] Review and improve architecture boundaries.
- [ ] Add robust authentication, authorisation and tenant/data-access controls where applicable.
- [ ] Add API validation, error handling and structured logging.
- [ ] Add automated backend and data-pipeline tests.
- [ ] Add model evaluation, versioning and reproducibility.
- [ ] Add data-quality checks and pipeline monitoring.
- [ ] Add backup and restore procedures for MongoDB and HDFS.
- [ ] Improve security and secret management.
- [ ] Add performance monitoring and resource limits.
- [ ] Improve documentation and operational runbooks.

### Priority B — Make deployment genuinely portable

- [ ] Finalise container images and Compose configuration.
- [ ] Test on a clean second PC.
- [ ] Support configurable single-PC and multi-PC profiles.
- [ ] Add setup, startup, health-check and teardown scripts.
- [ ] Add automated sample-data initialisation.
- [ ] Add CI checks for builds and tests.
- [ ] Document supported operating systems and hardware requirements.
- [ ] Consider a cloud deployment only after local reproducibility is reliable.

### Priority C — Extend Big Data capabilities

- [ ] Improve multi-node Hadoop deployment.
- [ ] Add a proper streaming platform if the use case justifies it.
- [ ] Improve Impala integration and query performance.
- [ ] Explore PySpark for additional distributed analytics.
- [ ] Add larger datasets and controlled load tests.
- [ ] Compare single-node and multi-node processing results.
- [ ] Add monitoring and fault-recovery demonstrations.

### Priority D — Portfolio presentation

- [ ] Publish a clean repository with a clear README.
- [ ] Include architecture and deployment diagrams.
- [ ] Add a concise project demonstration video.
- [ ] Document design decisions and trade-offs.
- [ ] Include test evidence and measured results.
- [ ] Publish a portfolio case study describing the problem, architecture, implementation and lessons learned.
- [ ] Prepare a repeatable demonstration that works on a machine other than the development laptop.

---

## 9. Scope control and risk management

When time is limited, use this order:

1. **Must work:** HDFS, MapReduce, required data processing, required predictions, required application functionality and required dashboards.
2. **Must be explainable:** Architecture, data flow, installation, test results, assumptions and limitations.
3. **Should be reproducible:** Scripts, pinned versions, sample data and environment configuration.
4. **Optional before deadline:** Physical multi-PC Hadoop, advanced streaming, cloud deployment and extensive production hardening.

### Risks to monitor

| Risk | Mitigation |
|---|---|
| Java 25 incompatibility with a Hadoop service | Test each daemon and real MapReduce jobs; inspect logs before changing Java. |
| Container networking complexity | Verify the local cluster first; add containers in stages. |
| ThinkPad compatibility | Treat it as optional; check runtime support before installation. |
| Insufficient RAM/storage | Limit service resource use and use compact test datasets. |
| Impala setup takes too long | Prioritise required evidence and document environment constraints; do not fake integration. |
| Real-time requirement is more demanding than expected | Confirm the specification early and choose the smallest valid streaming design. |
| Scope expands near deadline | Freeze nonessential features and protect testing/documentation time. |
| Aggregation policy changes analytical totals | Record the policy and rationale; preserve alternative totals and source data for sensitivity analysis. |

---

## 10. Working rules

1. Work in small, verifiable steps.
2. Explain what each command does and why it is needed.
3. Verify each service before moving to the next.
4. Keep a record of commands, versions, outputs and known issues.
5. Do not claim a feature works until it has been tested.
6. Do not replace required technologies with superficial simulations.
7. Keep machine-specific configuration outside source code.
8. Keep the single-PC demonstration path working.
9. Add optional complexity only when the core project is stable.
10. Update this file whenever a significant decision or milestone changes.

---

## 11. Immediate next actions

The single-PC Hadoop foundation and four-job analytical pipeline are verified. The day-28 withdrawal cohort is now available as a validated HDFS dataset. The next priority is to develop and evaluate a defensible baseline withdrawal-risk model while progressing the minimum academic application requirements.

1. [ ] Review the maximum-value VLE aggregation policy, its limitations and sensitivity totals; approve or revise D-016 in `docs/DECISION_LOG.md`.
2. [ ] Build a baseline day-28 withdrawal-risk prediction model using the validated Job 4 dataset.
3. [ ] Split training and evaluation data by pseudonymised student identity to prevent the same student appearing across both sets.
4. [ ] Evaluate class imbalance and suitable classification metrics; document model performance and limitations.
5. [ ] Review the Aptech specification and prioritise the minimum required MongoDB, FastAPI, authentication and student-record workflow.
6. [ ] Complete the required statistical analysis and Tableau evidence using validated data.
7. [ ] Clarify and address the real-time processing and Apache Server requirements.
8. [ ] Reserve the final days for integration, testing, diagrams, documentation and submission packaging.

**Current status (30 December 2026):** Hadoop 3.5.0, HDFS, YARN and the local WordCount foundation are verified on Fedora. All seven OULAD CSV files have been extracted and audited. The `studentVle.csv` source has been uploaded to HDFS. Four Hadoop jobs have completed their implementation and validation milestones, including day-28 VLE engagement aggregation and withdrawal cohort integration. The Job 4 output contains 27,421 eligible records and passed independent HDFS validation. Model training and evaluation, institutional application/database functionality, dashboards, real-time processing clarification and full end-to-end integration remain unfinished.

---

*This document is the working project roadmap and progress tracker. Detailed decision reasoning belongs in `docs/DECISION_LOG.md`. Update checkboxes only after verification, and revise dates when actual progress requires it.*

---

## Appendix A — OULAD dataset audit tracker

### Dataset acquisition — 19 December 2026

- [x] Downloaded the OULAD archive from the UCI repository.
- [x] Verified ZIP archive integrity.
- [x] Extracted all seven expected CSV files into `data/raw/oulad/`.
- [x] Recorded initial row counts and column headers.

The original ZIP archive was previously downloaded and integrity-checked, but is not currently present in the working tree. The extracted source CSV files remain available under `data/raw/oulad/`.

### Dataset audit — 23 December 2026

- [x] Confirmed all seven extracted OULAD CSV files are present.
- [x] Recorded row counts and headers.
- [x] Ran a streamed audit of missing values, key repetition and basic ranges.
- [x] Corrected course/presentation relationship checks using the composite `(code_module, code_presentation)` key.
- [x] Confirmed `?` is used as a missing-value marker in several source fields.
- [x] Checked important relationships across the dataset.
- [x] Documented field mappings, assumptions and limitations.
- [x] Retained audit reports under `reports/`.
- [x] Preserved extracted source files under `data/raw/oulad/`.

### Audit observations

- OULAD contains seven CSV files: `assessments.csv`, `courses.csv`, `studentAssessment.csv`, `studentInfo.csv`, `studentRegistration.csv`, `studentVle.csv` and `vle.csv`.
- `studentVle.csv` contains **10,655,280** data rows.
- The `studentVle` composite key used for VLE analysis is `(code_module, code_presentation, id_student, id_site, date)`.
- Negative dates are valid relative-day values in this dataset and must not automatically be treated as invalid.
- `sum_click` records resource interactions. It must not be described as physical attendance.
- OULAD withdrawal represents withdrawal from a course presentation, not necessarily permanent institutional dropout.
- Missing markers and field-specific limitations are documented in the data dictionary/field guide.

Initial profiling and referential checks do not constitute complete semantic validation of every field.

---

## Appendix B — Hadoop VLE processing tracker

### Job 1 — Repeated-key classification

**Location:** `hadoop/jobs/vle_quality/`

- [x] Mapper implemented.
- [x] Reducer implemented.
- [x] Job runner implemented.
- [x] Test input retained.
- [x] Inspection utility implemented.
- [x] Full HDFS job completed.
- [x] Output inspected.
- [x] Representative conflicting records checked against the raw source.

**Input:** `/edupredict/input/oulad/studentVle.csv`
**Output:** `/edupredict/output/vle-quality-run-1`

| Measure | Verified result |
|---|---:|
| Input data rows | 10,655,280 |
| Unique composite keys | 6,844,815 |
| Identical repeated groups | 435,431 |
| Conflicting repeated groups | 1,179,074 |
| Total repeated groups | 1,614,505 |
| Rows beyond first occurrence | 2,195,960 |
| Invalid inspected output rows | 0 |
| Failed shuffles | 0 |

### Job 2 — VLE aggregation

**Location:** `hadoop/jobs/vle_aggregation/`

- [x] Mapper implemented.
- [x] Reducer implemented.
- [x] Job runner implemented.
- [x] Test input retained.
- [x] Local mapper/reducer integration test passed.
- [x] Full HDFS job completed.
- [x] Job counters inspected.
- [x] Full output validation passed.

**Input:** `/edupredict/input/oulad/studentVle.csv`
**Output:** `/edupredict/output/vle-aggregation-max-run-1`

| Measure | Verified result |
|---|---:|
| Valid input rows | 10,655,280 |
| Unique keys | 6,844,815 |
| Identical repeated keys | 435,431 |
| Conflicting repeated keys | 1,179,074 |
| Output composite keys | 8,459,320 |
| Rows collapsed | 2,195,960 |
| Minimum-scenario total | 24,682,486 |
| Maximum-scenario total | 34,402,738 |
| Sum-scenario total | 39,605,099 |
| Selected maximum-scenario total | 34,402,738 |
| Validation errors | 0 |

### Remaining analytical work

- [ ] Review and approve or revise the provisional aggregation policy recorded in D-016.
- [x] Finalise day-28 cohort inclusion/exclusion rules.
- [x] Define the withdrawal target label and prediction point.
- [x] Define feature availability at the prediction point to avoid leakage.
- [x] Generate and validate the day-28 feature dataset through Jobs 3 and 4.
- [ ] Train and evaluate a baseline withdrawal-risk model.
- [ ] Preserve reproducible model-training scripts, evaluation metrics and evidence.

---

---

<!-- ANALYTICAL-PIPELINE-UPDATE-20261230 -->

## Analytical Pipeline Implementation Update — 30 December 2026

### Completed Hadoop jobs

| Job | Description | HDFS output |
|---|---|---|
| Job 1 | VLE duplicate classification | `/edupredict/output/vle-quality-run-1` |
| Job 2 | VLE duplicate aggregation using the provisional maximum policy | `/edupredict/output/vle-aggregation-max-run-1` |
| Job 3 | Day-28 VLE engagement aggregation | `/edupredict/output/vle-engagement-day28-run-1` |
| Job 4 | Day-28 withdrawal cohort integration | `/edupredict/output/withdrawal-cohort-day28-run-1` |

All four jobs have completed their current implementation and validation milestones. Jobs 3 and 4 were executed through the actual Hadoop Streaming/YARN environment.

### Job 3 — VLE engagement

- Processed the selected Job 2 output.
- Generated 28,792 student-course-presentation engagement records.
- Applied the day-28 cutoff and the documented negative-day and zero-click handling rules.
- Independent output validation passed with zero errors.

### Job 4 — Withdrawal cohort

- Integrated student information, registration information, course metadata and Job 3 engagement features.
- Generated 27,421 eligible cohort records.
- Preserved 877 eligible records without qualifying VLE activity using zero-filled engagement features.
- Produced 5,012 positive and 22,409 negative targets.
- Used stable HMAC-SHA256 student pseudonyms rather than emitting raw student identifiers.
- Independent HDFS output validation passed with zero schema, numeric or feature consistency errors.

HDFS output:

`/edupredict/output/withdrawal-cohort-day28-run-1`

Execution log:

`reports/withdrawal_cohort_20261230_143429.log`

### Remaining analytical work

1. Develop the initial day-28 withdrawal-risk model.
2. Split training and evaluation data by pseudonymised student identity.
3. Evaluate class imbalance and appropriate classification metrics.
4. Document model performance, limitations and interpretation.
5. Integrate model outputs into the dashboard and application workflow.

### Scope clarification

The current completed analytical pipeline ends at Job 4, the validated cohort-generation job. Model training, model evaluation and dashboard integration are not yet complete.

D-016's maximum-value duplicate aggregation policy remains Proposed and should not be described as an approved data policy.

---

*End of roadmap.*

## Progress update — 1 January 2027

### Machine-learning withdrawal baseline

- [x] Implement preprocessing and feature/target/group separation.
- [x] Implement student-grouped development/test splitting.
- [x] Implement grouped cross-validation and model comparison.
- [x] Implement out-of-fold predictions.
- [x] Train and evaluate the selected logistic-regression baseline.
- [x] Save the trained pipeline and threshold as a model artifact.
- [x] Add automated ML unit tests.
- [x] Verify all 60 ML tests.
- [x] Verify Ruff lint and formatting.
- [ ] Integrate the model into the application and dashboard.
- [ ] Complete end-to-end project verification.

The baseline is an academic implementation milestone, not a claim that the complete EduPredict application is finished.
