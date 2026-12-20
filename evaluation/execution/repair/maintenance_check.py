"""Use three pinned maintenance edits and real archived observations to exercise the production importer."""

from population import *
from pair_support import archive, read, history, entries, endpoint, log_class
from checkpoints import stream, records, by_hash
from source_records import PINS
from contextlib import contextmanager
from difflib import SequenceMatcher
from calibration import visibility, endpoints
import maintained as maint
import method_bridge as mb
import semantic as sem
import score as sc
import fr_core as fr
import tempfile, zipfile
from copy import deepcopy


@contextmanager
def delivery(i):
    if i == "A-035":
        with archive(63) as root:
            suffix = history()[i]["runtime_evidence"]["archive"]
            (name,) = [n for n in root.index if n.endswith(suffix)]
            with zipfile.ZipFile(io.BytesIO(read(root, name))) as z:
                z.index = Counter(z.namelist())
                yield z
    else:
        with archive({"A-045": 53, "A-100": 55}[i]) as z:
            yield z


def recover(i, t, z):
    pin, patch = maint.VERIFIED[i]
    bags = {TASKS[i]["source_sha256"]: "old", TASKS[i]["reference_sha256"]: "reference"}
    loc = by_hash(z)
    observations = {}
    complete = None
    clients = set()
    for q in records(
        z, {"source_archive_sha256", "pristine_source_files_sha256", "miri_exit_code", "steps"}
    ):
        if q["source_archive_sha256"] not in bags:
            continue
        arm = endpoint(i, q)
        base = bags[q["source_archive_sha256"]]
        mode = q["engine"].upper()
        require(
            (base == arm or base == "old" and arm == "overlay")
            and mode in ("SB", "TB")
            and all(
                q[k]
                for k in (
                    "completed",
                    "inputs_unchanged",
                    "package_source_unchanged_after_overlay",
                    "toolchain_unchanged",
                )
            )
            and not q["actual_Miragent_consumer_tested"],
            "incomplete archival execution",
        )
        (client,) = set(q["input_sha256"].values()) & entries(i)
        require(set(q["input_sha256"].values()) <= set(loc), "missing measured inputs")
        clients.add(client)
        before = q["pristine_source_files_sha256"]
        after = q["post_overlay_source_files_sha256"]
        require(
            fingerprint(before) == t[base] == PINS[i, base]["source_tree"]
            and set(before) == set(after)
            and fingerprint(after) == (pin if arm == "overlay" else t[base]),
            "different release tree",
        )
        if arm == "overlay":
            require(
                patch in q["evaluation_overlay_sha256"].values() and (not complete or complete == after),
                "different archived edit",
            )
            complete = after
        proc = q["steps"]
        require(
            len(proc) == (5 if arm == "overlay" else 3)
            and all(not p["timed_out"] for p in proc)
            and all(p["exit_code"] == 0 for p in proc[:-1]),
            "unconfirmed execution",
        )
        last = proc[-1]
        data = {k: stream(z, loc, last, k) for k in ("stdout", "stderr")}
        info = log_class(data["stderr"])
        require(
            info["miri"]
            and info["ub"] == (arm == "old")
            and b"/release/" in data["stderr"]
            and last["exit_code"] == q["miri_exit_code"] == int(arm == "old")
            and (arm == "old" or (q["fixed_endpoint_passed"] and data["stdout"])),
            "different outcome",
        )
        require((arm, mode) not in observations, "repeated run")
        observations[arm, mode] = (q, data)
    require(
        set(observations) == {(a, m) for a in ["old", "reference", "overlay"] for m in ["SB", "TB"]}
        and len(clients) == 1
        and all(
            observations["reference", m][1]["stdout"] == observations["overlay", m][1]["stdout"]
            for m in ("SB", "TB")
        )
        and len({fingerprint(q["toolchain_pre_sha256"]) for q, b in observations.values()}) == 1,
        "mixed clients or tools",
    )
    for mode in ("SB", "TB"):
        require(
            len(
                {
                    fingerprint(observations[arm, mode][0]["effective_miriflags"])
                    for arm in ("old", "reference", "overlay")
                }
            )
            == 1,
            "settings changed across versions",
        )
    base, _ = mb.package(i, [])
    (n,) = [n for n in complete if complete[n] != base[n]]
    require(complete[n] in loc or i == maint.CASE, "no verified replacement")
    fixed = read(z, loc[complete[n]]) if complete[n] in loc else maint.apply_fixed(complete)[1]
    require(n.endswith(".rs") and sha(fixed) == complete[n], "wrong candidate file")
    initial = mb.package(i, [n])[1][n]
    source = controlled(mb.INPUT / i / n)
    old, new, view = [s.split(b"\n") for s in (initial, fixed, source)]
    projected = []
    for op, x, y, a, b in SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        projected.extend(view[x:y] if op == "equal" else new[a:b])
    proposed = b"\n".join(projected)
    base[n] = mb.overlay(mb.boundary(t)[n], initial, source, proposed)
    require(base == complete, "actual edit is not representable through the method boundary")
    return (
        next(iter(clients)),
        observations,
        complete,
        (n, fixed),
        fr.mark([t["input"], sha(source), sha(proposed), patch]),
    )


