# EduPredict --- Project Decisions, Roadmap & Progress Tracker

**Project:** EduPredict --- Big Data Educational Analytics and
Prediction System\
**Academic deadline:** **6 January 2027**\
**Roadmap prepared:** 19 December 2026\
**Current development machine:** Yoga Book 370 --- Fedora 44 KDE\
**Potential second cluster machine:** ThinkPad W530 --- Windows 10

------------------------------------------------------------------------

## 1. Project objective

Build EduPredict to satisfy the Aptech academic project requirements
first, while developing it in a disciplined way that can later become a
serious, portfolio-quality project.

The project will bring together educational data ingestion, distributed
storage and processing, analytics, machine-learning predictions,
dashboards, and user-facing application functionality.

### Main functional areas

1.  User authentication and role management
2.  Student records management
3.  Educational data ingestion and cleaning
4.  Distributed data storage with Hadoop HDFS
5.  Big Data processing with Hadoop MapReduce
6.  Batch and real-time data processing
7.  Academic performance prediction
8.  Student dropout-risk prediction
9.  Course-demand forecasting
10. Anomaly detection
11. Big Data querying with Apache Impala
12. Statistical analysis with R
13. Dashboards and visualisation with Tableau
14. Notifications and alerts
15. Feedback and support

The exact interpretation of ambiguous requirements, especially "Apache
Server" and the real-time processing requirement, must be checked
against the original project specification before implementation
decisions are finalised.

------------------------------------------------------------------------

## 2. Decisions we have made

This section is the project's decision record. New decisions should be
added with a date rather than silently replacing earlier decisions.

### D-001 --- Academic requirements take priority

**Decision:** Complete a working, demonstrable academic version before
spending time on optional production features.

**Reason:** The deadline is 6 January 2027. A complete and verified
submission is more important than an ambitious architecture that remains
unfinished.

### D-002 --- Use a staged architecture

**Decision:** Develop and verify the local system first. Introduce
containers and multi-PC deployment in stages.

**Reason:** This reduces the number of moving parts while core Hadoop
functionality is still being established.

### D-003 --- Hybrid containerisation strategy

**Decision:** Containerise infrastructure where it provides clear value,
while keeping application and analytics development straightforward.

Planned approach: - Podman on Fedora for local container development. -
A Compose-compatible deployment definition where practical. -
Docker-compatible deployment on other machines where supported. -
Python/FastAPI and analytics code developed as normal project
components, then containerised when useful. - Persistent storage for
MongoDB and HDFS data. - Environment variables and configuration files
for machine-specific settings.

**Reason:** This is expected to be easier and lower-risk before the
deadline than containerising every component immediately.

### D-004 --- Multi-PC Hadoop is optional before submission

**Decision:** A working single-PC Hadoop environment is the baseline. A
genuine multi-PC cluster is an additional capability, not a condition
for completing the academic project.

**Reason:** Multi-PC networking, firewall configuration, host discovery,
and container networking can consume time. The project must remain
demonstrable if the second PC is unavailable.

### D-005 --- Preserve portability

**Decision:** The project must not depend on one particular PC or a
developer's home-directory paths.

Requirements: - No hardcoded personal home paths or fixed machine IP
addresses in application code. - Use environment variables and example
configuration files. - Keep setup and startup instructions in the
repository. - Provide sample datasets and database/HDFS initialisation
scripts. - Document required ports, services, versions, and resource
expectations. - Provide a reproducible single-PC presentation mode. -
Keep a path toward multi-PC deployment.

### D-006 --- Keep real Hadoop in the solution

**Decision:** Use actual Hadoop HDFS and MapReduce for the required
distributed-storage and processing functionality. Pandas or a local
simulation must not be presented as a replacement for Hadoop.

### D-007 --- Python framework and libraries

**Decision:** - FastAPI: Python API/backend. - Pandas: data preparation
and cleaning. - Scikit-learn: machine-learning models. - Jupyter
Notebook: exploration and model experimentation. - PySpark may be
considered for additional distributed analytics, but it does not replace
the required Hadoop MapReduce demonstration.

### D-008 --- Protect the working baseline

**Decision:** Keep the current local Hadoop installation available until
the container-based deployment has been verified. Do not remove a
working setup merely because a container alternative is planned.


