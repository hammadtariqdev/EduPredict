#!/usr/bin/env python3
"""Submit the day-28 withdrawal cohort integration job using Hadoop Streaming."""

import os
import shlex
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

# ---------------------------------------------------------
# Project paths and Hadoop configuration
# ---------------------------------------------------------

JOB_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = JOB_DIR.parents[2]

HADOOP_HOME = Path(
    os.environ.get(
        "HADOOP_HOME",
        str(Path.home() / "apps" / "hadoop"),
    )
).expanduser()

HADOOP_BIN = HADOOP_HOME / "bin" / "hadoop"
HDFS_BIN = HADOOP_HOME / "bin" / "hdfs"

STREAMING_JAR = (
    HADOOP_HOME / "share" / "hadoop" / "tools" / "lib" / "hadoop-streaming-3.5.0.jar"
)

MAPPER = JOB_DIR / "mapper.py"

STUDENT_INFO_FILE = Path(
    os.environ.get(
        "EDUPREDICT_STUDENT_INFO_FILE",
        str(PROJECT_ROOT / "data" / "raw" / "oulad" / "studentInfo.csv"),
    )
).expanduser()

REGISTRATION_FILE = Path(
    os.environ.get(
        "EDUPREDICT_REGISTRATION_FILE",
        str(PROJECT_ROOT / "data" / "raw" / "oulad" / "studentRegistration.csv"),
    )
).expanduser()

COURSES_FILE = Path(
    os.environ.get(
        "EDUPREDICT_COURSES_FILE",
        str(PROJECT_ROOT / "data" / "raw" / "oulad" / "courses.csv"),
    )
).expanduser()

HDFS_ENGAGEMENT_INPUT = os.environ.get(
    "EDUPREDICT_JOB4_ENGAGEMENT_INPUT",
    "/edupredict/output/vle-engagement-day28-run-1",
)

HDFS_OUTPUT = os.environ.get(
    "EDUPREDICT_JOB4_OUTPUT",
    "/edupredict/output/withdrawal-cohort-day28-run-1",
)

HDFS_STAGING_ROOT = "/edupredict/staging/job4"

REPORT_DIR = PROJECT_ROOT / "reports"


# ---------------------------------------------------------
# Command execution helpers
# ---------------------------------------------------------


def run_check(command, description):
    """Run a command and raise an error if it fails."""
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=False,
    )

    if result.returncode != 0:
        raise RuntimeError(f"{description} failed:\n{result.stdout}\n{result.stderr}")

    return result


def hdfs_path_exists(path):
    """Check whether an HDFS path exists."""
    result = subprocess.run(
        [str(HDFS_BIN), "dfs", "-test", "-e", path],
        capture_output=True,
        text=True,
        check=False,
    )

    if result.returncode not in (0, 1):
        raise RuntimeError(f"Could not check HDFS path: {path}\n{result.stderr}")

    return result.returncode == 0


def write_log_header(log_file, staging_input):
    """Write job configuration without recording the HMAC secret."""
    log_file.write("=" * 65 + "\n")
    log_file.write("EduPredict - Day-28 Withdrawal Cohort Job\n")
    log_file.write("=" * 65 + "\n")
    log_file.write(f"Started: {datetime.now().astimezone().isoformat()}\n")
    log_file.write(f"Hadoop home: {HADOOP_HOME}\n")
    log_file.write(f"Student info staging input: {staging_input}\n")
    log_file.write(f"Registration lookup: {REGISTRATION_FILE}\n")
    log_file.write(f"Course lookup: {COURSES_FILE}\n")
    log_file.write(f"Job 3 engagement input: {HDFS_ENGAGEMENT_INPUT}\n")
    log_file.write(f"Hadoop output: {HDFS_OUTPUT}\n")
    log_file.write(f"Mapper: {MAPPER}\n")
    log_file.write("Reducers: 0 (map-only)\n")
    log_file.write("HMAC secret: supplied securely; value not logged\n")
    log_file.write("\n")


# ---------------------------------------------------------
# Main job workflow
# ---------------------------------------------------------


