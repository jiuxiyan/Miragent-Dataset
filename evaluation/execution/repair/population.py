"""The FR denominator is independent of v1.0 normal behavior admission."""

from pathlib import Path
import argparse, csv, io, json, re, sys, os
from collections import Counter, defaultdict

HERE = Path(__file__).resolve().parent
EX = HERE.parent
RW = EX / "realworld"
sys.path.insert(0, str(RW))
from source_records import (
    load,
    table,
    compare,
    encoded,
    keyed,
    sha,
    fingerprint,
    require,
    flag,
    blob,
    original,
    original_bytes,
    STORE,
    TASKS,
    PRIOR,
    REGISTER,
    MAC,
    EMPTY,
    SCORES,
    IDS,
    BASE,
    serialize,
    view,
    ENV,
    PRIVATE,
    SIDES,
)
import dataset as data

SEALED = STORE / "repair-evaluation"
ROWS, STAMP, V1 = data.open_release()
DATA = keyed(ROWS)
RUNTIME = {r["a_id"] for r in ROWS if r["track"] == "runtime"}
HELD = set(IDS) - set(DATA)
SCOPE = "miragent-repair-fr-1"
BASE_GIT = "8ff7a58379acebb750ab9feda2870b197c973b2f"
RAW = {v["a_id"]: v for v in map(json.loads, (EX.parent / "data/cases.jsonl").read_bytes().splitlines())}
PREVIOUS = load(EX / "bulk/v1-candidate.4/scenarios.csv")


def dest(n):
    return HERE / f"P5.{n}"


def get(n, name):
    return load(dest(n) / name)


def publish(n, files, create):
    require(all(Path(k).name == k for k in files), "invalid name")
    compare({dest(n) / k: v for k, v in files.items()}, create)


def controlled(path):
    require(path.resolve() == path and SEALED in path.parents, "outside controlled data")
    return original_bytes(path)


def source_summary():
    require(
        STAMP == "5bd0641f235f9a6d68940559671e57e768d5379b1d220a9d02309a7197e7bc7d"
        and set(DATA) == RUNTIME | SCORES
        and len(RUNTIME) == 110
        and len(SCORES) == 4
        and len(HELD) == 6
        and set(RAW) == set(IDS) == set(REGISTER),
        "different population",
    )
    q = []
    for i in sorted(IDS):
        r = DATA.get(i)
        t = TASKS[i]
        require(
            RAW[i]["case_id"] == REGISTER[i]["case_id"] == t["case_id"]
            and RAW[i]["source_sha256"] == t["source_sha256"]
            and RAW[i]["track"] == t["track"],
            "wrong identity",
        )
        registered = [e for e in PREVIOUS if e["a_id"] == i and e["role"] in ("target", "compile_target")]
        has4 = bool(r and all(r["materials"][k] for k in data.BASIS[:4]))
        if r:
            require(
                r["internal_technical"] == (i in SCORES)
                and len(registered) == r["registered_targets"]
                and r["model_release"] == "withheld"
                and not r["independent_approval"],
                "drift",
            )
        queue = (
            "first"
            if i in RUNTIME and has4
            else "remaining" if i in RUNTIME else "compile" if i in SCORES else "missing"
        )
        q.append(
            dict(
                a_id=i,
                track=t["track"],
                isolation_group=t["isolation_group"],
                pool=queue,
                origin=r is not None,
                four_roles=has4,
                registered_targets=len(registered),
                complete_review=bool(r and r["review_files"]),
                pending_behavior=bool(r and r["normal"]["behavior_review"]),
                technical_compile=i in SCORES,
                source_fingerprint=r["frozen_sha256"] if r else "",
                normal_FR_credit=0,
            )
        )
    q.sort(
        key=lambda x: (
            ["first", "remaining", "compile", "missing"].index(x["pool"]),
            not x["complete_review"],
            not x["registered_targets"],
            x["pending_behavior"],
            x["a_id"],
        )
    )
    info = dict(
        scope=SCOPE,
        parent=BASE_GIT,
        source=STAMP,
        population=len(q),
        runtime=len(RUNTIME),
        queue=dict(Counter(x["pool"] for x in q)),
        runtime_with_registered_target=sum(
            bool(x["registered_targets"]) and x["a_id"] in RUNTIME for x in q
        ),
        runtime_targets=sum(x["registered_targets"] for x in q if x["a_id"] in RUNTIME),
        review_complete=sum(x["complete_review"] and x["a_id"] in RUNTIME for x in q),
        usage_signature_required_for_internal_FR=False,
        carryover_from_normal=0,
        provisional_compile_technical=len(SCORES),
        method_FR=None,
    )
    require(
        info["queue"] == {"first": 52, "remaining": 58, "compile": 4, "missing": 6}, "incorrect partition"
    )
    return {"queue.csv": table(q), "baseline.json": encoded(info)}


