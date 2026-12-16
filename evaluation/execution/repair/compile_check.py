"""Exercise compile-track ingestion with pre-existing maintenance receipts only. Never run the targets."""

from static_contracts import *
import compile_score as cs
from copy import deepcopy
from tempfile import TemporaryDirectory


def recorded_edit(i):
    root = PRIVATE / "cases" / i
    doc = load(root / "packet.bulk.json")
    edits = []
    _, old = mb.package(i, doc["change"])
    for name, ref in sorted(doc["change"].items()):
        b = original_bytes(root / ref["file"])
        require(sha(b) == ref["sha256"], "wrong edit")
        projected = controlled(mb.COMPILE_INPUT / i / name)
        before, after, view = [b.split(b"\n") for b in (old[name], b, projected)]
        changed = []
        for op, a, c, x, y in SequenceMatcher(None, before, after, autojunk=False).get_opcodes():
            changed.extend(view[a:c] if op == "equal" else after[x:y])
        edits.append(
            dict(
                source_file=name,
                original_code=projected.decode(),
                fixed_code=b"\n".join(changed).decode(),
            )
        )
    return dict(a_id=i, edits=edits, method_receipt=sha(original_bytes(root / "packet.bulk.json")))


def case_measurement(job, q, folder, objects, tree):
    i = job["a_id"]
    typed = i in ("A-075", "A-119")
    packet = load(folder / "receipt.json")
    root = PRIVATE / "cases" / i
    doc = load(root / "packet.bulk.json")
    audit = gate.checked(root, doc["profiles"]["baseline"]["calibration"], True)
    trail = gate.checked(root, audit["read_trace"], True)
    require(
        sha(original_bytes(folder / "receipt.json"))
        == trail["arm_receipts"]["maintenance"][q["slot"]][packet["round"] - 1]
        and packet["matched"]
        and maintained_tree(i, doc) == tree
        and job["source"] == fr.mark(tree),
        "different historical control",
    )

    def file(name):
        h = packet["evidence"].get(name)
        if h is None:
            return None
        raw = original_bytes(folder / name)
        require(sha(raw) == h, "historical measurement changed")
        if raw:
            (objects / h).write_bytes(raw)
        return h

    m = dict(
        state="observed",
        client=packet["client"],
        environment=packet.get("environment", packet.get("profile")),
        configuration=fr.mark(doc["profiles"]["baseline"]["environment"]),
        lock=packet["lock"],
        after_tree=fr.mark(tree),
        checks_intact=True,
        readset=file("compiler-inputs.json"),
        graph=file("graph.json" if typed else "metadata.out"),
        compiler_out=file("cargo-output.jsonl" if typed else "check.out"),
        compiler_err=file("stderr.txt" if typed else "check.err"),
        code=packet["exit_code"],
        normal_exit=packet.get("normal_exit"),
        stdout=file("miri.stdout" if typed else "miri.out"),
        stderr=file("miri.stderr" if typed else "miri.err"),
    )
    return dict(
        a_id=i,
        task=job["task"],
        trial=job["trial"],
        source=job["source"],
        slot=q["slot"],
        binding=q["binding"],
        measurement=m,
    )


def compare_static(number):
    test = dict(
        schema=STATIC,
        suite=cs.SUITE,
        run=fr.mark(["internal-calibration-only", number]),
        submissions=[recorded_edit(i) for i in sorted(SCORES)],
    )
    req, states = cs.prepare(test)
    require(
        len(req["requests"]) == 4 and not req["method_failures"] and not req["pending"], "lost control"
    )
    with TemporaryDirectory() as tmp:
        base = Path(tmp).resolve()
        objects = base / "objects"
        objects.mkdir(mode=0o700)
        checks = []
        for job in req["requests"]:
            i = job["a_id"]
            kind = "type-checks" if i in ("A-075", "A-119") else "library-checks"
            for q in job["requirements"]:
                folder = PRIVATE / kind / q["slot"] / "maintenance" / str(number)
                checks.append(case_measurement(job, q, folder, objects, states[i][1]))
        data = dict(
            schema=STATIC, suite=cs.SUITE, run=req["run"], request=fr.mark(req), observations=checks
        )

        def ingest(d):
            b = encoded(d)
            (base / "manifest.json").write_bytes(b)
            return cs.observations(req, states, base, sha(b))

        results = ingest(data)
        require(len(results) == 15 and set(results.values()) == {"pass"}, "maintenance control rejected")
        versions = 0

        def invalid(action):
            try:
                action()
            except ValueError:
                return
            raise ValueError("unexpected acceptance")

        for field in ("lock", "client", "environment", "configuration", "after_tree"):
            altered = deepcopy(data)
            altered["observations"][0]["measurement"][field] = fr.mark(field)
            invalid(lambda: ingest(altered))
            versions += 1
        altered = deepcopy(data)
        reads = encoded({"not-a-file": fr.mark("irrelevant")})
        (objects / sha(reads)).write_bytes(reads)
        altered["observations"][0]["measurement"]["readset"] = sha(reads)
        invalid(lambda: ingest(altered))
        invalid(lambda: cs.observations(req, states, base, fr.mark("no authority")))
        invalid(lambda: ingest(dict(data, observations=checks + [checks[-1]])))
        altered = deepcopy(data)
        altered["observations"].pop()
        pin = sha(encoded(altered))
        (base / "manifest.json").write_bytes(encoded(altered))
        pending = cs.score(test, base, pin)
        require(
            pending["compile_rate"] is None and len(pending["unresolved"]) == 1,
            "incomplete calibration accepted",
        )
        altered = deepcopy(data)
        obs = next(q for q in altered["observations"] if q["measurement"]["normal_exit"] is None)
        obs["measurement"]["code"] = 0
        require(
            ingest(altered)[obs["a_id"], obs["slot"]] == "accepted_by_compiler",
            "original acceptance credited",
        )
        altered = deepcopy(data)
        obs = next(q for q in altered["observations"] if q["measurement"]["normal_exit"] is None)
        obs["measurement"]["compiler_out"] = EMPTY
        require(
            ingest(altered)[obs["a_id"], obs["slot"]] == "different_diagnostic",
            "missing diagnostic accepted",
        )
        altered = deepcopy(data)
        obs = next(q for q in altered["observations"] if q["measurement"]["normal_exit"] == 0)
        obs["measurement"]["stdout"] = EMPTY
        require(ingest(altered)[obs["a_id"], obs["slot"]] == "behavior_changed", "wrong output accepted")
        return dict(
            round=number,
            real_checks=len(results),
            negative_checks=versions + 7,
            identity=fr.mark(sorted(results.items())),
            control=fr.mark(data),
        )


def verify_controls(create=False):
    os.umask(0o077)
    d = cs.score(dict(schema=STATIC, suite=cs.SUITE, run=fr.mark("empty-calibration"), submissions=[]))
    require(
        d["unresolved"] == sorted(SCORES) and d["compile_rate"] is None and d["runtime_FR_credit"] == 0,
        "missing submission counted",
    )
    rows = [compare_static(i) for i in range(1, 4)]
    require(len({q["identity"] for q in rows}) == 1, "inconsistent observations")
    publish(87, {"import.csv": table(rows)}, create)
    return dict(
        maintenance_measurements=sum(q["real_checks"] for q in rows),
        negative_tests=sum(q["negative_checks"] for q in rows),
        runtime_FR_credit=0,
        method_results=0,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create", action="store_true")
    print(verify_controls(p.parse_args().create))
