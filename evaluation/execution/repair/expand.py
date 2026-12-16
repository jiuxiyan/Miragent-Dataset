"""Append verified evaluation contracts by evidence family. Earlier denominators remain addressable."""

from population import *
from calibration import compare_pair
from cohort import bound_source
import fr_core as fr
from collections import Counter


def individual_family():
    from individual import collect
    from embedded_cases import collect_embedded
    from client_cases import collect_clients
    from defined_scope import collect_scoped
    from maintained import maintained
    from other_endpoints import collect_remaining

    return [collect, collect_embedded, collect_clients, collect_scoped, maintained, collect_remaining]


def split_result(number, items, notes):
    all_evidence = {}
    contracts = []
    identities = []
    scores = []
    for i, docs in sorted(items.items()):
        tasks = [q for q, _ in docs]
        all_evidence[i] = tasks
        t, score = compare_pair(i, tasks)
        scores.append(score)
        require(score["calibrated"] == (notes[i]["state"] == "normal"), "unexpected result")
        if not score["calibrated"]:
            continue
        bound_source(i, t)
        selected = {q["goal"]: v for q, v in docs}
        for r in t["requirements"]:
            if r["kind"] != "target":
                continue
            g, profile = r["slot"].rsplit("/", 1)
            identities.append(
                dict(
                    a_id=i,
                    task=t["id"],
                    slot=r["slot"],
                    binding=r["binding"],
                    **selected[g],
                    profile=profile,
                )
            )
        contracts.append(t)
    require(len(contracts) == sum(q["state"] == "normal" for q in notes.values()), "missing case")
    require(
        len(keyed(identities, "binding")) == sum(len(t["requirements"]) - 1 for t in contracts),
        "binding drift",
    )
    return all_evidence, contracts, identities, scores


def packet(number, funcs, expected, create=False):
    items = {}
    notes = {}
    for f in funcs:
        more, stats = f()
        require(set(more) <= set(stats) and not set(stats) & set(notes), "duplicate selection")
        items.update(more)
        notes.update(stats)
    require(set(notes) == set(expected), "unexpected family " + str(sorted(set(expected) ^ set(notes))))
    full, tasks, proof, controls = split_result(number, items, notes)
    check_path = SEALED / "checks" / f"batch-{number}.json"
    require(check_path.resolve() == check_path, "incorrect output")
    compare({check_path: encoded(proof)}, create and not check_path.exists())
    index = keyed(tasks)
    reports = [
        dict(
            a_id=i,
            state=v["state"],
            selected=i in index,
            goals=len(items[i]) if i in index else 0,
            target_profiles=len(index[i]["requirements"]) - 1 if i in index else 0,
            group=TASKS[i]["isolation_group"],
            evidence=fingerprint(v),
            contract=index.get(i, {}).get("id", ""),
        )
        for i, v in sorted(notes.items())
    ]
    info = dict(
        batch=number,
        covered=len(notes),
        added=len(tasks),
        goals=sum(v["goals"] for v in reports),
        target_checks=len(proof),
        pending=len(notes) - len(tasks),
        reasons=dict(Counter(x["state"] for x in reports)),
        goal_map=sha(encoded(proof)),
        new_contracts=fr.mark(sorted(t["id"] for t in tasks)),
        method_trials=0,
        rate=None,
    )
    publish(
        number,
        {
            "summary.json": encoded(info),
            "sources.json": encoded(notes),
            "goals.json": encoded(full),
            "contracts.json": encoded(tasks),
            "cases.csv": table(reports),
            "controls.csv": table(controls),
        },
        create,
    )
    return info


def generate(n, create):
    pending = get(80, "pending.csv")
    if n == 81:
        funcs = individual_family()
        scope = [q["a_id"] for q in pending if q["family"] == "individual"]
    elif n == 82:
        from checkpoints import collect82

        funcs = [collect82]
        scope = [q["a_id"] for q in pending if q["family"] == "collection"]
    elif n == 83:
        from old_endpoints import collect83

        funcs = [collect83]
        scope = [q["a_id"] for q in pending if q["family"] in ("early", "outcome")]
    else:
        raise ValueError("unrecognized evidence family")
    return packet(n, funcs, scope, create)


if __name__ == "__main__":
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("phase", type=int)
    p.add_argument("--create", action="store_true")
    a = p.parse_args()
    print(generate(a.phase, a.create))