def runtime_ids():
    ids = [r["a_id"] for r in get(73, "queue.csv") if r["pool"] in ("first", "remaining")]
    require(set(ids) == RUNTIME and len(ids) == len(RUNTIME), "lost original")
    return ids


def methods(folder):
    import ast

    inputs = [
        folder / "halurust/models.py",
        folder / "Miragent-main/artifact/miragent/models.py",
        folder / "Miragent-artifact-anonymous/miragent/models.py",
    ]
    rows = []
    for label, p in zip(("workspace", "paper", "artifact"), inputs):
        raw = original_bytes(p)
        tree = ast.parse(raw)
        classes = {v.name: v for v in tree.body if isinstance(v, ast.ClassDef)}
        signatures = {
            k: [v.target.id for v in classes[k].body if isinstance(v, ast.AnnAssign)]
            for k in ("FixHistory", "FixAttempt", "MiriReport")
        }
        (final,) = [v for v in classes["FixHistory"].body if getattr(v, "name", "") == "final_code"]
        require(
            set(("attempts", "original_code", "original_report")) <= set(signatures["FixHistory"])
            and {"fixed_code", "status", "miri_report"} <= set(signatures["FixAttempt"])
            and "passed" in signatures["MiriReport"],
            "interface drift",
        )
        expr = ast.dump(ast.Module(body=final.body, type_ignores=[]))
        expected = ast.dump(
            ast.parse(
                "for a in reversed(self.attempts):\n    if a.status == FixStatus.MIRI_PASSED:\n        return a.fixed_code\nreturn None"
            )
        )
        require(expr == expected, "changed candidate selection")
        rows.append(
            dict(
                interface=label,
                model_digest=sha(raw),
                selection="last_miri_passed",
                selected_field="fixed_code",
                requires_independent_semantic_result=True,
            )
        )
    protocol = original_bytes(folder / "Miragent-ISSTA/paper/sections/evaluation.tex")
    require(
        b"passes both the original Miri-triggering test and the held-out semantic consistency tests"
        in protocol,
        "check paper definition",
    )
    return dict(
        methods=rows,
        definition=sha(protocol),
        source="existing paper and local implementations",
        method_execution=False,
        method_success_is_FR=False,
    )


def verify(private=False, create=False, folder=None):
    require(not create or private, "private references required")
    f = source_summary()
    cfg = methods(folder) if private else get(73, "method.json")
    require(
        [v["interface"] for v in cfg["methods"]] == ["workspace", "paper", "artifact"]
        and all(
            v["selection"] == "last_miri_passed" and v["requires_independent_semantic_result"]
            for v in cfg["methods"]
        )
        and not cfg["method_success_is_FR"],
        "wrong metric",
    )
    f["method.json"] = encoded(cfg)
    publish(73, f, create)
    return get(73, "baseline.json")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--methods", type=Path)
    p.add_argument("--create", action="store_true")
    a = p.parse_args()
    print(verify(bool(a.methods), a.create, a.methods.resolve() if a.methods else None))