def main():
    """Validate dependencies, stage inputs, submit Job 4, and verify output."""

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = REPORT_DIR / f"withdrawal_cohort_{timestamp}.log"

    staging_dir = f"{HDFS_STAGING_ROOT}/run-{timestamp}"
    staging_input = f"{staging_dir}/studentInfo.csv"

    print("EduPredict - Day-28 Withdrawal Cohort Integration")
    print("-" * 55)

    try:
        # 1. Read the pseudonymization key without printing or logging it.

        secret_value = os.environ.get("EDUPREDICT_STUDENT_KEY_SECRET")

        if not secret_value:
            raise ValueError(
                "EDUPREDICT_STUDENT_KEY_SECRET is not set. "
                "Set it in the shell before running Job 4."
            )

        secret_bytes = secret_value.encode("utf-8")

        if len(secret_bytes) < 32:
            raise ValueError(
                "EDUPREDICT_STUDENT_KEY_SECRET must contain at least 32 UTF-8 bytes."
            )

        # 2. Validate local dependencies.

        for path, description in [
            (HADOOP_BIN, "Hadoop executable"),
            (HDFS_BIN, "HDFS executable"),
            (STREAMING_JAR, "Hadoop Streaming JAR"),
            (MAPPER, "Job 4 mapper"),
            (STUDENT_INFO_FILE, "studentInfo.csv"),
            (REGISTRATION_FILE, "studentRegistration.csv"),
            (COURSES_FILE, "courses.csv"),
        ]:
            if not path.is_file():
                raise FileNotFoundError(f"{description} not found: {path}")

        print("[PASS] Local Hadoop and source files found.")

        # 3. Verify HDFS connectivity and completed Job 3 output.

        run_check(
            [str(HDFS_BIN), "dfs", "-ls", "/"],
            "HDFS connectivity check",
        )

        if not hdfs_path_exists(HDFS_ENGAGEMENT_INPUT):
            raise FileNotFoundError(
                f"Job 3 HDFS output does not exist: {HDFS_ENGAGEMENT_INPUT}"
            )

        if not hdfs_path_exists(f"{HDFS_ENGAGEMENT_INPUT}/_SUCCESS"):
            raise RuntimeError(
                "Job 3 output has no _SUCCESS marker. "
                "Refusing to use incomplete engagement data."
            )

        print("[PASS] HDFS is accessible.")
        print("[PASS] Completed Job 3 output found.")

        # 4. Prevent accidental output overwriting.

        if hdfs_path_exists(HDFS_OUTPUT):
            raise FileExistsError(
                f"Output path already exists: {HDFS_OUTPUT}\n"
                "Choose a new EDUPREDICT_JOB4_OUTPUT path before rerunning."
            )

        if hdfs_path_exists(staging_dir):
            raise FileExistsError(
                f"Temporary staging path already exists: {staging_dir}"
            )

        print("[PASS] Job 4 output path is available.")

        # 5. Create temporary local copies for Hadoop's distributed cache.
        #
        # The temporary directory is private to this process. The HMAC key
        # file is restricted to the current user and is never logged.

        with tempfile.TemporaryDirectory(
            prefix="edupredict-job4-"
        ) as temporary_directory:
            temporary_path = Path(temporary_directory)

            engagement_file = temporary_path / "vle_engagement.tsv"
            secret_file = temporary_path / "student_key.secret"

            secret_file.write_bytes(secret_bytes)
            secret_file.chmod(0o600)

            # Merge Job 3's HDFS part files into one local lookup file.
            run_check(
                [
                    str(HDFS_BIN),
                    "dfs",
                    "-getmerge",
                    HDFS_ENGAGEMENT_INPUT,
                    str(engagement_file),
                ],
                "Fetching Job 3 engagement output",
            )

            if not engagement_file.is_file() or engagement_file.stat().st_size == 0:
                raise RuntimeError(
                    "Merged Job 3 engagement lookup is missing or empty."
                )

            print("[PASS] Job 3 engagement lookup prepared.")

            # 6. Stage the studentInfo source in HDFS.
            #
            # The original local source file is not modified.

            run_check(
                [str(HDFS_BIN), "dfs", "-mkdir", "-p", staging_dir],
                "Creating temporary HDFS staging directory",
            )

            run_check(
                [
                    str(HDFS_BIN),
                    "dfs",
                    "-put",
                    str(STUDENT_INFO_FILE),
                    staging_input,
                ],
                "Staging studentInfo.csv in HDFS",
            )

            run_check(
                [str(HDFS_BIN), "dfs", "-chmod", "700", staging_dir],
                "Restricting HDFS staging directory permissions",
            )

            run_check(
                [str(HDFS_BIN), "dfs", "-chmod", "600", staging_input],
                "Restricting staged studentInfo permissions",
            )

            print("[PASS] studentInfo.csv staged in HDFS.")

            # 7. Build Hadoop Streaming command.
            #
            # Each side input is distributed under a short, predictable name.
            # The mapper reads the HMAC key from its distributed local file.

            distributed_files = ",".join(
                [
                    str(MAPPER),
                    f"{REGISTRATION_FILE}#studentRegistration.csv",
                    f"{COURSES_FILE}#courses.csv",
                    f"{engagement_file}#vle_engagement.tsv",
                    f"{secret_file}#student_key.secret",
                ]
            )

            command = [
                str(HADOOP_BIN),
                "jar",
                str(STREAMING_JAR),
                "-D",
                "mapreduce.job.reduces=0",
                "-files",
                distributed_files,
                "-cmdenv",
                "REGISTRATION_FILE=studentRegistration.csv",
                "-cmdenv",
                "COURSES_FILE=courses.csv",
                "-cmdenv",
                "ENGAGEMENT_FILE=vle_engagement.tsv",
                "-cmdenv",
                "STUDENT_KEY_SECRET_FILE=student_key.secret",
                "-input",
                staging_input,
                "-output",
                HDFS_OUTPUT,
                "-mapper",
                "python3 mapper.py",
                "-reducer",
                "NONE",
            ]

            # 8. Submit the job and preserve its complete log.

            print("\nSubmitting Job 4 to Hadoop...")
            print(f"Log: {log_path}")

            with log_path.open("w", encoding="utf-8") as log_file:
                write_log_header(log_file, staging_input)

                log_file.write("Command:\n")
                log_file.write(shlex.join(command) + "\n\n")
                log_file.write("=" * 65 + "\n")
                log_file.flush()

                result = subprocess.run(
                    command,
                    stdout=log_file,
                    stderr=subprocess.STDOUT,
                    text=True,
                    check=False,
                )

                log_file.write("\n")
                log_file.write("=" * 65 + "\n")
                log_file.write(f"Exit code: {result.returncode}\n")
                log_file.write(f"Finished: {datetime.now().astimezone().isoformat()}\n")

            if result.returncode != 0:
                raise RuntimeError(
                    f"Hadoop Streaming job failed. Inspect the log: {log_path}"
                )

            print("[PASS] Hadoop Streaming job completed.")

        # 9. Verify the output success marker.

        if not hdfs_path_exists(f"{HDFS_OUTPUT}/_SUCCESS"):
            raise RuntimeError(
                "Job returned successfully, but _SUCCESS was not found. "
                f"Inspect the output and log: {log_path}"
            )

        print("[PASS] HDFS _SUCCESS marker verified.")

        # 10. Remove the temporary HDFS copy of studentInfo.csv.
        #
        # The original local CSV and final Job 4 output are preserved.

        cleanup_result = subprocess.run(
            [
                str(HDFS_BIN),
                "dfs",
                "-rm",
                "-r",
                "-skipTrash",
                staging_dir,
            ],
            capture_output=True,
            text=True,
            check=False,
        )

        if cleanup_result.returncode == 0:
            print("[PASS] Temporary HDFS staging data cleaned up.")
        else:
            print(
                "[WARNING] Job succeeded, but temporary HDFS staging "
                f"cleanup failed: {cleanup_result.stderr}",
                file=sys.stderr,
            )

        print("\nJob 4 completed successfully.")
        print(f"HDFS output: {HDFS_OUTPUT}")
        print(f"Execution log: {log_path}")
        print("\nNext step: validate the complete cohort output.")

    except (
        FileNotFoundError,
        FileExistsError,
        ValueError,
        RuntimeError,
    ) as error:
        print(f"\nERROR: {error}", file=sys.stderr)
        print(
            f"Temporary HDFS staging, if created, is at: {staging_dir}",
            file=sys.stderr,
        )
        return 1

    except KeyboardInterrupt:
        print("\nJob launcher interrupted.", file=sys.stderr)
        print(
            f"Check temporary HDFS staging at: {staging_dir}",
            file=sys.stderr,
        )
        return 130

    return 0


if __name__ == "__main__":
    sys.exit(main())