def heldout(i, complete, edit, create=False):
    store = SEALED / "maintenance" / i
    proof, result = maint.run_approved(complete, create and not store.exists(), case=i, edit=edit)
    require(
        result == "match" and sha(controlled(store / "receipt.json")) == proof, "held-out control changed"
    )
    return proof


def target_meta(i, r):
    registry = sc.goal_map() if i == "A-100" else sc.expanded_map(82 if i == "A-035" else 81)
    return registry[r["binding"]]


def exercise(t, client, observations, selected, key, arm, receipt):
    i = t["a_id"]
    run = fr.mark(["maintenance-calibration", t["id"], arm])
    role = "original" if arm == "old" else "maintenance"
    source = t["old"] if arm == "old" else fingerprint(selected)
    v = fr.trial(t, role, run, source, key if arm != "old" else fr.mark(t["old"]))
    req = sc.plan([t], run, {i: v})
    doc = dict(schema=fr.SCHEMA, suite=req["suite"], request=fr.mark(req), run=run, observations=[])
    with tempfile.TemporaryDirectory() as tmp:
        storage = Path(tmp).resolve()
        objects = storage / "objects"
        objects.mkdir(mode=0o700)
        for r in t["requirements"]:
            if r["kind"] == "target":
                meta = target_meta(i, r)
                mode = "TB" if "TB" in meta["profile"] else "SB"
                q, streams = observations[arm, mode]
                require(
                    client == meta["client"]
                    and fingerprint(q["post_overlay_source_files_sha256"]) == source,
                    "different historical target",
                )
                measure = dict(
                    engine="miri",
                    profile=meta["profile"],
                    selector=meta["selector"],
                    client=client,
                    environment=fingerprint(q["toolchain_pre_sha256"]),
                    lock=fingerprint(q["resolved_packages"]),
                    code=q["miri_exit_code"],
                    postcondition=q.get("fixed_endpoint_passed", False),
                )
            else:
                e = endpoints()[i, "old"]
                original = sem.verify_arm(i, "old", e["revision"], sem.config(e["revision"])[i])
                if arm == "old":
                    location = sem.BASE / "runs" / e["revision"] / i / "old"
                    packet = json.loads(controlled(location / "result.json"))
                    require(
                        original["source_tree"] == source and original["receipt"] == e["receipt"],
                        "mismatched original behavior",
                    )
                else:
                    location = SEALED / "maintenance" / i
                    raw = controlled(location / "receipt.json")
                    packet = json.loads(raw)
                    require(
                        sha(raw) == receipt
                        and packet["edited_tree"] == source
                        and packet["parent"] == e["receipt"],
                        "mismatched maintenance behavior",
                    )
                p = packet["logs"]["run"]
                streams = {s: controlled(location / ("run." + s)) for s in ("stdout", "stderr")}
                require(all(sha(b) == p[k] for k, b in streams.items()), "new semantic stream")
                measure = dict(
                    engine="semantic",
                    code=p["code"],
                    profile=original["profile"],
                    environment=original["environment"],
                    selector=r["binding"],
                    client=original["client"],
                    lock=original["lock"],
                    postcondition=sha(streams["stdout"]) == original["expected"],
                )
            for k, b in streams.items():
                measure[k] = sha(b)
                if b:
                    (objects / measure[k]).write_bytes(b)
            measure.update(
                state="observed",
                stage="run",
                checks_intact=True,
                compiled_tree=source,
                after_tree=source,
                check_binding=r["binding"],
            )
            doc["observations"].append(
                dict(
                    a_id=i,
                    task=t["id"],
                    source=source,
                    trial=v["id"],
                    slot=r["slot"],
                    binding=r["binding"],
                    measurement=measure,
                )
            )

        def ingest(packet, pin=None):
            raw = encoded(packet)
            (storage / "manifest.json").write_bytes(raw)
            values = sc.ingest([t], req, {i: v}, storage, pin or sha(raw))[i]
            return values, fr.decide(t, v, values)

        rows, decision = ingest(doc)
        require(
            decision["credit"] is (arm == "overlay")
            and decision["received"] == 3
            and {r["verdict"] for r in rows} == ({"miri_error", "pass"} if arm == "old" else {"pass"}),
            "wrong control verdict " + i,
        )

        def rejects(func):
            try:
                func()
            except ValueError:
                return True
            raise ValueError("wrong receipt was accepted")

        require(rejects(lambda: fr.aggregate([t], [(v, rows)], run)), "admitted a control")
        require(rejects(lambda: ingest(doc, fr.mark("incorrect"))), "untrusted archive")
        for k in ["compiled_tree", "selector", "check_binding"]:
            other = deepcopy(doc)
            other["observations"][0]["measurement"][k] = fr.mark("different")
            require(rejects(lambda: ingest(other)), "failed to reject substitution")
        other = deepcopy(doc)
        other["observations"].pop()
        require(ingest(other)[1]["credit"] is None, "missing held-out success")
        return decision, sha(encoded(doc))


