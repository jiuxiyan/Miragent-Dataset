"""Recover the per-goal test identity behind previously summarized historical audits."""

from sidecars import *
from population import *
from calibration import registered


@lru_cache(maxsize=1)
def previous_records():
    spec = spec_from_file_location("q3_archive_lookup", EX / "bulk/q3a/trace.py")
    q3 = module_from_spec(spec)
    spec.loader.exec_module(q3)
    return q3


def resolve(i):
    q3 = previous_records()
    q2 = q3.q
    ep = DIRECTORY[i]
    doc, raw, pin = q2.evidence(ep)
    origin = registered(i)[0]["origin"]
    if origin == "p516_history":
        choices = {
            "A-042": q2.matrix,
            "A-084": q2.matrix,
            "A-092": q2.queue_archive,
            "A-100": q2.builder,
            "A-110": q2.last_batch,
        }
        if i in choices:
            res, _, k = choices[i](ep) if i == "A-092" else choices[i](ep, doc)
        else:
            facts = keyed(EX / "p3/bindings/runtime.csv")
            res, _, k = q2.legacy(ep, doc, raw, facts[i])
    elif origin in ("p517_history", "p518_history"):
        key, z, counts = q3.views(ep, doc, raw)
        res = (q3.selected if key == "ART-0037" else q3.matrix)(ep, doc, key, z)[0]
        k = key
    else:
        raise ValueError(origin)
    return sorted(res), k


def selectors(t):
    i = t["a_id"]
    docs = original(i)["members"]
    src = entries(i)
    control = {m["sha256"] for m in docs if "functional_test" in m["roles"]}
    files = defaultdict(set)
    for m in docs:
        if m["sha256"] in src:
            files[PurePosixPath(m["member"]).stem].add(m["sha256"])
    goals = sorted({q["slot"].split("/")[0] for q in t["requirements"] if q["kind"] == "target"})
    require(src and goals, "unbound requirement")
    if i in ("A-062", "A-007"):
        selected = {
            h
            for label, hs in files.items()
            for h in hs
            if any(
                "miri_ub_report" in m["roles"] and "-ub-" in m["member"] and label in m["member"]
                for m in docs
            )
        }
        ordered = sorted(selected)
        route = "paired_target"
        tags = ordered
    elif not registered(i):
        ordered = sorted(src)
        tags = ordered
        route = "separate_status"
    else:
        rows, k = resolve(i)
        verified = registered(i)
        require(
            len(rows) == len(verified)
            and all(
                (q["configurations"], q["old_records"], q["reference_records"]) == (r[1], r[2], r[4])
                for q, r in zip(verified, rows)
            ),
            "ambiguous earlier target number",
        )
        tags = [r[0] for r in rows]
        ordered = []
        route = "archive_target"
        if i == "A-100":
            with archive(55) as z:
                selected = {
                    json.loads(read(z, n))["input_sha256"]["trigger.rs"]
                    for n in z.index
                    if n.endswith("/builder-receipt.json")
                }
                (h,) = selected
                require(h in src, "historical input mismatch")
                ordered.append(h)
        elif i == "A-107":
            # The recovery index did not tag one binary. Its original archive contains three identical copies.
            with archive(k) as z:
                for x in tags:
                    raw = [
                        sha(read(z, n))
                        for n in z.index
                        if n.endswith(".rs") and PurePosixPath(n).stem == x
                    ]
                    require(len(raw) == 3 and len(set(raw)) == 1, "ambiguous archived input")
                    ordered.append(raw[0])
                require(len(set(ordered) - src) == 1, "changed index coverage")
        else:
            for x in tags:
                if x in src:
                    h = x
                elif i == "A-092":
                    (h,) = {v for s, hs in files.items() if s in x for v in hs}
                elif len(src) == 1:
                    (h,) = src
                elif x in files:
                    (h,) = files[x]
                elif len(src - control) == 1:
                    (h,) = src - control
                else:
                    raise ValueError("missing test identity " + i)
                ordered.append(h)
    require(
        len(tags) == len(ordered) == len(goals)
        and len(set(ordered)) == (1 if i == "A-110" else len(goals)),
        "ambiguous selector " + i,
    )
    for h in ordered:
        require(h != EMPTY and (sha(blob(h)) == h if h in src else i == "A-107"), "missing input content")
    return {
        g: dict(client=h, selector=fingerprint([i, g, tag]), route=route, index_role=h in src)
        for g, h, tag in zip(goals, ordered, tags)
    }


def inventory(t):
    proof = selectors(t)
    rows = []
    for q in t["requirements"]:
        if q["kind"] != "target":
            continue
        goal, profile = q["slot"].rsplit("/", 1)
        record = proof[goal]
        rows.append(
            dict(
                a_id=t["a_id"],
                task=t["id"],
                slot=q["slot"],
                binding=q["binding"],
                **record,
                profile=profile,
            )
        )
    require(len({r["binding"] for r in rows}) == len(rows), "duplicate target")
    return rows


def build_initial(tasks, create=False):
    rows = [v for t in tasks for v in inventory(t)]
    path = SEALED / "checks" / "initial.json"
    require(path.resolve() == path, "invalid goal record")
    compare({path: encoded(rows)}, create)
    return rows


if __name__ == "__main__":
    os.umask(0o077)
    from score import suite

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create", action="store_true")
    rows = build_initial(suite("fr-1"), p.parse_args().create)
    print(
        len(rows),
        len({(q["a_id"], q["slot"].split("/")[0]) for q in rows}),
        len({q["client"] for q in rows}),
        sha(encoded(rows)),
    )
