"""Run FR positive and negative calibration by original identity. Never treat release controls as candidate repairs."""

from calibration import *
from historical import goals
from sidecars import recover
import method_bridge as bridge


def bound_source(i, t):
    files = bridge.boundary(t)
    tree, src = bridge.package(i, files)
    require(
        t["old"] == fingerprint(tree) and len(files) == int(visibility()[i]["files"]), "source package"
    )
    for name, f in files.items():
        require(
            sha(controlled(bridge.INPUT / i / name)) == f["visible"] and sha(src[name]) == f["original"],
            "different original projection",
        )


def registered_map():
    out = defaultdict(list)
    for q in goals():
        out[q["a_id"]].append(q)
    return dict(out)


def sources_for(stage, private):
    if stage == 77:
        if private:
            additional, check = recover()
        else:
            additional = get(77, "added.json")
            check = get(77, "sources.json")
        return additional, check
    if private:
        from more_profiles import detail

        return detail()
    return get(78, "added.json"), get(78, "sources.json")


def phase(stage, private, create):
    require(stage in (77, 78) and (not create or private), "invalid phase")
    ids = [
        r["a_id"] for r in get(73, "queue.csv") if r["pool"] == ("first" if stage == 77 else "remaining")
    ]
    known = registered_map()
    additional, notes = sources_for(stage, private)
    require(
        set(additional).issubset(ids) and not set(additional) & set(known), "duplicate goal registration"
    )
    targets = {**known, **additional}
    rows = []
    comparisons = []
    contracts = []
    for i in ids:
        old = history()[i]
        info = visibility()[i]
        state = old["history"]
        items = targets.get(i, [])
        if items and all(not g["missing_process"] for g in items):
            spec, row = compare_pair(i, items)
            if private:
                bound_source(i, spec)
            comparisons.append(row)
            if not row["calibrated"] and i in additional:
                state = "reference_other"
            if row["calibrated"]:
                if any(g.get("historical_manifest_differs", False) for g in items):
                    state = "manifest_conflict"
                else:
                    state = "pair_calibrated"
                    contracts.append(spec)
        elif items:
            state = "missing_process"
        rows.append(
            dict(
                a_id=i,
                initial=old["history"],
                current=state,
                targets=len(items),
                configs=sum(len(g["configurations"].split()) for g in items),
                heldout=info["control"],
                historical_variance=info["prior_variance"],
                input=info["route"],
                source_verified=bool(items and not any(g["missing_process"] for g in items)),
                origin="registered" if i in known else "supplementary" if i in additional else "pending",
            )
        )
    summary = dict(
        phase=stage,
        ids=len(ids),
        comparisons=len(comparisons),
        calibration_matches=sum(q["calibrated"] for q in comparisons),
        contracts=len(contracts),
        goals=sum(q["targets"] for q in rows if q["current"] == "pair_calibrated"),
        profiles=sum(q["configs"] for q in rows if q["current"] == "pair_calibrated"),
        by_case=dict(Counter(q["current"] for q in rows)),
        groups=len({q["group"] for q in contracts}),
        selected=sorted(q["a_id"] for q in contracts),
        model_runs=0,
        method_FR=None,
    )
    require(len(ids) == (52 if stage == 77 else 58) and len(keyed(rows)) == len(ids), "changed cohort")
    files = {
        "summary.json": encoded(summary),
        "cases.csv": table(rows),
        "controls.csv": table(comparisons),
        "contracts.json": encoded(contracts),
    }
    files.update({"added.json": encoded(additional), "sources.json": encoded(notes)})
    publish(stage, files, create)
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", type=int, choices=(77, 78))
    for name in ("private", "create"):
        p.add_argument("--" + name, action="store_true")
    a = p.parse_args()
    print(phase(a.stage, a.private, a.create))
