"""Keep mixed, unmatched and rejected endpoints out of positive calibration."""

from embedded_cases import *

REMAIN = {
    "A-036": 365,
    "A-060": 372,
    "A-080": 374,
    "A-083": 369,
    "A-061": 171,
    "A-063": 176,
    "A-070": 181,
    "A-072": 177,
    "A-001": 184,
    "A-022": 182,
}


def summarize(i, z):
    c = Counter()
    witness = {}
    if i in ("A-036", "A-060", "A-080", "A-083"):
        for n in z.index:
            if not n.endswith(".log") or not status(z, n):
                continue
            rc, rcid = status(z, n)
            b = read(z, n)
            parts = set(re.split("[^a-z0-9]", PurePosixPath(n).stem.lower()))
            side = "old" if "old" in parts else "reference" if "new" in parts else "other"
            code = (
                "runtime"
                if log_class(b)["ub"]
                else "completed" if rc == 0 else ("compile" if re.search(rb"error\[E", b) else "other")
            )
            c[side + "_" + code] += 1
            witness[fingerprint(n)] = (code, sha(b), rcid)
        require(c["reference_compile"] and c["old_runtime"], "changed reference")
        issue = "reference_diagnostic" if c["reference_runtime"] else "reference_build_rejection"
    elif i in ("A-001", "A-022"):
        roots = entry_roots(i, z)
        pairs = defaultdict(set)
        for d in roots:
            s, code, dep, pin, body = binding_checks().project(z, d, TASKS[i])
            require(s in SIDES and pin, "unknown dependency")
            pairs[s].add(fingerprint(code))
            c[s + "_projects"] += 1
            witness[fingerprint(d)] = [s, sha(body), sha(pin), fingerprint(code)]
        require(
            all(pairs[s] for s in SIDES)
            and len(pairs["old"] & pairs["reference"]) == int(i == "A-022")
            and pairs["old"] - pairs["reference"],
            "new matched tests",
        )
        if i == "A-022":
            involved = set()
            logs = raw_files(z)
            for n, d in documents(z):
                for q in nested(d):
                    h = q.get("stderr_sha256")
                    if (
                        not isinstance(h, str)
                        or h not in logs
                        or not q.get("project")
                        or not log_class(read(z, logs[h]))["ub"]
                    ):
                        continue
                    (root,) = near(z, q["project"])
                    tag, code, *_ = binding_checks().project(z, root, TASKS[i])
                    require(
                        tag == "old" and fingerprint(code) not in pairs["reference"],
                        "matched original target",
                    )
                    involved.add(fingerprint(code))
            require(len(involved) == 2, "missing historical old version")
            c["different_target_inputs"] = len(involved)
        issue = "different_inputs"
    else:
        loc = raw_files(z)
        for n, d in documents(z):
            for r in nested(d):
                h = r.get("stderr_sha256")
                if not isinstance(h, str) or h not in loc or "returncode" not in r:
                    continue
                b = read(z, loc[h])
                code = (
                    "runtime"
                    if log_class(b)["ub"]
                    else (
                        "completed"
                        if r["returncode"] == 0
                        else "compile" if re.search(rb"error\[E|could not compile", b) else "other"
                    )
                )
                witness[fingerprint(r)] = code
        c.update(witness.values())
        require(c["runtime"] and c["compile"], "different process outcomes " + i)
        issue = "no_equivalent_runtime_pair"
    return dict(
        archive=z.archive_id,
        state=issue,
        observations=0 if issue == "different_inputs" else len(witness),
        checks=0,
        auxiliary=0,
        details=dict(summary=dict(c), evidence=fingerprint(witness)),
    )


def collect_remaining():
    notes = {}
    for i, k in REMAIN.items():
        with archive(k) as z:
            notes[i] = summarize(i, z)
    return {}, notes


if __name__ == "__main__":
    print([(k, v["state"]) for k, v in collect_remaining()[1].items()])