### Companion architecture decision log

The detailed, continuously maintained decision record is stored separately at
`docs/DECISION_LOG.md` in the project repository. The roadmap remains the
milestone/progress tracker; the companion log records each decision's context,
reasoning, alternatives, consequences, and verification criteria. Update both
when a material decision changes project scope or implementation.

### D-009 --- Separate application accounts from educational data

**Decision (19 December 2026):** Use MongoDB with FastAPI for application
accounts and authentication-related records. Use Hadoop HDFS for the
educational datasets required by the project, and Hadoop MapReduce for
distributed processing of those datasets.

MongoDB will hold application user identities, password hashes, roles,
permissions, account status, and relevant application metadata. FastAPI
will enforce authentication and authorization. Passwords must never be
stored in plain text; use a suitable password-hashing algorithm.

HDFS will hold large educational/analytical datasets such as academic
records, attendance, LMS activity, and prepared feature datasets. Where
practical, analytical files should use student IDs or pseudonymous keys
rather than direct personal identifiers. Keep any identity-to-analytics
mapping access-controlled in the application data layer.

**Reason:** The EduPredict specification explicitly names HDFS for
scalable educational-data storage and lists MongoDB Compass and Shell in
the software requirements. This gives both technologies a clear,
non-duplicative responsibility. The specification does not prescribe
MongoDB's exact data model, so this division is a documented design
choice.

------------------------------------------------------------------------

## 3. Planned technology stack

  -----------------------------------------------------------------------
  Area                    Planned technology      Purpose
  ----------------------- ----------------------- -----------------------
  Backend API             Python, FastAPI         Application endpoints
                                                  and business logic

  Application data        MongoDB                 User accounts,
                                                  authentication-related
                                                  records, roles and
                                                  application metadata

  Distributed storage     Hadoop HDFS             Large educational and
                                                  analytical datasets

  Distributed processing  Hadoop MapReduce        Demonstrate distributed
                                                  batch processing

  Resource management     YARN                    Manage Hadoop
                                                  processing jobs

  Data preparation        Pandas                  Clean and transform
                                                  datasets

  Machine learning        Scikit-learn            Performance, dropout
                                                  and demand models

  Exploration             Jupyter Notebook        Data exploration and
                                                  model development

  Big Data SQL            Apache Impala           Query compatible Hadoop
                                                  datasets

  Statistical analysis    R / RStudio             Statistical analysis

  Dashboards              Tableau                 Academic and
                                                  operational
                                                  visualisation

  Infrastructure          Podman / Compose;       Reproducible services
  packaging               Docker-compatible       
                          deployment              

  Version control         Git                     Source history and
                                                  collaboration

  Documentation           Markdown                Setup, architecture,
                                                  usage and decisions
  -----------------------------------------------------------------------

**Architecture boundary:** MongoDB is the application/account store;
HDFS is the educational analytics store. Avoid duplicating full student
records in both systems without a specific requirement. Define the
student identifier and any identity mapping carefully in the data
dictionary.

**Open requirement:** Confirm what the academic specification means by
"Apache Server." Do not assume this means Apache HTTP Server until the
specification is checked.

**Open requirement:** Confirm what level of real-time processing is
expected. Hadoop MapReduce is batch-oriented; a separate streaming
technology may be needed if the specification requires genuine event
streaming.

------------------------------------------------------------------------

## 4. Current machine and deployment plan

### Development machine --- Yoga Book 370

-   Fedora 44 KDE
-   Intel Core i5, 7th generation
-   16 GB RAM
-   256 GB SSD
-   Podman installed
-   Primary environment for development and the initial Hadoop cluster

### Potential worker machine --- ThinkPad W530

-   Windows 10
-   Intel Core i7-3720QM
-   16 GB RAM
-   SSD
-   Potential second Hadoop worker

The ThinkPad may need a Linux/container environment and additional
configuration. Its suitability for Docker Desktop, WSL2, or another
runtime must be checked before committing to it.

### Intended cluster progression

1.  Local pseudo-distributed Hadoop cluster on Fedora.
2.  Reproducible container-based cluster on one PC.
3.  Optional multi-PC cluster with the ThinkPad as a worker.
4.  Keep single-PC mode available as the reliable presentation fallback.

