# EduPredict
## Big Data Educational Analytics and Prediction System

EduPredict is an academic Big Data project designed to process educational
data, analyse student performance, and generate predictive insights.

### Project objectives

- Manage student records.
- Ingest, clean and process educational datasets.
- Store datasets using Hadoop HDFS.
- Perform distributed processing using Hadoop MapReduce and YARN.
- Predict academic performance and course-withdrawal risk.
- Provide analytics and visual dashboards.
- Support reproducible deployment across different computers.

### Technology stack

- Python and FastAPI
- MongoDB
- Apache Hadoop 3.5.0 (HDFS, MapReduce and YARN)
- Python Hadoop Streaming
- Pandas and Scikit-learn
- Jupyter Notebook
- Apache Impala
- R / RStudio
- Tableau
- Podman / Docker-compatible deployment

### Repository structure

- `backend/` - API and application logic
- `data/` - Raw, processed and sample datasets
- `hadoop/` - Hadoop jobs and scripts
- `ml/` - Machine-learning development
- `dashboards/` - Data visualisation
- `docs/` - Project documentation
- `scripts/` - Utility scripts
- `deployment/` - Deployment configuration
- `tests/` - Automated tests

### Current progress

#### Hadoop environment

Hadoop 3.5.0 has been installed and verified on Fedora.

Verified infrastructure capabilities:

- HDFS upload, download and file operations
- YARN services
- Hadoop MapReduce execution
- NameNode and ResourceManager web interfaces

#### OULAD dataset

The Open University Learning Analytics Dataset (OULAD) has been
extracted and audited.

- Seven source CSV files are present under `data/raw/oulad/`.
- The source files are preserved as immutable inputs.
- Initial structural, missing-value and relationship checks have been run.
- Referential integrity checks passed.
- The dataset is distributed under CC BY 4.0.

#### VLE processing

Two Hadoop Streaming jobs have completed against the full
`studentVle.csv` dataset.

**Job 1 — Repeated-record classification**

- Classified repeated composite keys.
- Distinguished identical repeated records from conflicting records.
- Verified the output and inspected conflicting examples against the
  original CSV.

**Job 2 — VLE aggregation**

- Aggregated records by the VLE composite key.
- Used maximum-click selection as the provisional primary analytical
  scenario for conflicting repeated records.
- Retained minimum, maximum and sum scenarios for comparison.
- Recorded the policy and its limitations in D-016; final approval
  remains pending.
- Validated the complete HDFS output with zero validation errors.

These results establish a working batch-processing foundation.
They do not mean that all planned analytics, prediction models or
application components are complete.

### Initial research dataset

EduPredict's initial real-world learning analytics dataset is the
**Open University Learning Analytics Dataset (OULAD)**.

- Source: UCI Machine Learning Repository.
- Extracted source files: `data/raw/oulad/`.
- Original ZIP archive: not currently present in the working tree.
- Licence: CC BY 4.0; retain appropriate attribution.

The dataset contains information about courses, assessments,
students, registrations, assessment results and VLE interactions.
It originates from the Open University's context and should not be
treated as a representative sample of Pakistani institutions.

A course-presentation withdrawal must not automatically be interpreted
as permanent institutional dropout. VLE interactions must not be treated
as physical attendance.

Original source files must remain unchanged. Store cleaned and transformed
data separately under `data/processed/`.

### Academic deadline

6 January 2027.

### Portability

The project is being developed with configurable paths, environment
variables, reproducible setup instructions and a single-PC demonstration
mode. Multi-PC deployment is planned as an optional extension.