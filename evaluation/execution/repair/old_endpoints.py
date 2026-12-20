"""Verify the early projects and historical nonpassing endpoints. Record unresolved evidence explicitly."""

from relocated import *
from calibration import registered
from goal_identity import resolve
from shared_cases import ran
from more_profiles import early

NO_LOG = ("A-008", "A-016", "A-046")
LOCKED_REJECTION = ("A-073", "A-086")
PRIOR = ("A-019", "A-020", "A-029", "A-057", "A-065", "A-068", "A-074", "A-076", "A-093")
EARLY_ABORT = ("A-033", "A-052")


def select(i, g, client):
    require(
        client in entries(i) and client != EMPTY and sha(blob(client)) == client,
        "unresolved original input",
    )
    return (
        g,
        dict(client=client, selector=fingerprint([i, g["goal"], client]), route="H83S", index_role=True),
    )


def no_logs(i, z, logs):
    codes = legacy(i, z)
    for h, proof, paths in codes.values():
        require(
            proof["old"]["pin"] and proof["reference"]["pin"] and h in entries(i), "incorrect version"
        )
        for n in logs.index:
            if not n.endswith(".log"):
                continue
            b = read(logs, n)
            if log_class(b)["ub"]:
                require(
                    not any(PurePosixPath(p).name.encode() in b for p in paths.values()),
                    "unreviewed early diagnostic",
                )
    d = history()[i]
    require(
        not any("miri_ub_report" in m["roles"] for m in original(i)["members"]), "registered diagnostic"
    )
    return dict(
        archive=z.archive_id,
        state="no_bound_failure_receipt",
        checks=0,
        clients=len(codes),
        repetitions_as_reported=d["repetitions"],
        evidence=fingerprint(
            [
                codes,
                d["technical_evidence_scope"],
                d["repetition_result"],
                archives_index()[logs.archive_id]["sha256"],
            ]
        ),
    )


def refused(i, z, src):
    target = entries(i)
    programs = {}
    for doc in PROJECTS[i]:
        d = "harness/" + doc["original_package"]
        roots = {"old": d, "reference": d[:-3] + "new"}
        code, bindings = compare_projects(i, src, roots, allow_unlocked=i == "A-073")
        require(
            sha(read(src, d + "/Cargo.toml")) == doc["original_manifest_sha256"]
            and bindings["old"]["pin"] == (doc["lock_sha256"] or ""),
            "changed project",
        )
        for file, h in code.items():
            if h in target:
                programs[h] = (PurePosixPath(file).stem, roots, bindings)
    require(set(programs) == target, "incomplete inventory")
    rows = defaultdict(dict)
    for q in original(i)["members"]:
        if q["artifact_id"] != z.archive_id or "raw_run_log" not in q["roles"]:
            continue
        n = q["member"]
        b = read(z, n)
        require(sha(b) == q["sha256"], "changed log")
        for h, (name, roots, bindings) in programs.items():
            if not ran(b, {name: h}):
                continue
            arms = [s for s in SIDES if PurePosixPath(roots[s]).name.encode() in b]
            if not arms:
                continue
            (s,) = arms
            profile = next(k for k in ("debug", "release") if n.endswith(k + ".log"))
            code, stamp = status(z, n)
            info = log_class(b)
            require(
                info["miri"]
                and code == 1
                and (s, profile) not in rows[h]
                and (info["ub"] if s == "old" else (not info["ub"] and re.search(rb"error\[E\d+\]", b))),
                "unresolved historical outcome",
            )
            rows[h][s, profile] = [stamp, q["sha256"]]
    chosen = [h for h, obs in sorted(rows.items()) if any(s == "old" for s, p in obs)]
    require(len(chosen) == (1 if i == "A-073" else 2), "different target count")
    out = []
    for client in chosen:
        v = rows[client]
        require(set(v) == {(s, p) for s in SIDES for p in ("debug", "release")}, "missing rejection")
        g = make_goal(
            i,
            len(out) + 1,
            "H83B",
            ["debug", "release"],
            2,
            2,
            "compile_rejection",
            [sorted(v.items()), programs[client], client],
            dict(historical_lock=i != "A-073"),
        )
        out.append(select(i, g, client))
    return out, dict(
        archive=z.archive_id,
        state="compile_rejection",
        checks=len(out),
        historical_lock=i != "A-073",
        nonprimary=len(programs) - len(out),
        evidence=fingerprint([programs, sorted((h, sorted(m.items())) for h, m in rows.items())]),
    )