def case(i, create):
    t = keyed(sc.suite("fr-5"))[i]
    with delivery(i) as z:
        client, observations, selected, edit, key = recover(i, t, z)
    receipt = heldout(i, selected, edit, create)
    old, source = exercise(t, client, observations, selected, key, "old", receipt)
    good, control = exercise(t, client, observations, selected, key, "overlay", receipt)
    return dict(
        a_id=i,
        task=t["id"],
        files=len(selected),
        edited=1,
        old=old["outcome"],
        maintenance=good["outcome"],
        old_receipt=source,
        maintenance_receipt=control,
        semantic_receipt=receipt,
        tree=fingerprint(selected),
        observations=len(observations),
        raw_measurements_imported=old["received"] + good["received"],
        rejected_substitutions=8,
        rejected_method_aggregations=2,
        missing_heldout_unresolved=2,
        actual_method=False,
    )


def verify(create=False):
    rows = [case(i, create) for i in sorted(maint.VERIFIED)]
    result = dict(
        controls=len(rows),
        trees_matched=sum(q["files"] for q in rows),
        old_rejected=sum(q["old"] == "failed_target" for q in rows),
        maintenance_passed=sum(q["maintenance"] == "pass" for q in rows),
        target_processes_reviewed=sum(q["observations"] for q in rows),
        raw_measurements_imported=sum(q["raw_measurements_imported"] for q in rows),
        new_maintenance_semantic_checks=2,
        prior_maintenance_semantic_checks=1,
        target_dependency_proof="archived_resolution",
        heldout_dependency_proof="lockfile",
        actual_method_trials=0,
        rate=None,
    )
    publish(86, {"summary.json": encoded(result), "controls.csv": table(rows)}, create)
    return result


if __name__ == "__main__":
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create", action="store_true")
    print(verify(p.parse_args().create))
