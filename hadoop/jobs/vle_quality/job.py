
#!/usr/bin/env python3
"""Submit the VLE quality classification job to Hadoop Streaming."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
JOB_DIR = Path(__file__).resolve().parent

MAPPER = JOB_DIR / "mapper.py"
REDUCER = JOB_DIR / "reducer.py"

HADOOP_HOME = Path(
    os.environ.get("HADOOP_HOME", str(Path.home() / "apps" / "hadoop"))
).expanduser()

STREAMING_JAR = (
    HADOOP_HOME
    / "share"
    / "hadoop"
    / "tools"
    / "lib"
    / "hadoop-streaming-3.5.0.jar"
)

DEFAULT_INPUT = "/edupredict/input/oulad/studentVle.csv"
DEFAULT_OUTPUT = "/edupredict/output/vle-quality-run-2"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run EduPredict's VLE quality MapReduce job."
    )

    parser.add_argument(
        "--input",
        default=os.environ.get("HDFS_VLE_INPUT", DEFAULT_INPUT),
        help="HDFS input CSV path.",
    )

    parser.add_argument(
        "--output",
        default=os.environ.get("HDFS_VLE_OUTPUT", DEFAULT_OUTPUT),
        help="New HDFS output directory.",
    )

    parser.add_argument(
        "--log-dir",
        type=Path,
        default=ROOT / "reports",
        help="Directory for execution logs.",
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and display the command without submitting it.",
    )

    return parser.parse_args()


def require_command(name: str) -> str:
    executable = shutil.which(name)

    if executable is None:
        raise RuntimeError(f"Required command not found in PATH: {name}")

    return executable


def run_check(command: list[str], description: str) -> None:
    result = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"{description} failed:\n{result.stdout}"
        )


def validate(args: argparse.Namespace) -> tuple[str, str]:
    print("========== PRE-FLIGHT CHECKS ==========")

    for source_file in (MAPPER, REDUCER, STREAMING_JAR):
        if not source_file.is_file():
            raise FileNotFoundError(
                f"Required file does not exist: {source_file}"
            )

    hadoop = require_command("hadoop")
    hdfs = require_command("hdfs")

    if not args.input.startswith("/"):
        raise ValueError("HDFS input must be an absolute HDFS path.")

    if not args.output.startswith("/"):
        raise ValueError("HDFS output must be an absolute HDFS path.")

    if args.input.rstrip("/") == args.output.rstrip("/"):
        raise ValueError("Input and output paths must be different.")

    print(f"Mapper:        {MAPPER}")
    print(f"Reducer:       {REDUCER}")
    print(f"Streaming JAR: {STREAMING_JAR}")
    print(f"HDFS input:    {args.input}")
    print(f"HDFS output:   {args.output}")

    # Confirm that HDFS is reachable before checking individual paths.
    run_check(
        [hdfs, "dfs", "-ls", "/"],
        "HDFS connectivity check",
    )

    input_check = subprocess.run(
        [hdfs, "dfs", "-test", "-e", args.input],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )

    if input_check.returncode != 0:
        raise RuntimeError(
            f"HDFS input does not exist or cannot be accessed: {args.input}"
        )

    output_check = subprocess.run(
        [hdfs, "dfs", "-test", "-e", args.output],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )

    if output_check.returncode == 0:
        raise RuntimeError(
            f"Output already exists: {args.output}\n"
            "Choose a new output path. Existing results will not be deleted."
        )

    return hadoop, hdfs


def build_command(hadoop: str, args: argparse.Namespace) -> list[str]:
    return [
        hadoop,
        "jar",
        str(STREAMING_JAR),
        "-files",
        f"{MAPPER},{REDUCER}",
        "-mapper",
        "python3 mapper.py",
        "-reducer",
        "python3 reducer.py",
        "-input",
        args.input,
        "-output",
        args.output,
    ]


def submit(command: list[str], log_path: Path) -> None:
    print("\n========== SUBMITTING HADOOP JOB ==========")
    print(f"Log file: {log_path}")
    print()

    with log_path.open("w", encoding="utf-8") as log_file:
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )

        assert process.stdout is not None

        for line in process.stdout:
            print(line, end="")
            log_file.write(line)
            log_file.flush()

        return_code = process.wait()

    if return_code != 0:
        raise RuntimeError(
            f"Hadoop Streaming failed with exit code {return_code}. "
            f"Inspect the log: {log_path}"
        )


def verify_output(hdfs: str, output: str) -> None:
    success_marker = f"{output.rstrip('/')}/_SUCCESS"

    result = subprocess.run(
        [hdfs, "dfs", "-test", "-e", success_marker],
        check=False,
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Hadoop output exists but _SUCCESS is missing: {output}"
        )


def main() -> int:
    args = parse_args()

    try:
        hadoop, hdfs = validate(args)
        command = build_command(hadoop, args)

        if args.dry_run:
            print("\n========== DRY RUN ==========")
            print(subprocess.list2cmdline(command))
            print("\nValidation passed. No Hadoop job was submitted.")
            return 0

        args.log_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_path = args.log_dir / f"vle_quality_{timestamp}.log"

        submit(command, log_path)
        verify_output(hdfs, args.output)

        print("\n========== JOB SUCCESS ==========")
        print(f"HDFS output: {args.output}")
        print(f"Execution log: {log_path}")

        return 0

    except (RuntimeError, FileNotFoundError, ValueError, OSError) as error:
        print(f"\nERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
