"""Prepare the exact negative controls for an explicitly separate, candidate-based evaluation."""

from original_failures import additional
from population import *
from nested_inventory import nested_inventory, UNPAIRED
from cohort import bound_source
from calibration import visibility, endpoints
from source_records import PINS
import score as sc
import fr_core as fr


def task(i, goals):
    require(i in RUNTIME and goals and all(q["a_id"] == i for q in goals), "wrong case")
    exposure = visibility()[i]
    req = []
    for g in goals:
        configs = g["configurations"].split()
        require(
            0 < len(configs) <= g["old_records"]
            and (
                not g["missing_process"]
                or (
                    i == "A-076" and g["missing_process"] == 1 and g.get("unrecorded_old_exit") in configs
                )
            ),
            "missing initial confirmation",
        )
        for c in configs:
            req.append(
                dict(
                    slot=g["goal"] + "/" + c,
                    kind="target",
                    binding=fr.mark(["original_evaluation", g, c]),
                )
            )
    e = endpoints()[i, "old"]
    req.append(
        dict(
            slot="heldout",
            kind="semantic",
            binding=fr.mark(
                ["behavior", i, exposure["semantic"], e["environment"], e["profile"], e["lock"]]
            ),
        )
    )
    obj = fr.seal(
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
    fr.validate(obj)
    return obj


def negative(t, goals):
    i = t["a_id"]
    require(t == task(i, goals), "different scope")
    lookup = keyed(goals, "goal")
    run = fr.mark(["baseline-only", t["id"]])
    v = fr.trial(t, "original", run, t["old"], fr.mark([i, t["input"], t["old"]]))
    rows = []
    for q in t["requirements"]:
        if q["kind"] == "semantic":
            e = endpoints()[i, "old"]
            require(e["source_tree"] == t["old"] and e["outcome"] == "match", "wrong held-out")
            status, proof = "pass", e["receipt"]
        else:
            name, profile = q["slot"].rsplit("/", 1)
            g = lookup[name]
            status = "program_abort" if profile in g.get("old_panic_profiles", []) else "miri_error"
            proof = fr.mark([g["receipt"], profile, v["source"], g.get("unrecorded_old_exit") == profile])
        rows.append(fr.observation(t, v, q, status, proof))
    decision = fr.decide(t, v, rows)
    require(
        decision["credit"] is False and decision["outcome"] == "failed_target",
        "old arm erroneously accepted",
    )
    return v, rows, decision


def reasons():
    result = {}
    for n in (81, 82, 83):
        for q in get(n, "cases.csv"):
            if not flag(q["selected"]):
                result[q["a_id"]] = q["state"]
    return result


def extra_note(i):
    return {
        "A-001": "original_negative_entries_only",
        "A-022": "additional_archived_project",
        "A-036": "also_requires_debug_after_old_abort",
        "A-063": "only_unweakened_default_profile",
        "A-073": "historical_project_without_lock",
        "A-076": "one_missing_historical_exit",
        "A-079": "earlier_configuration_from_wrapper_audit",
        "A-083": "use_final_repeated_matrix",
        "A-102": "all_leak_checks_retained",
    }.get(i, "")


def build(create=False, deep=False):
    calibrated = keyed(sc.suite("fr-4"))
    remaining = reasons()
    require(set(remaining) == RUNTIME - set(calibrated), "population mismatch")
    added = additional()
    require(set(added) == set(remaining) - UNPAIRED, "incomplete old observations")
    results = {}
    proof = []
    tasks = []
    controls = []
    for i, docs in sorted(added.items()):
        goals = [g for g, s in docs]
        t = task(i, goals)
        bound_source(i, t)
        markers = {g["goal"]: s for g, s in docs}
        for q in t["requirements"]:
            if q["kind"] != "target":
                continue
            name, profile = q["slot"].rsplit("/", 1)
            detail = markers[name]
            require(detail["index_role"] or i == "A-022", "unverified original test identity")
            proof.append(
                dict(
                    a_id=i, task=t["id"], slot=q["slot"], binding=q["binding"], **detail, profile=profile
                )
            )
        _, _, out = negative(t, goals)
        controls.append(
            dict(
                a_id=i,
                contract=t["id"],
                old=out["outcome"],
                proof=out["evidence"],
                old_observations=sum(g["old_records"] for g in goals),
                historical_exit_missing=sum(g["missing_process"] for g in goals),
                heldout="matched",
                positive_control_available=False,
                notes=extra_note(i),
            )
        )
        tasks.append(t)
        results[i] = goals
    registry = keyed(tasks)
    counts = Counter(m["a_id"] for m in proof)
    require(
        len(keyed(proof, "binding")) == len(proof)
        and sum(v["historical_exit_missing"] for v in controls) == 1,
        "different target scope",
    )
    rows = [
        dict(
            a_id=i,
            group=TASKS[i]["isolation_group"],
            reference_issue=state,
            old_target_verified=i in added,
            original_goals=len(results.get(i, [])),
            profiles=counts[i],
            positive_calibration=False,
            annotation=extra_note(i),
            contract=registry.get(i, {}).get("id", ""),
        )
        for i, state in sorted(remaining.items())
    ]
    nested = nested_inventory() if deep else get(84, "nested.json")
    require(
        nested["archives"] == 431
        and set(nested["scope"]) == HELD | UNPAIRED
        and all(q["kind"] == "metadata" for q in nested["findings"]),
        "additional evidence warrants review",
    )
    index = SEALED / "checks" / "batch-84.json"
    compare({index: encoded(proof)}, create and not index.exists())
    summary = dict(
        covered=len(remaining),
        prior=len(calibrated),
        prepared=len(tasks),
        missing=sorted(UNPAIRED),
        goals=sum(len(g) for g in results.values()),
        profiles=len(proof),
        goal_map=sha(encoded(proof)),
        old_observations=sum(q["old_observations"] for q in controls),
        historical_exit_missing=1,
        past_status=dict(Counter(remaining.values())),
        method_trials=0,
        rate=None,
    )
    publish(
        84,
        dict(
            zip(
                [
                    "goals.json",
                    "contracts.json",
                    "controls.csv",
                    "cases.csv",
                    "summary.json",
                    "nested.json",
                ],
                [
                    encoded(results),
                    encoded(tasks),
                    table(controls),
                    table(rows),
                    encoded(summary),
                    encoded(nested),
                ],
            )
        ),
        create,
    )
    return summary


if __name__ == "__main__":
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create", action="store_true")
    p.add_argument("--deep", action="store_true")
    args = p.parse_args()
    print(build(args.create, args.deep or args.create))
