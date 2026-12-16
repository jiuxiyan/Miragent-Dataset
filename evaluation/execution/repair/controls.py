"""Join hidden controls, real receipts on both archives, and editable source views by immutable identity."""

from population import *
from source_records import PINS, PREVIEWS
import semantic as sem
from functools import lru_cache


def calibrate():
    previous = {}
    allruns = []
    selection = {}
    library = {m["sha256"] for i in RUNTIME for m in original(i)["members"]}
    public = {
        r["client_sha256"]
        for f in sorted(MAC.glob("batches/*/*.csv"))
        for r in load(f)
        if r.get("role") == "public" and r.get("client_sha256")
    } | sem.PUBLIC
    for revision in sem.APPROVED:
        for i, c in sem.config(revision).items():
            raw = sem.source(i, revision, c)
            require(
                sha(raw) == c["client"]
                and sha(raw) not in library | public
                and (
                    i not in previous
                    or previous[i]["client"] == sha(raw)
                    and previous[i]["expected"] == c["expected"]
                ),
                "test overlap or change after observation",
            )
            pair = [sem.verify_arm(i, s, revision, c) for s in SIDES]
            for x in pair:
                require(
                    x["archive"] == PINS[i, x["side"]]["archive_sha256"]
                    and x["source_tree"] == PINS[i, x["side"]]["source_tree"],
                    "mixed package",
                )
            if i in selection:
                require(any(a["outcome"] != "match" for a in selection[i]), "changed after success")
            allruns.extend(pair)
            previous[i] = c
            selection[i] = pair
    require(
        set(selection) == RUNTIME
        and len({x["client"] for x in previous.values()}) == len(RUNTIME)
        and len({x["receipt"] for x in allruns}) == len(allruns),
        "missing, repeated or overlapping tests",
    )
    expected = {sem.BASE / "runs" / q["round"] / q["a_id"] / q["side"] / "result.json" for q in allruns}
    require(expected == set((sem.BASE / "runs").rglob("result.json")), "undocumented result")
    visibility = []
    for q in allruns:
        visibility.append(
            dict(
                a_id=q["a_id"],
                side=q["side"],
                revision=q["round"],
                selected=q in selection[q["a_id"]],
                outcome=q["outcome"],
                archive=q["archive"],
                environment=q["environment"],
                profile=q["profile"],
                source_tree=q["source_tree"],
                lock=q["lock"],
                manifest=q["manifest"],
                graph=q["graph"],
                receipt=q["receipt"],
            )
        )
    summary = {}
    for i in runtime_ids():
        pair = selection[i]
        require(
            [x["side"] for x in pair] == list(SIDES)
            and all(
                x["outcome"] == "match" and x["expected"] == x["observed"] and x["graph"] for x in pair
            )
            and all(
                len({q[k] for q in pair}) == 1
                for k in ["client", "contract", "expected", "environment", "profile", "round"]
            ),
            "inconsistent pair " + i,
        )
        c = previous[i]
        summary[i] = dict(
            control=c["source"],
            revision=pair[0]["round"],
            adapted=bool(c["adapter"]),
            prior_variance=bool(DATA[i]["normal"]["behavior_review"]),
            semantic=fingerprint([c, [x["receipt"] for x in pair]]),
            old_receipt=pair[0]["receipt"],
            reference_receipt=pair[1]["receipt"],
        )
    return summary, visibility


def build(tool, create=False):
    import input_views as w

    calibrations, observations = calibrate()
    inputs, redactions = w.generate(tool, create and not w.ROOT.exists())
    rows = [dict(**r, **calibrations[r["a_id"]]) for r in inputs]
    summary = dict(
        scope=SCOPE,
        pair_count=len(rows),
        endpoints=sum(q["selected"] for q in observations),
        trials=len(observations),
        observations=dict(Counter(q["outcome"] for q in observations)),
        clients=dict(Counter(q["control"] for q in rows)),
        unique_hidden_clients=len(calibrations),
        prior_variance=sum(r["prior_variance"] for r in rows),
        feature_variants=sum(r["adapted"] for r in rows),
        files=sum(q["files"] for q in rows),
        with_edits=sum(r["with_edits"] for r in rows),
        source_additions=sum(not r["previous"] for r in rows),
        isolation=dict(Counter(q["effect"] for q in redactions)),
        model_exposures=0,
        method_runs=0,
        fr=None,
    )
    return {
        "summary.json": encoded(summary),
        "cases.csv": table(rows),
        "receipts.csv": table(observations),
        "exceptions.csv": table(redactions),
    }


def verify(tool=None, create=False):
    if tool:
        publish(75, build(tool, create), create)
    else:
        require(not create, "trusted local parser needed")
    cases = keyed(get(75, "cases.csv"), ids=RUNTIME)
    evidence = get(75, "receipts.csv")
    selected = {(q["a_id"], q["side"]): q for q in evidence if flag(q["selected"])}
    require(
        len({q["receipt"] for q in evidence}) == len(evidence) == 222
        and sum(flag(q["selected"]) for q in evidence) == len(selected) == len(RUNTIME) * 2,
        "missing or repeated endpoint",
    )
    for i, q in cases.items():
        require(
            int(q["with_edits"]) > 0
            and int(q["editable_lines"]) > 0
            and flag(q["previous"]) == (i in PREVIEWS)
            and q["source"] == PINS[i, "old"]["source_tree"],
            "invalid input range",
        )
        for side in SIDES:
            x = selected[i, side]
            pin = PINS[i, side]
            require(
                x["outcome"] == "match"
                and x["receipt"] == q[side + "_receipt"]
                and q["revision"] == x["revision"]
                and x["source_tree"] == pin["source_tree"]
                and x["archive"] == pin["archive_sha256"],
                "invalid test pair",
            )
    return get(75, "summary.json")


if __name__ == "__main__":
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tool", type=Path)
    p.add_argument("--create", action="store_true")
    a = p.parse_args()
    print(verify(a.tool, a.create))
