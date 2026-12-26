#!/usr/bin/env python3
"""Verify, export and evaluate Miragent v2. Run from a trusted checkout with python3 -IB."""

import argparse
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "evaluation"))
from combined.catalog import Dataset
from combined.common import ROOT, NAMES, check, fresh, hashes, mark, packed, parse, save
from combined import intake, scorer


def arguments():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    summary = sub.add_parser("summary", help="show the official denominator and test counts")
    verify = sub.add_parser("verify", help="check inputs, bindings, groups and folds")
    verify.add_argument(
        "--deep", action="store_true", help="also reconstruct masks and run protocol regressions"
    )
    export = sub.add_parser("export", help="write only the method-visible files")
    export.add_argument("--id", dest="ids", action="append", help="repeat for multiple tasks")
    export.add_argument("--fold", type=int, choices=range(1, 6))
    prep = sub.add_parser("prepare", help="freeze one method selection and issue wave requests")
    prep.add_argument("--method", required=True)
    prep.add_argument("--submission", type=Path, required=True)
    prep.add_argument(
        "--states", type=Path, help="JSON map of explicit abstentions and method timeouts"
    )
    measure = sub.add_parser(
        "measure", help="execute a trusted selection in an isolated evaluation environment"
    )
    measure.add_argument("--plan", type=Path, required=True)
    measure.add_argument("--pin", required=True, help="plan_pin returned by prepare")
    measure.add_argument("--runtime", type=Path, help="runtime built with the matching setup.py")
    measure.add_argument("--jobs", type=int, choices=range(1, 5), default=1)
    measure.add_argument(
        "--strict", action="store_true", help="check the historical Real-world host"
    )
    measure.add_argument("--targets", type=Path, help="pinned Real-world external target bundle")
    measure.add_argument("--targets-pin", help="trusted SHA-256 of targets.json")
    replay = sub.add_parser(
        "score", help="verify a receipt and recompute scores without building or running Rust"
    )
    replay.add_argument("--run", type=Path, required=True)
    replay.add_argument("--pin", required=True, help="receipt_pin returned by measure")
    for p in (measure, replay):
        p.add_argument("--full", action="store_true", help="also print every task result")
    for p in (summary, verify, export, prep):
        p.add_argument("--dataset", choices=tuple(NAMES), required=p in (prep, export))
    for p in (summary, export, prep):
        p.add_argument("--original-only", action="store_true", help="use the original ID subset")
    for p in (export, prep, measure):
        p.add_argument("--out", type=Path, required=True, help="new directory outside the checkout")
    return cli.parse_args()


def verify(ds, deep):
    result = Dataset(ds).verify(deep)
    if deep:
        for key, path, args in [
            ("parent", "dataset.py", ["--deep"]),
            ("runner", "runner/run.py", []),
        ]:
            cmd = [sys.executable, "-IB", ROOT / "evaluation" / ds / path, "verify", *args]
            out = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, check=True)
            result[key] = parse(out.stdout)
    return result


def main():
    check(
        sys.flags.isolated and sys.flags.dont_write_bytecode and __debug__, "run with python3 -IB"
    )
    os.umask(0o077)
    a = arguments()
    if a.action == "verify":
        return {ds: verify(ds, a.deep) for ds in ([a.dataset] if a.dataset else NAMES)}
    if a.action == "summary":
        result = {}
        for ds in [a.dataset] if a.dataset else NAMES:
            data = Dataset(ds, a.original_only)
            result[ds] = dict(
                data.summary,
                release=data.release,
                taskset=data.taskset,
                original_only=data.original_only,
            )
        return result
    if a.action == "export":
        data = Dataset(a.dataset, a.original_only)
        ids = data.choose(a.ids, a.fold)
        out = fresh(a.out)
        inventory = {}
        for k, b in data.enumerate(ids):
            inventory[k] = save(out / k, b)
        check(hashes(out) == inventory, "export changed")
        return dict(
            dataset=data.ds,
            release=data.release,
            tasks=len(ids),
            files=len(inventory),
            tree=mark(inventory),
            denominator=len(data.ids),
        )
    if a.action == "prepare":
        return intake.prepare(
            Dataset(a.dataset, a.original_only), a.method, a.submission, a.states, a.out
        )
    result = scorer.measure(a) if a.action == "measure" else scorer.score(a.run, a.pin)
    if not a.full:
        result.pop("results")
    return result


if __name__ == "__main__":
    try:
        sys.stdout.buffer.write(packed(main()))
    except (OSError, KeyError, ValueError, TypeError, subprocess.CalledProcessError) as exc:
        sys.exit("Miragent: " + str(exc))
