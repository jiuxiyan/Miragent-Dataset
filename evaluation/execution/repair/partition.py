"""Freeze the initial split before method evaluation. No reference or calibration record earns method credit."""

from population import *
import fr_core as fr
import subprocess


def review(create=False, deep=False):
    if deep:
        for tool in ("compile_bridge", "origin_links"):
            subprocess.run(
                [sys.executable, "-B", str(EX / "accession" / (tool + ".py")), "--private"],
                check=True,
                cwd=EX,
            )
    tasks = sorted(get(77, "contracts.json") + get(78, "contracts.json"), key=lambda t: t["a_id"])
    index = keyed(tasks)
    for t in tasks:
        fr.validate(t)
    rows = keyed(get(77, "cases.csv") + get(78, "cases.csv"), ids=RUNTIME)
    compile_ = view(50, "summary.json")
    missing = view(57, "summary.json")
    require(
        set(missing["missing"]) == HELD
        and not missing["recovered"]
        and (compile_["technical"], compile_["checks"], compile_["raw_receipts"])
        == (len(SCORES), 15, 135),
        "not the original cohorts",
    )
    require(
        set(index) == {k for k, r in rows.items() if r["current"] == "pair_calibrated"}
        and set(index) <= RUNTIME
        and RUNTIME | SCORES | HELD == set(IDS),
        "lost cohort",
    )
    table_rows = []
    for i in sorted(IDS):
        state = rows[i]["current"] if i in RUNTIME else "compile" if i in SCORES else "missing_entry"
        e = index.get(i, {})
        table_rows.append(
            dict(
                a_id=i,
                group=TASKS[i]["isolation_group"],
                route=state,
                eligible_for_pair_calibration=i in index,
                contract=e.get("id", ""),
                target_profiles=max(0, len(e.get("requirements", [])) - 1),
            )
        )
    selected = [q for q in table_rows if q["eligible_for_pair_calibration"]]
    summary = dict(
        entries=len(table_rows),
        runtime=len(RUNTIME),
        paired=len(index),
        groups=len({t["group"] for t in tasks}),
        profiles=sum(q["target_profiles"] for q in selected),
        goals=sum(int(rows[q["a_id"]]["targets"]) for q in selected),
        release=fr.mark(sorted(t["id"] for t in tasks)),
        unpaired=len(RUNTIME - set(index)),
        compile=len(SCORES),
        compile_checks=compile_["checks"],
        compile_receipts=compile_["raw_receipts"],
        missing=sorted(HELD),
        legacy_method_FR=None,
    )
    publish(78, {"population.csv": table(table_rows), "scope.json": encoded(summary)}, create)
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("deep", "create"):
        p.add_argument("--" + name, action="store_true")
    a = p.parse_args()
    print(review(a.create, a.deep))
