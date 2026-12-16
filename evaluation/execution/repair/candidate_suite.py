"""Freeze and re-verify the combined candidate evaluation, without assigning a reference success by default."""

from population import *
from calibration import visibility, registered
from check_suite import validate_suite
from fr_tests import TEST_RUN
import fr_core as fr
import score as sc


def all_verified():
    earlier = sc.suite("fr-1")
    extra = {**get(77, "added.json"), **get(78, "added.json")}
    witnesses = {t["a_id"]: extra.get(t["a_id"]) or registered(t["a_id"]) for t in earlier}
    checks = validate_suite(earlier, witnesses, sc.goal_map())
    require(table(checks) == (dest(79) / "cases.csv").read_bytes(), "initial checks changed")
    for phase in [81, 82, 83, 84]:
        require(get(phase, "summary.json")["goal_map"] == sc.EXPANSIONS[phase], "identity drift")
        docs = validate_suite(
            get(phase, "contracts.json"),
            get(phase, "goals.json"),
            sc.expanded_map(phase),
            paired=phase != 84,
        )
        if phase != 84:
            require(
                table(docs) == (dest(phase) / "checked.csv").read_bytes(), "calibrated roll-up changed"
            )
        checks.extend(docs)
    return keyed(checks)


def verify_expanded(create=False):
    os.umask(0o077)
    label = "fr-5"
    stage, pin = sc.RELEASES[label]
    target = sc.suite(label)
    ids = keyed(target)
    paired = keyed(sc.suite("fr-4"))
    other = keyed(get(84, "contracts.json"))
    require(not set(paired) & set(other) and ids == {**paired, **other}, "population drift")
    require(RUNTIME - set(ids) == set(get(84, "summary.json")["missing"]), "unknown backlog")
    data = all_verified()
    issues = keyed(get(84, "cases.csv"))
    require(set(data) == set(ids), "lost results")
    checks = []
    for i, t in sorted(ids.items()):
        q = data[i]
        require(
            q["original"] == "failed_target"
            and q["reference"] == ("pass" if i in paired else "no_positive_control")
            and q["selected_without_evidence"] == "unresolved"
            and q["target_checks"] == len(t["requirements"]) - 1
            and t["id"] == q["task"]
            and q["group"] == t["group"],
            "evaluation control mismatch",
        )
        checks.append(
            dict(
                **q,
                calibration="paired" if i in paired else "original_only",
                caveat=issues.get(i, {}).get("reference_issue", ""),
                note=issues.get(i, {}).get("annotation", ""),
                prior_variance=flag(visibility()[i]["prior_variance"]),
                method_evidence=False,
            )
        )
    envelope = dict(schema=fr.SCHEMA, suite=pin, run=TEST_RUN, submissions=[])
    report = sc.score(target, envelope)
    parts = report["by_calibration"]
    require(
        report["unresolved"] == sorted(ids)
        and report["rate"] is report["group_macro_rate"] is None
        and report["group_count"] == len({v["group"] for v in target})
        and report["denominator"] == len(ids)
        and report["fixed"] == report["failed"] == 0,
        "incorrect empty result",
    )
    for k, subset in [("paired", paired), ("original_only", other)]:
        d = parts[k]
        require(
            d["denominator"] == len(subset) and d["rate"] is None and d["unresolved"] == sorted(subset),
            "calibration comparison changed",
        )
    first = dict(schema=fr.SCHEMA, suite=pin, tasks=target)
    summary = dict(
        release=label,
        suite=pin,
        runtime=len(RUNTIME),
        tasks=len(ids),
        paired=len(paired),
        without_paired_positive=len(other),
        groups=report["group_count"],
        original_rejected=len(data),
        reference_success_verified=len(paired),
        goals=sum(q["goal_count"] for q in checks),
        target_configurations=sum(q["target_checks"] for q in checks),
        heldout=len(ids),
        private_tests=dict(Counter(q["private_test"] for q in checks)),
        prior_variance=sum(q["prior_variance"] for q in checks),
        remaining=sorted(RUNTIME - set(ids)),
        missing_entry=sorted(HELD),
        compile_separate=sorted(SCORES),
        method_trials=0,
        rate=None,
        computed_only_from_complete_trials=True,
        requires_controlled_evaluator=True,
    )
    require(
        len(ids) + len(summary["remaining"]) + len(HELD) + len(SCORES) == len(IDS), "population total"
    )
    publish(
        stage,
        {"summary.json": encoded(summary), "checked.csv": table(checks), "suite.json": encoded(first)},
        create,
    )
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create", action="store_true")
    print(verify_expanded(p.parse_args().create))
