
#!/usr/bin/env python3
"""
Submit the VLE aggregation job using Hadoop Streaming.

The job:
- Reads the original OULAD studentVle.csv from HDFS.
- Validates and maps VLE records.
- Groups records by their five-field composite key.
- Selects the maximum sum_click for each key.
- Records minimum, maximum, and sum scenarios in Hadoop counters.
- Saves output and a complete execution log.
"""

import os
import shlex
import subprocess
import sys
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

STREAMING_JAR = HADOOP_HOME / (
    "share/hadoop/tools/lib/hadoop-streaming-3.5.0.jar"
)

MAPPER = JOB_DIR / "mapper.py"
REDUCER = JOB_DIR / "reducer.py"

HDFS_INPUT = "/edupredict/input/oulad/studentVle.csv"
HDFS_OUTPUT = "/edupredict/output/vle-aggregation-max-run-1"

REPORT_DIR = PROJECT_ROOT / "reports"

REDUCER_COUNT = int(os.environ.get("EDUPREDICT_REDUCERS", "2"))


# ---------------------------------------------------------
# Command execution helpers
# ---------------------------------------------------------

def run_check(command, description):
    """Run a preflight command and stop if it fails."""

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=False,
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"{description} failed:\n"
            f"{result.stdout}\n{result.stderr}"
        )

    return result


def hdfs_path_exists(path):
    """Check whether an HDFS path exists."""

    result = subprocess.run(
        [str(HDFS_BIN), "dfs", "-test", "-e", path],
        capture_output=True,
        text=True,
        check=False,
    )

    return result.returncode == 0


def write_log_header(log_file):
    """Write job configuration and execution details to the log."""

    log_file.write("=" * 65 + "\n")
    log_file.write("EduPredict - VLE Aggregation Job\n")
    log_file.write("=" * 65 + "\n")
    log_file.write(
        f"Started: {datetime.now().astimezone().isoformat()}\n"
    )
    log_file.write(f"Hadoop home: {HADOOP_HOME}\n")
    log_file.write(f"Hadoop input: {HDFS_INPUT}\n")
    log_file.write(f"Hadoop output: {HDFS_OUTPUT}\n")
    log_file.write(f"Reducers: {REDUCER_COUNT}\n")
    log_file.write(f"Mapper: {MAPPER}\n")
    log_file.write(f"Reducer: {REDUCER}\n")
    log_file.write("\n")


# ---------------------------------------------------------
# Main job workflow
# ---------------------------------------------------------

def main():
    """Validate the environment, submit the job, and verify output."""

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = REPORT_DIR / f"vle_aggregation_{timestamp}.log"

    print("EduPredict - VLE Aggregation")
    print("-" * 40)

    try:
        # 1. Validate local dependencies.

        for path, description in [
            (HADOOP_BIN, "Hadoop executable"),
            (HDFS_BIN, "HDFS executable"),
            (STREAMING_JAR, "Hadoop Streaming JAR"),
            (MAPPER, "Mapper script"),
            (REDUCER, "Reducer script"),
        ]:
            if not path.is_file():
                raise FileNotFoundError(
                    f"{description} not found: {path}"
                )

        if REDUCER_COUNT < 1:
            raise ValueError("Reducer count must be at least 1.")

        print("[PASS] Local Hadoop and job files found.")

        # 2. Verify that HDFS is accessible.

        run_check(
            [str(HDFS_BIN), "dfs", "-ls", "/"],
            "HDFS connectivity check",
        )

        print("[PASS] HDFS is accessible.")

        # 3. Verify the original dataset exists in HDFS.

        if not hdfs_path_exists(HDFS_INPUT):
            raise FileNotFoundError(
                f"Required HDFS input does not exist: {HDFS_INPUT}"
            )

        print("[PASS] Original studentVle.csv found in HDFS.")

        # 4. Prevent accidental overwriting of previous results.

        if hdfs_path_exists(HDFS_OUTPUT):
            raise FileExistsError(
                f"Output path already exists: {HDFS_OUTPUT}\n"
                "Choose a new output path before running again."
            )

        print("[PASS] Output path is available.")

        # 5. Build the Hadoop Streaming command.

        command = [
            str(HADOOP_BIN),
            "jar",
            str(STREAMING_JAR),

            "-D",
            f"mapreduce.job.reduces={REDUCER_COUNT}",

            "-files",
            f"{MAPPER},{REDUCER}",

            "-input",
            HDFS_INPUT,

            "-output",
            HDFS_OUTPUT,

            "-mapper",
            "python3 mapper.py",

            "-reducer",
            "python3 reducer.py",
        ]

        # 6. Submit the job and preserve its complete log.

        print("\nSubmitting Hadoop Streaming job...")
        print(f"Log: {log_path}")

        with log_path.open("w", encoding="utf-8") as log_file:
            write_log_header(log_file)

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
            log_file.write(
                f"Exit code: {result.returncode}\n"
            )
            log_file.write(
                f"Finished: {datetime.now().astimezone().isoformat()}\n"
            )

        if result.returncode != 0:
            raise RuntimeError(
                "Hadoop Streaming job failed. "
                f"Inspect the log: {log_path}"
            )

        print("[PASS] Hadoop Streaming job completed.")

        # 7. Verify that Hadoop created its success marker.

        success_path = f"{HDFS_OUTPUT}/_SUCCESS"

        if not hdfs_path_exists(success_path):
            raise RuntimeError(
                "Job returned successfully, but _SUCCESS was not found. "
                f"Inspect the output and log: {log_path}"
            )

        print("[PASS] HDFS _SUCCESS marker verified.")

        # 8. Display the output location and log.

        print("\nAggregation job submitted successfully.")
        print(f"HDFS output: {HDFS_OUTPUT}")
        print(f"Execution log: {log_path}")

        print("\nNext step: inspect the Hadoop counters and output.")

    except (FileNotFoundError, FileExistsError, ValueError, RuntimeError) as error:
        print(f"\nERROR: {error}", file=sys.stderr)
        return 1

    except KeyboardInterrupt:
        print("\nJob launcher interrupted.", file=sys.stderr)
        return 130

    return 0


if __name__ == "__main__":
    sys.exit(main())
