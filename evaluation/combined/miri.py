"""Run the unchanged Miri evaluator on one wave, then check its offline verdicts."""

import subprocess
import sys

from .common import ROOT, check, by, load, parse, sha, read, write

EVAL = ROOT / "evaluation/miri"
RUNNER = EVAL / "runner/run.py"


def command(*args):
    result = subprocess.run(
        [sys.executable, "-IB", RUNNER, *args],
        check=True,
        cwd=ROOT,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
    )
    return parse(result.stdout)


def history(data, doc, wave, group, edits):
    selected = []
    for i, t in sorted(group.items()):
        text = edits[t][data.rows[t]["entry"]].decode("utf-8")
        selected.append(
            dict(
                id=i,
                state="delivered",
                source=text,
                selection=dict(policy="frozen-selection", binding=wave["run"]),
            )
        )
    return dict(
        schema="miragent-miri-407-histories/1",
        suite=load(EVAL / "suite.json")["suite"],
        run=wave["run"],
        method=dict(version=doc["method"], policy="frozen-selection"),
        submissions=selected,
    )


def measure(plan, block, runtime, jobs):
    write(block / "history.json", plan)
    summary = command(
        "measure",
        "--runtime",
        runtime,
        "--jobs",
        str(jobs),
        "--histories",
        block / "history.json",
        "--out",
        block / "result",
    )
    check(
        summary["run"] == plan["run"]
        and summary["release"] == plan["suite"]
        and summary["measured"] == len(plan["submissions"]),
        "Miri wave coverage",
    )
    return summary["pin"]


def rescore(plan, block, pin):
    path = block / "result"
    check(
        load(block / "history.json") == plan and sha(read(path / "store/manifest.json")) == pin,
        "selection or store mismatch",
    )
    report = command("score", "--histories", block / "history.json", "--run", path, "--pin", pin)
    check(report == load(path / "score.json") and report["run"] == plan["run"], "changed score")
    results = by(report["results"], "id")
    sources = {r["id"]: sha(r["source"].encode()) for r in plan["submissions"]}
    check(load(path / "audit.json")["candidates"] == sources, "Miri source identities")
    mapped = {}
    for i in sources:
        row = results[i]
        check(row["submission"] == "delivered" and row["trial"], "unmeasured task")
        mapped[i] = {k: row[k] for k in ("status", "outcome", "trial")}
    return mapped
