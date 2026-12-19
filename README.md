# EduPredict
## Big Data Educational Analytics and Prediction System

EduPredict is an academic Big Data project designed to process educational
data, analyse student performance, and generate predictive insights.

### Project objectives

- Manage student records.
- Ingest, clean and process educational datasets.
- Store datasets using Hadoop HDFS.
- Perform distributed processing using Hadoop MapReduce and YARN.
- Predict academic performance and student dropout risk.
- Provide analytics and visual dashboards.
- Support reproducible deployment across different computers.

### Technology stack

- Python and FastAPI
- MongoDB
- Apache Hadoop 3.5.0 (HDFS, MapReduce and YARN)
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

Hadoop 3.5.0 has been installed and verified on Fedora.

Verified:
- HDFS upload, download and file operations
- YARN services
- Real Hadoop MapReduce WordCount job
- NameNode and ResourceManager web interfaces

Application development and integration are in progress.

### Academic deadline

6 January 2027.

### Portability

The project is being developed with configurable paths, environment
variables, reproducible setup instructions and a single-PC demonstration
mode. Multi-PC deployment is planned as an optional extension.

---

<!-- OULAD DATASET DOCUMENTATION UPDATE — 2026-12-19 -->
## Initial research dataset

EduPredict's initial real-world learning analytics dataset is the
**Open University Learning Analytics Dataset (OULAD)**.

- Source: UCI Machine Learning Repository, Open University Learning Analytics Dataset.
- Original archive: `data/raw/oulad_uci.zip`
- Extracted source files: `data/raw/oulad/`
- Licence: CC BY 4.0; retain appropriate attribution.
- Dataset acquisition and archive-integrity verification completed on 19 December 2026.

The extracted dataset contains seven CSV files covering courses, assessments,
student information, registrations, assessment results, and VLE interactions.
It is a research dataset from the Open University's context, not a
representative sample of Pakistani institutions.

A course withdrawal must not automatically be interpreted as permanent
institutional dropout. VLE interactions must not be treated as physical
attendance. Data profiling and relationship validation remain pending.

Original source files must remain unchanged. Store cleaned and transformed
data separately under `data/processed/`.
