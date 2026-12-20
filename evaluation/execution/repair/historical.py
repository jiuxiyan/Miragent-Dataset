"""Reconcile registered FR goals and label extra archive leads. This never runs a historical program."""

from population import *
from archive_index import DB, fetch, lock, raw_index
from archived_observations import OBS_FILE, extract
import subprocess

AUDITS = [
    ["p2/history/audit.py"],
    ["admission/extension/behavior/audit.py", "--full"],
    ["bulk/q2/audit.py"],
    ["bulk/q3a/trace.py", "--stage", "17"],
    ["bulk/q3a/trace.py", "--stage", "18"],
]


def check_previous():
    for script, *args in AUDITS:
        subprocess.run([sys.executable, "-B", str(EX / script), *args], cwd=EX, check=True)


def goals():
    records = []
    for row in sorted(PREVIOUS, key=lambda r: r["scenario_id"]):
        if row["role"] != "target":
            continue
        i, goal = row["a_id"], row["scenario_id"]
        require(i in RUNTIME and goal.startswith(i + "-") and row["scoring"] == "no", "unexpected target")
        origin = row["origin"]
        profile = row["configurations"].split()
        source = EX / row["evidence"]
        payload = load(source)
        missing = 0
        if origin == "p2_history":
            c = keyed(payload["cases"])[i]
            require(
                (c["old_version"], c["reference_version"])
                == (TASKS[i]["version"], TASKS[i]["reference_endpoint"]),
                "version mismatch",
            )
            raw = [
                q
                for q in c["paired_scenarios"]
                if q["role"] == "target" and q["scenario"] == int(goal[-2:])
            ]
            require(
                all(q["old"] == "runtime_ub" for q in raw)
                and sorted(q["profile"] for q in raw) == sorted(profile),
                "comparison mismatch",
            )
            (reference,) = {q["reference"] for q in raw}
            old = new = sum(q["records_per_arm"] for q in raw)
        else:
            raw = keyed(payload, "scenario_id")[goal]
            require(
                raw["a_id"] == i and raw["origin"] == "archived_only" and raw["scoring"] == "no",
                "unverified identity",
            )
            old = int(raw["old_target_observations"])
            if origin == "p59_history":
                missing = int(raw["old_missing_process_metadata"])
                new = int(raw["reference_normal"]) + int(raw["reference_compile_reject"])
                reference = "normal" if new == int(raw["reference_normal"]) else "compile_rejection"
                require(
                    new in map(int, [raw["reference_normal"], raw["reference_compile_reject"]])
                    and raw["profiles"].split() == profile,
                    "invalid profiles",
                )
            else:
                require(
                    origin in ("p516_history", "p517_history", "p518_history")
                    and raw["role"] == "target"
                    and raw["configurations"].split() == profile
                    and raw["observations"] == row["observations"],
                    "unregistered batch",
                )
                new = int(raw["reference_observations"])
                reference = raw["observations"].split(" / reference_")[-1]
        require(
            reference in ("normal", "compile_rejection", "defined_abort", "diagnostic_unresolved")
            and old + missing >= len(profile)
            and new > 0
            and (reference != "normal" or new >= len(profile))
            and len(set(profile)) == len(profile) > 0
            and (
                ("reference_" + reference in row["observations"])
                or ("runtime_ub/" + reference in row["observations"])
            ),
            f"different outcomes {goal} {reference} {old} {new} {profile}",
        )
        records.append(
            dict(
                a_id=i,
                goal=goal,
                origin=origin,
                configurations=" ".join(profile),
                old_records=old,
                missing_process=missing,
                reference_records=new,
                reference=reference,
                receipt=fingerprint(
                    [row, raw, sha(source.read_bytes()), DATA[i]["pair_digest"], DATA[i]["index_digest"]]
                ),
            )
        )
    require(len(records) == len(keyed(records, "goal")) == 61, "lost bound goal")
    return records


