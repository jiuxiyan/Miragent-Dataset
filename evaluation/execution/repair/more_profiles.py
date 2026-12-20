"""Recover earlier interpreter logs whose separate process status uses the long key."""

from sidecars import *

SHORT = {"A-033", "A-051", "A-052", "A-098", "A-120"}


def early(i, z, src, hist):
    e = legacy(i, src)
    ((h, pr, roots),) = e.values()
    (project,) = PROJECTS[i]
    (n,) = [
        PurePosixPath(f).stem for f in project["src_files"] if sha(read(src, roots["old"] + "/" + f)) == h
    ]
    t = TASKS[i]
    require(h in entries(i) and all(pr[s]["pin"] for s in SIDES), "missing historical package")
    rows = {}
    for f in z.index:
        if not f.endswith(".log") or not status(z, f):
            continue
        b = read(z, f)
        sides = [
            s
            for s in SIDES
            if PurePosixPath(roots[s]).name.encode() in b
            or (t["crate"] + "-" + t["version" if s == "old" else "reference_endpoint"]).encode() in b
        ]
        if not sides:
            continue
        runner = [v for v in b.splitlines() if b"cargo-miri runner " in v]
        if not any(n.encode() in v for v in runner):
            continue
        (s,) = sides
        profile = re.split(r"__|--", PurePosixPath(f).stem)[-1]
        require(
            profile in ("debug", "release")
            and n in PurePosixPath(f).stem
            and len(runner) == 1
            and runner[0].endswith(("/" + profile + "/" + n + chr(96)).encode()),
            "incorrect execution identity",
        )
        rc, pin = status(z, f)
        info = log_class(b)
        outcome = "unknown"
        if rc == 1 and info["ub"] and s == "old":
            outcome = "flag"
        elif rc == 101 and not info["ub"] and b"panicked at " in b:
            outcome = "program_abort"
        elif rc == 0 and not info["error"] and not info["ub"]:
            outcome = "normal"
        elif (
            i == "A-098"
            and s == "reference"
            and rc == 0
            and b"panicked at " in b
            and not info["ub"]
            and not re.search(rb"(?m)^error(?:\[.*?\])?:", b)
            and all(x in blob(h) for x in (b"catch_unwind", b"assert", b"is_err"))
        ):
            outcome = "handled"
        require(outcome != "unknown" and (s, profile) not in rows, "unreconciled execution result")
        rows[s, profile] = (outcome, sha(b), pin)
    profiles = sorted(p for (s, p), r in rows.items() if s == "old" and r[0] == "flag")
    require(len(profiles) == 1 and ("reference", profiles[0]) in rows, "missing paired observation")
    other = {s + "_" + p: r[0] for (s, p), r in rows.items() if p not in profiles}
    require(
        (
            other == {"old_debug": "program_abort"}
            if i == "A-051"
            else (
                other == {"old_debug": "program_abort", "reference_debug": "program_abort"}
                if i == "A-052"
                else not other
            )
        ),
        "unclassified profile",
    )
    ref = rows["reference", profiles[0]][0]
    if i == "A-051":
        require(
            profiles == ["release"]
            and "release" in hist["technical_evidence_scope"]
            and "debug" in hist["repetition_result"]
            and "panic" in hist["repetition_result"],
            "missing release scope",
        )
    require((ref == "program_abort") == (i in ("A-033", "A-052")), "wrong reference class")
    status_ = "normal" if ref in ("normal", "handled") else "defined_abort"
    record = make_goal(
        i,
        1,
        "H78",
        profiles,
        1,
        1,
        status_,
        [h, pr, sorted(rows.items()), hist["repetition_result"]],
        dict(other_profiles=other, caught_panic=ref == "handled"),
    )
    return [record], dict(
        a_id=i,
        goals=1,
        profile=profiles[0],
        observations=len(rows),
        original="runtime_failure",
        reference=ref,
        other_profiles=len(other),
    )


def detail():
    hist = history()
    collected = {}
    items = []
    with archive(377) as z, archive(381) as src:
        for i in sorted(SHORT):
            collected[i], q = early(i, z, src, hist[i])
            items.append(q)
    return collected, items


if __name__ == "__main__":
    print(detail()[1])
