"""Run the offline workflow, optionally regenerating all raw predictions."""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def call(*args):
    print("Running", *args, flush=True)
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--full",
        action="store_true",
        help="Replace released CSVs and timings by new runs on this computer",
    )
    args = ap.parse_args()
    call("-m", "unittest", "discover", "-s", "tests", "-v")
    call("src/prepare_data.py")
    call("src/prepare_extension.py")
    if args.full:
        call("src/run_suite.py", "dev")
        call("src/run_suite.py", "test")
        call("src/sweep.py")
        call("src/extension.py")
        call("src/svg_audit.py")
    else:
        call("src/sweep.py", "--plot-only")
    for script in (
        "analyze",
        "appendix_tables",
        "analyze_extension",
        "gate_examples",
        "calibration_sensitivity",
        "validate_artifacts",
    ):
        call("src/" + script + ".py")


if __name__ == "__main__":
    main()
