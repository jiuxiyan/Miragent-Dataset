"""Verify concrete per-task input paths and first-party reports without inventing model trials."""

from population import *
import fr_tests
import score as sc
import fr_core as fr
import method_bridge as mb
from calibration import compare_pair, registered, visibility, endpoints, control
from semantic import BASE as HIDDEN, config, verify_arm


def validate_suite(tasks, items, goals, paired=True):
    rows = []
    for t in tasks:
        i = t["a_id"]
        for q in t["requirements"]:
            if q["kind"] == "target":
                m = goals[q["binding"]]
                sc.target_match(t, q, m)
        files = mb.boundary(t)
        name, doc = next(
            (n, f) for n, f in sorted(files.items()) if f["editable"] and f["visible"] != EMPTY
        )
        source = controlled(mb.INPUT / i / name).decode()
        j = doc["editable"][0][0] - 1
        lines = source.split("\n")
        lines[j] += " "
        after = "\n".join(lines)
        sample = dict(
            source_file=name,
            original_code=source,
            original_report=dict(passed=False),
            attempts=[dict(fixed_code=after, status="miri_passed", miri_report=dict(passed=True))],
        )
        v = mb.consume(t, fr_tests.TEST_RUN, [sample])
        tree, original = mb.package(i, [name])
        lines = original[name].split(b"\n")
        lines[j] += b" "
        tree[name] = sha(b"\n".join(lines))
        require(
            fr.mark(tree) == v["source"]
            and v["state"] == "delivered"
            and fr.decide(t, v, [])["credit"] is None,
            "failed to preserve original package",
        )
        if paired:
            require(t == compare_pair(i, items[i])[0], "wrong contract")
        else:
            from scope84 import task as original_task, negative

            require(t == original_task(i, items[i]), "wrong failing control")
        arms = {}
        for s in SIDES:
            e = endpoints()[i, s]
            hidden = config(e["revision"])[i]
            r = verify_arm(i, s, e["revision"], hidden)
            require(r["receipt"] == e["receipt"] and r["source_tree"] == t[s], "wrong held-out test")
            raw = controlled(HIDDEN / "runs" / e["revision"] / i / s / "run.stdout")
            if s == "old":
                require(sc.semantic_match(t, r, raw), "different semantic definition")
            else:
                require(sha(raw) == hidden["expected"], "reference semantic regression")
            if not paired:
                if s == "reference":
                    arms[s] = "no_positive_control"
                    continue
                actual, results, _ = negative(t, items[i])
            else:
                actual, results = control(t, items[i], s)
            decision = fr.decide(t, actual, results)
            require(decision["credit"] is (s == "reference"), "inverted original and repair")
            arms[s] = decision["outcome"]
        identities = [v for v in goals.values() if v["a_id"] == i]
        rows.append(
            dict(
                a_id=i,
                group=t["group"],
                task=t["id"],
                original=arms["old"],
                reference=arms["reference"],
                target_checks=len(identities),
                goal_count=len({v["slot"].split("/")[0] for v in identities}),
                test_inputs=len({v["client"] for v in identities}),
                selected_without_evidence="unresolved",
                private_test=visibility()[i]["control"],
                input_digest=fr.mark(sorted(identities, key=lambda r: r["binding"])),
            )
        )
    return rows


def verify(create=False):
    tasks = sc.suite("fr-1")
    proof = sc.goal_map()
    extra = {**get(77, "added.json"), **get(78, "added.json")}
    inputs = {t["a_id"]: extra.get(t["a_id"]) or registered(t["a_id"]) for t in tasks}
    checks = validate_suite(tasks, inputs, proof)
    suite = dict(
        scope=fr.SCHEMA,
        release=sc.RELEASE,
        calibrated_tasks=len(checks),
        original_rejected=sum(r["original"] == "failed_target" for r in checks),
        reference_accepted=sum(r["reference"] == "pass" for r in checks),
        target_checks=len(proof),
        target_inputs=len({q["client"] for q in proof.values()}),
        semantic_checks=len(tasks),
        groups=len({v["group"] for v in tasks}),
        checks=fr_tests.verify(),
        tasks_verified=len(checks),
        method_trials=0,
        FR=None,
    )
    publish(79, {"cases.csv": table(checks), "summary.json": encoded(suite)}, create)
    return suite


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create", action="store_true")
    print(verify(p.parse_args().create))
