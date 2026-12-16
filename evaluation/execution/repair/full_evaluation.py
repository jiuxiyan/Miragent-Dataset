"""Verify fr-6 in its entirety. Never manufacture process records from an archival status summary."""

from population import *
from calibration import visibility, endpoints
from candidate_suite import verify_expanded
from summary_matrix import build as verify_early, REPORTED
import fr_core as fr
import score as sc
import compile_score as cs
import method_bridge as mb
import semantic as sem
import fr_tests


def registry():
    out = {}
    for name, d in [("base", sc.goal_map()), *((n, sc.expanded_map(n)) for n in sorted(sc.EXPANSIONS))]:
        require(not set(out) & set(d), "duplicate test identity")
        out.update(d)
    return out


def coverage(tasks):
    rules = registry()
    refs = {q["binding"] for t in tasks for q in t["requirements"] if q["kind"] == "target"}
    require(refs == set(rules), "incomplete registry")
    early = keyed(get(88, "early.csv"))
    prior = keyed(get(85, "checked.csv"))
    cases = []
    visible = defaultdict(set)
    heldout = {}
    for t in tasks:
        i = t["a_id"]
        meta = visibility()[i]
        identities = []
        for q in t["requirements"]:
            if q["kind"] != "target":
                continue
            v = rules[q["binding"]]
            sc.target_match(t, q, v)
            require(
                v["slot"].endswith("/" + v["profile"])
                and fr.valid(v["client"])
                and fr.valid(v["selector"]),
                "incomplete binding",
            )
            identities.append(v)
            visible[v["client"]].add(i)
        old = endpoints()[i, "old"]
        cfg = sem.config(old["revision"])[i]
        arm = sem.verify_arm(i, "old", old["revision"], cfg)
        require(
            cfg["client"] not in heldout
            and sc.semantic_match(
                t, arm, controlled(sem.BASE / "runs" / old["revision"] / i / "old" / "run.stdout")
            ),
            "changed private behavior",
        )
        heldout[cfg["client"]] = i
        if i in early:
            row = early[i]
            require(
                row["contract"] == t["id"]
                and int(row["reported_target_configurations"]) == len(identities)
                and int(row["old_raw_runtime_receipts"]) == 0,
                "incorrect early claims",
            )
            level = "archived_summary"
            source = "reported_failure"
            comparison = "reported_mixed" if int(row["reported_nonzero_reference"]) else "reported_zero"
            caveat = "summary_without_process_logs"
            note = "two_profiles_by_name"
        else:
            row = prior[i]
            level = row["calibration"]
            source = row["original"]
            comparison = row["reference"]
            caveat = row["caveat"]
            note = row["note"]
            require(
                row["task"] == t["id"] and int(row["target_checks"]) == len(identities),
                "changed legacy denominator",
            )
        cases.append(
            dict(
                a_id=i,
                group=t["group"],
                calibration=level,
                original=source,
                reference=comparison,
                target_checks=len(identities),
                goals=len({q["slot"].split("/")[0] for q in identities}),
                clients=len({q["client"] for q in identities}),
                private_test=meta["control"],
                previous_behavior_difference=flag(meta["prior_variance"]),
                caveat=caveat,
                note=note,
                contract=t["id"],
                private_rule_digest=fr.mark(sorted(identities, key=lambda q: q["binding"])),
            )
        )
    require(
        all(len(x) == 1 for x in visible.values())
        and not set(heldout) & set(visible)
        and len(heldout) == len(RUNTIME)
        and not set(heldout) & {q["client"] for q in cs.registry().values()},
        "shared retained evaluation or private test",
    )
    return cases, len(visible)


def partition(cases):
    groups = defaultdict(list)
    all_tasks = keyed(cases)
    for i in sorted(RUNTIME | SCORES):
        groups[TASKS[i]["isolation_group"]].append(i)
    for k in ("source_sha256", "reference_sha256"):
        joined = defaultdict(set)
        for i in RUNTIME | SCORES:
            joined[TASKS[i][k]].add(TASKS[i]["isolation_group"])
        require(all(len(s) == 1 for s in joined.values()), "identical release split across groups")
    return [
        dict(
            group=k,
            members=" ".join(v),
            runtime=sum(i in all_tasks for i in v),
            compile=sum(i in SCORES for i in v),
            same_release=len({TASKS[i]["source_sha256"] for i in v}) < len(v),
        )
        for k, v in sorted(groups.items())
    ]


def verify_all(create=False):
    os.umask(0o077)
    tasks = sc.suite("fr-6")
    require(
        set(keyed(tasks)) == RUNTIME and set(REPORTED) == RUNTIME - set(keyed(sc.suite("fr-5"))),
        "runtime population drift",
    )
    old = verify_expanded()
    matrix = verify_early()
    cases, clients = coverage(tasks)
    groups = partition(cases)
    counts = Counter(q["calibration"] for q in cases)
    require(
        counts
        == {
            "paired": old["paired"],
            "original_only": old["without_paired_positive"],
            "archived_summary": matrix["cases"],
        },
        "calibration split changed",
    )
    pin = sc.RELEASES["fr-6"][1]
    doc = dict(schema=fr.SCHEMA, suite=pin, run=fr_tests.TEST_RUN, submissions=[])
    none = sc.score(tasks, doc)
    require(
        all(none[k] is None for k in ("rate", "group_macro_rate"))
        and not none["fixed"]
        and not none["failed"]
        and none["unresolved"] == sorted(RUNTIME)
        and set(none["by_calibration"]) == set(counts),
        "missing execution must be unresolved",
    )
    for kind, n in counts.items():
        part = none["by_calibration"][kind]
        require(
            part["denominator"] == n and len(part["unresolved"]) == n and part["rate"] is None,
            "missing observations cannot count as scores",
        )
    interfaces = get(88, "interfaces.csv")
    require(
        len(interfaces) == 3
        and all(
            all(
                int(q[k]) == len(tasks)
                for k in (
                    "tasks",
                    "matching_trees",
                    "matching_serialized_bindings",
                    "missing_evaluator_unresolved",
                    "requests",
                )
            )
            and int(q["method_trials"]) == 0
            for q in interfaces
        ),
        "incomplete interface validation",
    )
    summary = dict(
        release="fr-6",
        suite=pin,
        population=len(IDS),
        tasks=len(tasks),
        groups=none["group_count"],
        calibration=dict(counts),
        target_inputs=clients,
        goals=sum(r["goals"] for r in cases),
        target_configurations=sum(r["target_checks"] for r in cases),
        semantic_controls=len(cases),
        private_types=dict(Counter(r["private_test"] for r in cases)),
        historical_behavior_differences=sum(r["previous_behavior_difference"] for r in cases),
        runtime_and_compile_groups=len(groups),
        separate_compilation=len(SCORES),
        missing=sorted(HELD),
        method_trials=0,
        rate=None,
        requires_controlled_evaluator=True,
    )
    require(sum((len(tasks), len(SCORES), len(HELD))) == len(IDS), "population discrepancy")
    publish(
        88,
        {
            "suite.json": encoded(dict(schema=fr.SCHEMA, suite=pin, tasks=tasks)),
            "checked.csv": table(cases),
            "groups.csv": table(groups),
            "summary.json": encoded(summary),
        },
        create,
    )
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create", action="store_true")
    print(verify_all(p.parse_args().create))
