"""Recompute scores, denominators and evidence checks. No case program or external model is invoked."""

import argparse
from pathlib import Path
import subprocess
import os
import sys
import json

ROOT = Path(__file__).resolve().parent
EX = ROOT.parent


def verify(args):
    def run(script, *extra, canonical=None):
        print(f"Checking {script} {' '.join(str(s)for s in extra if not isinstance(s,Path))}", flush=True)
        proc = subprocess.run(
            [sys.executable, "-B", str(ROOT / script), *extra],
            cwd=EX,
            stdout=subprocess.PIPE,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            check=True,
        )
        if canonical and proc.stdout != (ROOT / canonical).read_bytes():
            raise ValueError(f"inconsistent {canonical}")

    if args.deep and not args.private:
        raise ValueError("deep validation requires access to the private archive")
    if args.private and (args.methods is None or args.tool is None):
        raise ValueError("supply the local method workspace and the verified lexical inspector")
    supplied = ["--methods", args.methods.resolve()] if args.methods else []
    extra = ["--private"] if args.private else []
    detail = ["--deep"] if args.deep else []
    run("fr_tests.py")
    run("suite_tests.py")
    run("reader_tests.py")
    run("test_fr7.py")
    run("release_check.py", "--release", "fr-7")
    run("score.py", "suite", canonical="../../realworld/P5.137/suite.json")
    run("release_data.py")
    run("explorer.py")
    run("P5.89/reader.py", "verify")
    for n, stage in enumerate((80, 81, 82, 83, 85, 88), 1):
        run("score.py", "suite", "--release", f"fr-{n}", canonical=f"P5.{stage}/suite.json")
    run("compile_score.py", "suite", canonical="P5.87/compile.json")
    run("population.py", *supplied)
    run("historical.py", *extra, *detail)
    run("controls.py", *(["--tool", args.tool.resolve()] if args.private else []))
    run("calibration.py")
    if args.private:
        run("method_bridge.py", *supplied)
    for phase in (77, 78):
        run("cohort.py", str(phase), *extra)
    run("partition.py", *detail)
    run("freeze.py", *extra)
    if args.private:
        run("goal_identity.py")
        run("check_suite.py")
        for phase in (81, 82, 83):
            run("expand.py", str(phase))
        run("scope84.py", *detail)
        run("maintenance_check.py")
        run("static_contracts.py")
        run("compile_check.py")
        run("summary_matrix.py")
        run("interface_run.py", *supplied)
        run("handoff_check.py", *supplied)
        for n in range(1, 7):
            run("release_check.py", "--release", f"fr-{n}")
    print(
        json.dumps(
            dict(
                private=args.private,
                deep=args.deep,
                validated=True,
                runtime=119,
                legacy_fr6_runtime=110,
                compile_separate=4,
                model_trials=0,
            )
        )
    )


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--methods", type=Path)
    args.add_argument("--tool", type=Path)
    args.add_argument("--private", action="store_true")
    args.add_argument("--deep", action="store_true")
    verify(args.parse_args())