def extra(rows):
    """Check the entire same-cell set, never choose between conflicting repeats."""
    rows = [
        q
        for q in rows
        if q["associated"]
        and q["role"] == "target_candidate"
        and q["selector"]
        and q["configuration"]
        and q["arm"] in SIDES
    ]
    by_key = defaultdict(dict)
    for q in rows:
        by_key[q["signature"]][q["row"], q["archive"]] = q
    results = []
    for signature, items in sorted(by_key.items()):
        old = {
            a for (_, a), q in items.items() if q["observation"] == "historical_ub" and q["arm"] == "old"
        }
        if not old:
            continue
        ref = {
            a for (_, a), q in items.items() if q["observation"] == "clean" and q["arm"] == "reference"
        }
        groups = old & ref
        expected = {"old": "historical_ub", "reference": "clean"}
        conflict = any(q["observation"] != expected[q["arm"]] for q in items.values())
        collision = len({q["arm"] for q in items.values()}) != 2
        status = "unpaired" if not groups or collision else "conflict" if conflict else "paired"
        results.append(
            dict(
                a_id=next(iter(items.values()))["a_id"],
                cell=signature,
                state=status,
                common_archives=len(groups),
                trials=len({key for key, _ in items}),
                rows_with_entry=len({q["row"] for q in items.values() if q["entry"]}),
                proof=fingerprint(sorted(fingerprint(q) for q in items.values())),
            )
        )
    return results


def build(raw, structured):
    logs = raw["logs"]
    diagnostics = defaultdict(set)
    for h, d in logs.items():
        if d["ub"]:
            for i in d["owner"]:
                diagnostics[i].add(h)
    index = defaultdict(list)
    for q in structured["rows"]:
        index[q["a_id"]].append(q)
    declared = goals()
    assigned = defaultdict(list)
    for g in declared:
        assigned[g["a_id"]].append(g)
    tasks = []
    links = []
    for i in runtime_ids():
        known = assigned[i]
        require(len(known) == DATA[i]["registered_targets"], "lost registered goal")
        found = extra(index[i]) if not known else []
        links.extend(found)
        map_ = Counter(v["state"] for v in found)
        if known:
            status = (
                "registered_normal"
                if all(q["reference"] == "normal" and not q["missing_process"] for q in known)
                else (
                    "compile_rejection"
                    if all(q["reference"] == "compile_rejection" for q in known)
                    else "reference_other"
                )
            )
        elif map_["paired"] and len(found) == map_["paired"]:
            status = "pair_lead"
        elif map_["conflict"] or map_["paired"]:
            status = "mixed_lead"
        elif map_["unpaired"]:
            status = "partial_lead"
        elif diagnostics[i]:
            status = "diagnosis_only"
        else:
            status = "no_bound_ub_log"
        tasks.append(
            dict(
                a_id=i,
                history=status,
                registered=len(known),
                profiles=sum(len(q["configurations"].split()) for q in known),
                rows_with_status=len({q["row"] for q in index[i]}),
                raw_ub=len(diagnostics[i]),
                associated_pairs=map_["paired"],
                ambiguous=map_["conflict"],
                unpaired=map_["unpaired"],
                history_digest=fingerprint([known, found, sorted(diagnostics[i])]),
            )
        )
    summary = dict(
        source=STAMP,
        archive_count=raw["archives"],
        log_locations=raw["count"],
        distinct_logs=len(logs),
        diagnostic_logs=sum(v["ub"] for v in logs.values()),
        document_instances=structured["documents"],
        parse_errors=structured["parse_errors"],
        unique_process_rows=len({v["row"] for v in structured["rows"]}),
        cases_with_raw_ub=sum(bool(r["raw_ub"]) for r in tasks),
        registered_goals=len(declared),
        profiles=sum(t["profiles"] for t in tasks),
        outcomes=dict(Counter(v["reference"] for v in declared)),
        by_case=dict(Counter(r["history"] for r in tasks)),
        method_trials=0,
        FR=None,
    )
    return {
        "summary.json": encoded(summary),
        "targets.csv": table(declared),
        "leads.csv": table(links),
        "cases.csv": table(tasks),
    }


def audit(private=False, create=False, deep=False):
    require(not (create or deep) or private, "controlled sources required")
    if private:
        if deep:
            check_previous()
            logs = lock("logs.json", raw_index(), False)
            rows = lock(OBS_FILE, extract(logs), False)
        else:
            logs = fetch("logs.json")
            rows = fetch(OBS_FILE)
        publish(74, build(logs, rows), create)
    publish(74, {"targets.csv": table(goals())}, False)
    return get(74, "summary.json")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for flag in ("private", "create", "deep"):
        p.add_argument("--" + flag, action="store_true")
    a = p.parse_args()
    print(audit(a.private, a.create, a.deep))
