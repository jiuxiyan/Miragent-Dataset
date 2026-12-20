"""Keep a non-overwriting release and route every other original number to a concrete evidence family."""

from population import *
import score
from archive_index import sources


def backlog():
    remaining = [q for q in get(78, "population.csv") if q["a_id"] in RUNTIME and not q["contract"]]
    out = []
    index = sources()
    for q in remaining:
        i = q["a_id"]
        orig = original(i)
        arcs = {
            m["artifact_id"]
            for m in orig["members"]
            if "harness_entry" in m["roles"] and index[m["artifact_id"]]["category"] == "evaluator"
        }
        pair = {m["binding"] for m in orig["projects"]}
        if q["route"] in ("compile_rejection", "reference_other", "missing_process", "manifest_conflict"):
            series = "outcome"
        elif i in ("A-008", "A-016", "A-046", "A-073", "A-086"):
            series = "early"
        elif len(arcs) == 1 or i == "A-063":
            series = "individual"
        else:
            series = "collection"
        out.append(
            dict(
                a_id=i,
                family=series,
                initial=q["route"],
                evaluator_archives=len(arcs),
                endpoint_projects=set(SIDES) <= pair,
                goal_entries=DATA[i]["unique_entries"],
            )
        )
    return sorted(out, key=lambda x: (x["family"], not x["endpoint_projects"], x["a_id"]))


def snapshot(private=False, create=False):
    require(not create or private, "needs current archive evidence")
    tasks = score.suite("fr-1")
    items = backlog() if private else get(80, "pending.csv")
    require(set(keyed(items)) == RUNTIME - set(keyed(tasks)), "different population")
    pending = [dict(v, endpoint_projects=flag(v["endpoint_projects"])) for v in items]
    require(
        pending == sorted(pending, key=lambda x: (x["family"], not x["endpoint_projects"], x["a_id"])),
        "wrong next cohort",
    )
    scope = get(78, "scope.json")
    s = get(79, "summary.json")
    require(
        scope["release"] == s["release"] == score.RELEASE
        and len(tasks) == s["original_rejected"] == s["reference_accepted"] == s["tasks_verified"] == 36,
        "uncalibrated task",
    )
    frozen = dict(schema=score.fr.SCHEMA, suite=score.RELEASE, tasks=tasks)
    stats = dict(
        scope=SCOPE,
        version="fr-1",
        suite=score.RELEASE,
        calibrated=len(tasks),
        historical_target_configurations=s["target_checks"],
        with_heldout=s["semantic_checks"],
        isolation_groups=s["groups"],
        runtime_pending=len(items),
        next=dict(Counter(v["family"] for v in items)),
        runtime_target=len(RUNTIME),
        compile_separate=len(SCORES),
        no_primary=len(HELD),
        real_method_trials=0,
        rate=None,
        requires_external_evaluator=True,
        goal_map=score.GOALS,
    )
    publish(
        80,
        {"pending.csv": table(pending), "summary.json": encoded(stats), "suite.json": encoded(frozen)},
        create,
    )
    return stats


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("private", "create"):
        p.add_argument("--" + name, action="store_true")
    a = p.parse_args()
    print(snapshot(a.private, a.create))
