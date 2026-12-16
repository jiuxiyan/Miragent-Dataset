"""Evaluate both historical releases as controls. No control can be counted as a method trial."""

from population import *
from source_records import PINS
import fr_core as fr
from functools import lru_cache


@lru_cache(None)
def visibility():
    return keyed(get(75, "cases.csv"), ids=RUNTIME)


@lru_cache(None)
def endpoints():
    rows = get(75, "receipts.csv")
    p = {(q["a_id"], q["side"]): q for q in rows if flag(q["selected"])}
    require(len(p) == 220, "incomplete regression evidence")
    return p


@lru_cache(None)
def history():
    return keyed(get(74, "cases.csv"), ids=RUNTIME)


def registered(i):
    from historical import goals

    return [q for q in goals() if q["a_id"] == i]


def task(i, items):
    exposure = visibility()[i]
    require(i in RUNTIME and items and all(q["a_id"] == i for q in items), "different population")
    req = []
    for g in items:
        scopes = g["configurations"].split()
        require(
            scopes and g["old_records"] >= len(scopes) and not g["missing_process"],
            "missing failure evidence",
        )
        for s in scopes:
            req.append(
                dict(slot=g["goal"] + "/" + s, kind="target", binding=fr.mark(["original_goal", g, s]))
            )
    req.append(
        dict(
            slot="heldout",
            kind="semantic",
            binding=fr.mark(
                [
                    "behavior",
                    i,
                    exposure["semantic"],
                    endpoints()[i, "old"]["environment"],
                    endpoints()[i, "old"]["profile"],
                    endpoints()[i, "old"]["lock"],
                ]
            ),
        )
    )
    contract = fr.seal(
        dict(
            schema=fr.SCHEMA,
            a_id=i,
            group=TASKS[i]["isolation_group"],
            old=PINS[i, "old"]["source_tree"],
            reference=PINS[i, "reference"]["source_tree"],
            input=exposure["route"],
            requirements=req,
        )
    )
    fr.validate(contract)
    return contract


REF = {
    "normal": "pass",
    "compile_rejection": "build_rejected",
    "defined_abort": "program_abort",
    "diagnostic_unresolved": "unresolved",
    "runtime_ub": "miri_error",
}


def control(t, items, side):
    i = t["a_id"]
    require(side in SIDES and t == task(i, items), "invalid arm")
    lookup = keyed(items, "goal")
    hidden = endpoints()[i, side]
    require(
        hidden["source_tree"] == t[side]
        and hidden["archive"] == PINS[i, side]["archive_sha256"]
        and visibility()[i][side + "_receipt"] == hidden["receipt"],
        "mixed input",
    )
    role = "original" if side == "old" else "reference"
    run = fr.mark(["calibration", SCOPE, t["id"]])
    trial = fr.trial(t, role, run, t[side], fr.mark([role, hidden["archive"]]))
    obs = []
    for q in t["requirements"]:
        if q["kind"] == "semantic":
            verdict = "pass" if hidden["outcome"] == "match" else "behavior_changed"
            proof = hidden["receipt"]
        else:
            goal, profile = q["slot"].rsplit("/", 1)
            g = lookup[goal]
            require(profile in g["configurations"].split(), "wrong profile")
            verdict = (
                ("program_abort" if profile in g.get("old_panic_profiles", []) else "miri_error")
                if side == "old"
                else REF[g["reference"]]
            )
            proof = fr.mark(
                dict(
                    summary=g["receipt"], goal=goal, configuration=profile, endpoint=side, source=t[side]
                )
            )
        obs.append(fr.observation(t, trial, q, verdict, proof))
    return trial, obs


def compare_pair(i, items):
    t = task(i, items)
    marks = []
    for s in SIDES:
        v, rows = control(t, items, s)
        marks.append(fr.decide(t, v, rows))
    old, ref = marks
    expected = (
        None
        if any(q["reference"] == "diagnostic_unresolved" for q in items)
        else all(q["reference"] == "normal" for q in items)
    )
    require(
        old["outcome"] == "failed_target" and old["credit"] is False and ref["credit"] is expected,
        "wrong calibration",
    )
    meta = dict(
        a_id=i,
        contract=t["id"],
        targets=len(items),
        target_profiles=len(t["requirements"]) - 1,
        original=old["outcome"],
        reference=ref["outcome"],
        evidence=fr.mark(marks),
        calibrated=old["credit"] is False and ref["credit"] is True,
    )
    return t, meta


def pilot():
    i = "A-062"
    items = registered(i)
    t, r = compare_pair(i, items)
    require(
        r["calibrated"]
        and r["target_profiles"] == 4
        and len(items) == 2
        and all(q["old_records"] == q["reference_records"] == 4 for q in items),
        "missing historical controls",
    )
    v, obs = control(t, items, "reference")
    _, baseline = control(t, items, "old")
    trials = {}

    def exercise(name, rows):
        try:
            trials[name] = fr.decide(t, v, rows)["outcome"]
        except ValueError:
            trials[name] = "rejected"

    # Fault injection is restricted to in-memory adjudication records. Never export them as executions.
    exercise("missing_goal", obs[1:])
    exercise("missing_hidden", obs[:-1])
    exercise("borrow_old_evidence", [baseline[0], *obs[1:]])
    exercise("duplicate", [*obs, obs[-1]])
    exercise("foreign_slot", [dict(obs[0], slot="other"), *obs[1:]])
    exercise("semantic_regression", [*obs[:-1], dict(obs[-1], verdict="behavior_changed")])
    exercise("infrastructure", [dict(obs[0], verdict="infra_error"), *obs[1:]])
    exercise("wrong_subject", [dict(obs[0], source=t["old"]), *obs[1:]])
    exercise("compile_rejection", [dict(obs[0], verdict="build_rejected"), *obs[1:]])
    require(
        trials
        == dict(
            missing_goal="unresolved",
            missing_hidden="unresolved",
            borrow_old_evidence="rejected",
            duplicate="rejected",
            foreign_slot="rejected",
            semantic_regression="failed_semantic",
            infrastructure="unresolved",
            wrong_subject="rejected",
            compile_rejection="failed_target",
        ),
        "incorrect safeguards",
    )
    return {"task.json": encoded(t), "controls.json": encoded(r), "logic_tests.json": encoded(trials)}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create", action="store_true")
    a = p.parse_args()
    publish(76, pilot(), a.create)
    print(get(76, "controls.json"))