A multi-PC deployment will require private network connectivity, stable
hostnames or configurable addresses, compatible Hadoop configuration,
accessible service ports, and persistent worker storage. Do not expose
an unsecured Hadoop cluster directly to the public internet.

------------------------------------------------------------------------

## 5. What we have completed

Progress below reflects the work completed by 19 December 2026.

### Project repository foundation

-   [x] Initial Git repository created in `~/EduPredict` (branch: `master`).
-   [x] Agreed top-level project directories created: `backend/`, `data/`, `hadoop/`, `ml/`, `dashboards/`, `docs/`, `scripts/`, `deployment/`, and `tests/`.
-   [x] `.gitignore` created for Python caches, virtual environments, secrets, generated data/model artefacts, logs and IDE/OS files.
-   [x] Initial `README.md` created with project objectives, planned technology stack, repository layout, progress and portability approach.
-   [x] Hadoop test CSV files retained in `data/samples/`.
-   [x] Initial commit recorded: `f5f4b80`.
-   [x] `git status` verified a clean working tree after the commit.

### System prerequisites

-   [x] Fedora development environment selected.
-   [x] OpenJDK 25.0.5 installed.
-   [x] Python 3.14.10 installed.
-   [x] pip 26.0.1 installed.
-   [x] Git 2.56.0 installed.
-   [x] Podman 5.8.9 installed.
-   [x] OpenSSH 10.2p1 installed.
-   [x] SSH service enabled.
-   [x] Podman `hello-world` test passed.

### Hadoop installation and configuration

-   [x] Hadoop 3.5.0 binary downloaded and extracted.
-   [x] Hadoop installed at `~/apps/hadoop`.
-   [x] `JAVA_HOME` and `HADOOP_HOME` configured in `~/.bashrc`.
-   [x] Hadoop `hadoop version` command verified.
-   [x] Hadoop `hadoop-env.sh` configured with Java path.
-   [x] HDFS NameNode and DataNode directories created.
-   [x] `core-site.xml` configured with `hdfs://localhost:9000`.
-   [x] `hdfs-site.xml` configured with replication factor 1 and local
    storage directories.
-   [x] `mapred-site.xml` configured to use YARN and `HADOOP_MAPRED_HOME` propagated to the ApplicationMaster, map and reduce containers.
-   [x] `yarn-site.xml` configured with the MapReduce shuffle service
    and ResourceManager hostname.
-   [x] Passwordless SSH to localhost configured and verified.
-   [x] `hdfs getconf -confKey fs.defaultFS` returned
    `hdfs://localhost:9000`.
-   [x] `ssh -o BatchMode=yes localhost 'echo SSH_OK'` returned
    `SSH_OK`.
-   [x] Java 25 and Hadoop 3.5.0 CLI checks passed.

### Important compatibility note

The Hadoop CLI running successfully on Java 25 does **not** prove that
every Hadoop service and workload is fully compatible with Java 25. We
are testing the actual NameNode, DataNode, YARN and MapReduce
functionality. If a real compatibility issue appears, investigate the
logs and make a deliberate runtime decision rather than downgrading
pre-emptively.

### Verified local Hadoop milestones

-   [x] NameNode formatted once; do not format again.
-   [x] HDFS services started successfully.
-   [x] NameNode, DataNode and SecondaryNameNode process checks passed.
-   [x] HDFS test directory created.
-   [x] HDFS upload, listing, read and download tests passed; downloaded CSV matched the original with `diff`.
-   [x] YARN services started successfully.
-   [x] ResourceManager and NodeManager process checks passed.
-   [x] Hadoop MapReduce WordCount example completed successfully through YARN (one map task and one reduce task; zero failed shuffles).
-   [x] NameNode web interface (`http://localhost:9870`) and YARN ResourceManager interface (`http://localhost:8088`) opened and checked.

### Not yet verified

-   [ ] Container-based Hadoop deployment built and tested.
-   [ ] MongoDB integration verified.
-   [ ] FastAPI integration verified.
-   [ ] ML models trained and evaluated.
-   [ ] Tableau dashboard connected to project data.
-   [ ] Full project workflow tested end to end.

------------------------------------------------------------------------

### Architecture and data-design documents drafted --- 19 December 2026