def existing_map(i):
    goals = registered(i)
    names = defaultdict(set)
    members = original(i)["members"]
    for m in members:
        if m["sha256"] in entries(i):
            names[PurePosixPath(m["member"]).stem].add(m["sha256"])
    if i == "A-074":
        diag = {
            m["sha256"]: m
            for m in members
            if "miri_ub_report" in m["roles"]
            and m["artifact_id"] == arcname(364)
            and "-ub-" in m["member"]
        }
        observed = Counter()
        for h, m in diag.items():
            log = blob(h)
            (key,) = {
                d for key, ds in names.items() if key in m["member"] and ran(log, {key: key}) for d in ds
            }
            require(log_class(log)["ub"], "different role")
            observed[key] += 1
        selected = sorted(observed)
        require(len(selected) == 2 and set(observed.values()) == {4}, "lost target")
    elif i == "A-029":
        skip = history()[i]["runtime_evidence"]["three_input_probe_log_sha256"]
        diag = {m["sha256"] for m in members if "miri_ub_report" in m["roles"] and m["sha256"] != skip}
        selected = sorted(
            {d for h in diag for name, ds in names.items() if ran(blob(h), {name: name}) for d in ds}
        )
        require(
            len(diag) == 2 and len(selected) == 1 and all(log_class(blob(h))["ub"] for h in diag),
            "incorrect primary pair",
        )
    elif i in ("A-019", "A-076"):
        selected = sorted(entries(i))
    else:
        rows, k = resolve(i)
        require(len(rows) == len(goals), "lost historical test")
        selected = []
        for g, r in zip(goals, rows):
            require(
                (r[1], r[2], r[4]) == (g["configurations"], g["old_records"], g["reference_records"]),
                "different test scope",
            )
            if r[0] in entries(i):
                selected.append(r[0])
            else:
                (client,) = names[r[0]]
                selected.append(client)
    require(len(set(selected)) == len(selected) == len(goals) > 0, "ambiguous scope")
    return [select(i, g, c) for g, c in zip(goals, selected)]


def collect83():
    items, notes = {}, {}
    for i, k in MOVED.items():
        with archive(k) as z:
            items[i], notes[i] = relocated(i, z)
    with archive(381) as src, archive(377) as z:
        for i in NO_LOG:
            notes[i] = no_logs(i, src, z)
        for i in LOCKED_REJECTION:
            items[i], notes[i] = refused(i, z, src)
        for i in EARLY_ABORT:
            goals, d = early(i, z, src, history()[i])
            require(
                goals == get(78, "added.json")[i] and d["reference"] == "program_abort", "changed outcome"
            )
            (client,) = entries(i)
            items[i] = [select(i, goals[0], client)]
            notes[i] = dict(
                state="defined_abort", checks=1, archive=z.archive_id, evidence=fingerprint(d)
            )
    for i in PRIOR:
        mapped = existing_map(i)
        gs = [g for g, s in mapped]
        classes = Counter(g["reference"] for g in gs)
        gaps = sum(g["missing_process"] for g in gs)
        require(
            gaps == int(i == "A-076")
            and set(classes) <= {"defined_abort", "compile_rejection", "diagnostic_unresolved"},
            "unrecognized result",
        )
        outcome = (
            "missing_process" if gaps else "mixed_diagnostic" if len(classes) > 1 else gs[0]["reference"]
        )
        notes[i] = dict(
            state=outcome,
            archive=gs[0]["origin"],
            outcomes=dict(classes),
            checks=len(gs),
            evidence=fingerprint(mapped),
            missing=gaps,
        )
        if not gaps:
            items[i] = mapped
    return items, notes