The first design-document set has been drafted for review and implementation:
- `docs/DECISION_LOG.md` — detailed decision history and reasoning (D-001 to D-013).
- `docs/DATA_DICTIONARY.md` — MongoDB collection contracts, analytical CSV schemas, HDFS layout, validation rules, and unresolved institutional assumptions.
- `docs/AUTHENTICATION_AND_API_DESIGN.md` — proposed FastAPI authentication flow, permission model, endpoint outline, and security baseline.
- `data/schemas/README.md` — dataset file conventions and pointer to the data dictionary.

These documents are **design drafts**, not completed software milestones. MongoDB, FastAPI, authentication, dataset ingestion, and schema validation remain unimplemented and must be tested before their roadmap tasks are checked off.

### Progress update --- 19 December 2026

The initial repository foundation milestone is complete. The repository is
located at `~/EduPredict`, uses the `master` branch, and has a clean working
tree after commit `f5f4b80`. The project directories, initial README,
`.gitignore`, and sample Hadoop CSV files are tracked. Dataset schema design
and application implementation have not yet started.

---

## 6. Roadmap to the academic deadline

**Deadline: 6 January 2027**

The following is a priority-based roadmap. Dates are planning targets,
not claims that tasks are already complete. If a task takes longer than
expected, preserve the academic deliverable and reduce optional scope.

### Phase 1 --- Finish and verify Hadoop foundation

**Target: 19--21 December**

-   [x] Run the final configuration checks.
-   [x] Format the NameNode once, after confirming the configured data
    directory is correct.
-   [x] Start HDFS.
-   [x] Verify NameNode, DataNode and SecondaryNameNode.
-   [x] Create an HDFS test directory.
-   [x] Upload, list, read and download a test file; compare local and downloaded copies.
-   [x] Start YARN.
-   [x] Verify ResourceManager and NodeManager.
-   [x] Run a real MapReduce WordCount example through YARN.
-   [x] Inspect the reducer output stored in HDFS.
-   [x] Open and check the NameNode and YARN web interfaces.
-   [x] Record the successful Hadoop foundation milestone in this tracker.

**Caution:** `hdfs namenode -format` is an initialisation operation. Do
not repeat it after the cluster contains data unless intentionally
resetting the HDFS namespace.

### Phase 2 --- Data and application foundation

**Target: 22--25 December**

-   [x] Create the Git repository and agreed project folder structure.
-   [x] Create the initial `.gitignore` and `README.md`.
-   [x] Preserve the Hadoop test input and downloaded verification copy under `data/samples/`.
-   [x] Create the initial Git commit (`f5f4b80` — `Initial EduPredict project structure and documentation`); verify the working tree is clean.
-   [ ] Define the educational dataset schema.
-   [x] Download the OULAD research dataset from the official UCI repository and verify its archive and seven extracted CSV files.
-   [ ] Profile data quality, validate relationships, and document the final dataset mappings and limitations.
-   [ ] Document dataset source, fields, assumptions and limitations.
-   [ ] Set up MongoDB and verify CRUD operations.
-   [ ] Build the initial FastAPI service.
-   [ ] Implement initial authentication and role structure.
-   [ ] Implement student record management.
-   [ ] Build data ingestion and cleaning scripts.
-   [ ] Upload cleaned datasets to HDFS.

### Phase 3 --- Big Data processing and machine learning

**Target: 26--29 December**

-   [ ] Implement and test the MapReduce workflow.
-   [ ] Demonstrate HDFS input and output.
-   [ ] Build academic performance prediction.
-   [ ] Build dropout-risk prediction.
-   [ ] Build course-demand forecasting if dataset and time permit.
-   [ ] Implement anomaly detection at an achievable scope.
-   [ ] Evaluate models with appropriate metrics.
-   [ ] Save model artefacts and document how to reproduce predictions.
-   [ ] Investigate the real-time processing requirement and implement
    the smallest valid solution.

### Phase 4 --- Querying, statistics and visualisation

**Target: 30 December--2 January**

-   [ ] Configure Apache Impala if a compatible environment is
    available.
-   [ ] Demonstrate queries against the appropriate Hadoop data.
-   [ ] Perform statistical analysis in RStudio.
-   [ ] Build required Tableau dashboards.
-   [ ] Integrate prediction results with the application or dashboard.
-   [ ] Implement a basic notification/alert workflow.
-   [ ] Implement feedback/support functionality at the required
    academic scope.

### Phase 5 --- Integration, testing and submission

**Target: 3--6 January**

-   [ ] Run an end-to-end demonstration.
-   [ ] Test all required roles and permissions.
-   [ ] Test invalid inputs and failure cases.
-   [ ] Verify that data can be ingested, stored, processed and
    visualised.
-   [ ] Prepare installation and configuration instructions.
-   [ ] Prepare architecture diagrams, flowcharts and DFDs.
-   [ ] Prepare user guide and technical documentation.
-   [ ] Document assumptions, known limitations and test results.
-   [ ] Prepare sample datasets and reproducible scripts.
-   [ ] Create the final source-code ZIP/repository snapshot.
-   [ ] Record a demonstration video.
-   [ ] Perform a clean setup test if time allows.
-   [ ] Freeze scope and prepare final submission by **6 January 2027**.

------------------------------------------------------------------------

## 7. Containerisation and multi-PC roadmap

These tasks support portability, but must not block the academic
baseline.

### Container milestone

-   [ ] Identify which Hadoop services need separate containers.
-   [ ] Build a version-pinned Hadoop 3.5.0 image.
-   [ ] Create a Compose-compatible deployment definition.
-   [ ] Configure service names and internal networking.
-   [ ] Add persistent volumes for HDFS metadata and data.
-   [ ] Externalise machine-specific settings.
-   [ ] Add health checks and startup ordering where practical.
-   [ ] Verify HDFS and a MapReduce job in the container environment.
-   [ ] Document start, stop, reset and troubleshooting commands.

### Multi-PC milestone

Only proceed once the local and container-based cluster works.

-   [ ] Check ThinkPad virtualisation and container-runtime
    compatibility.
-   [ ] Decide on a supported Linux/container runtime for the ThinkPad.
-   [ ] Ensure both PCs can communicate over a trusted private network.
-   [ ] Configure the master and worker hostnames.
-   [ ] Configure Hadoop worker roles and data directories.
-   [ ] Configure firewall access only for required cluster services.
-   [ ] Start the worker services.
-   [ ] Verify that the master recognises the remote worker.
-   [ ] Run a distributed HDFS and MapReduce test.
-   [ ] Document how to reproduce the cluster on another network.

------------------------------------------------------------------------

## 8. After the deadline --- production and portfolio phase

After 6 January 2027, the focus changes from meeting the academic
specification to engineering quality, reliability and portfolio
presentation.

### Priority A --- Make the project production-grade

-   [ ] Review and improve architecture boundaries.
-   [ ] Add robust authentication, authorisation and tenant/data-access
    controls where applicable.
-   [ ] Add API validation, error handling and structured logging.
-   [ ] Add automated backend and data-pipeline tests.
-   [ ] Add model evaluation, versioning and reproducibility.
-   [ ] Add data-quality checks and pipeline monitoring.
-   [ ] Add backup and restore procedures for MongoDB and HDFS.
-   [ ] Improve security and secret management.
-   [ ] Add performance monitoring and resource limits.
-   [ ] Improve documentation and operational runbooks.

### Priority B --- Make deployment genuinely portable

-   [ ] Finalise container images and Compose configuration.
-   [ ] Test on a clean second PC.
-   [ ] Support configurable single-PC and multi-PC profiles.
-   [ ] Add setup, startup, health-check and teardown scripts.
-   [ ] Add automated sample-data initialisation.
-   [ ] Add CI checks for builds and tests.
-   [ ] Document supported operating systems and hardware requirements.
-   [ ] Consider a cloud deployment only after local reproducibility is
    reliable.

### Priority C --- Extend Big Data capabilities

-   [ ] Improve multi-node Hadoop deployment.
-   [ ] Add a proper streaming platform if the use case justifies it.
-   [ ] Improve Impala integration and query performance.
-   [ ] Explore PySpark for additional distributed analytics.
-   [ ] Add larger datasets and controlled load tests.
-   [ ] Compare single-node and multi-node processing results.
-   [ ] Add monitoring and fault-recovery demonstrations.

### Priority D --- Portfolio presentation

-   [ ] Publish a clean repository with a clear README.
-   [ ] Include architecture and deployment diagrams.
-   [ ] Add a concise project demonstration video.
-   [ ] Document design decisions and trade-offs.
-   [ ] Include test evidence and measured results.
-   [ ] Publish a portfolio case study describing the problem,
    architecture, implementation and lessons learned.
-   [ ] Prepare a repeatable demonstration that works on a machine other
    than the development laptop.

------------------------------------------------------------------------

## 9. Scope control and risk management

When time is limited, use this order:

1.  **Must work:** HDFS, MapReduce, required data processing, required
    predictions, required application functionality and required
    dashboards.
2.  **Must be explainable:** Architecture, data flow, installation, test
    results, assumptions and limitations.
3.  **Should be reproducible:** Scripts, pinned versions, sample data
    and environment configuration.
4.  **Optional before deadline:** Physical multi-PC Hadoop, advanced
    streaming, cloud deployment and extensive production hardening.

### Risks to monitor

  -----------------------------------------------------------------------
  Risk                                Mitigation
  ----------------------------------- -----------------------------------
  Java 25 incompatibility with a      Test each daemon and real MapReduce
  Hadoop service                      jobs; inspect logs before changing
                                      Java

  Container networking complexity     Verify the local cluster first; add
                                      containers in stages

  ThinkPad compatibility              Treat it as optional; check runtime
                                      support before installation

  Insufficient RAM/storage            Limit service resource use and use
                                      compact test datasets

  Impala setup takes too long         Prioritise required evidence and
                                      document environment constraints;
                                      do not fake integration

  Real-time requirement is more       Confirm the specification early and
  demanding than expected             choose the smallest valid streaming
                                      design

  Scope expands near deadline         Freeze nonessential features and
                                      protect testing/documentation time
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 10. Working rules

1.  Work in small, verifiable steps.
2.  Explain what each command does and why it is needed.
3.  Verify each service before moving to the next.
4.  Keep a record of commands, versions, outputs and known issues.
5.  Do not claim a feature works until it has been tested.
6.  Do not replace required technologies with superficial simulations.
7.  Keep machine-specific configuration outside source code.
8.  Keep the single-PC demonstration path working.
9.  Add optional complexity only when the core project is stable.
10. Update this file whenever a significant decision or milestone
    changes.

------------------------------------------------------------------------

## 11. Immediate next actions

The local single-PC Hadoop foundation is verified. The next technical
session should begin Phase 2:

1.  [x] Create the Git repository and project folder structure; record the initial commit (`f5f4b80`).
2.  Review and validate the drafted data dictionary and CSV schemas against the original Aptech specification / actual dataset; then identify a suitable sample dataset.
3.  Set up MongoDB and verify basic CRUD operations against the drafted collection design.
4.  Create the initial FastAPI service.
5.  Plan the ingestion and cleaning pipeline that will feed HDFS.

Keep the verified local Hadoop setup intact. Containerisation and the
optional ThinkPad multi-PC cluster remain later milestones and must not
block the academic baseline.

**Current status (19 December 2026):** Hadoop 3.5.0 is installed. HDFS
file operations, YARN services, and a real MapReduce WordCount job have
all been verified on the Fedora development machine. The WordCount job
completed with one map task and one reduce task. Container deployment,
application integration, and end-to-end EduPredict functionality remain
unverified.

------------------------------------------------------------------------

*This document is the working project decision log and roadmap. Update
checkboxes only after verification, and revise dates when actual
progress requires it.*

---

<!-- OULAD DATASET DOCUMENTATION UPDATE — 2026-12-19 -->
### Dataset acquisition progress — 19 December 2026

- [x] Downloaded the OULAD archive from the UCI repository.
- [x] Verified ZIP archive integrity.
- [x] Extracted all seven expected CSV files into `data/raw/oulad/`.
- [x] Recorded initial row counts and column headers.
- [ ] Profile missing values, duplicates, and invalid records.
- [ ] Validate keys and relationships across all seven files.
- [ ] Finalise source-to-project field mappings and analytical labels.
- [ ] Build and test reproducible ingestion and cleaning scripts.
- [ ] Upload validated datasets to HDFS.

The download and structural inspection do not constitute full data-quality
validation. The original archive and extracted source files are preserved
as raw inputs.
