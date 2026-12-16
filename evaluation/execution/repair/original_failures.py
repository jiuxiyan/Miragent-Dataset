"""Match archived failing cases on their original release. No inference of passing reference observations."""

from checkpoints import records, binaries, stream
from embedded_cases import entry_roots
from shared_cases import *
from other_endpoints import REMAIN
from defined_scope import by_hash
from individual import RUNS, split_status, split_streams
from old_endpoints import collect83, existing_map

REPETITIONS = {"A-013": (323, 2), "A-059": (325, 1), "A-090": (331, 1), "A-094": (327, 1)}
COLUMNS = {"A-036": (365, 2), "A-060": (372, 3), "A-080": (374, 3), "A-083": (369, 3)}
STREAMS = {"A-022": 182, "A-061": 171, "A-063": 176, "A-070": 181, "A-072": 177}


def groups(i, route, observations, evidence, annotations=None):
    out = []
    for j, (h, rows) in enumerate(sorted(observations.items()), 1):
        require(bool(rows) and len(h) == 64 and h != EMPTY, "no failure observation")
        configs = sorted(rows)
        total = sum(len(r) for r in rows.values())
        require(
            all(rows[c] and len(set(rows[c])) == len(rows[c]) and " " not in c for c in configs),
            "duplicate or invalid old observation",
        )
        goal = dict(
            a_id=i,
            goal=f"{i}-{route}-{j:02}",
            configurations=" ".join(configs),
            origin=route,
            old_records=total,
            missing_process=0,
            receipt=fingerprint([i, h, rows, evidence, DATA[i]["pair_digest"]]),
            reference="not_used",
            reference_records=0,
        )
        if annotations:
            goal.update(annotations.get(h, {}))
        out.append(
            (
                goal,
                dict(
                    client=h,
                    selector=fingerprint([i, goal["goal"], h, goal["receipt"]]),
                    route=route,
                    index_role=h in entries(i),
                ),
            )
        )
    require(out, "no target")
    return out


def validated(raw, code, profile="debug"):
    c = log_class(raw)
    require(
        c["ub"]
        and c["miri"]
        and code == 1
        and (b"/" + profile.encode() + b"/") in raw
        and not re.search(
            rb"(?i)unsupported operation|could not compile|internal compiler error|timed out", raw
        ),
        "unconfirmed original failure",
    )


def old_roots(i, z):
    t = TASKS[i]
    out = {}
    for d in sorted(entry_roots(i, z)):
        s, code, dep, lock, body = binding_checks().project(z, d, t)
        if i == "A-059":
            require(
                s == "unresolved" and lock is not None and dep.get("default-features") is False,
                "unexpected historical package",
            )
            spec = binding_checks().toml(body)
            require(
                len(spec["dependencies"]) == 1 and not set(spec) & {"patch", "replace"},
                "substituted dependency",
            )
            (pinned,) = [v for v in binding_checks().toml(lock)["package"] if v["name"] == t["crate"]]
            ver = pinned["version"]
            s = match_version(i, ver)
            require(
                s in SIDES and dep["path"].endswith(ver) and "source" not in pinned,
                "incorrect path binding",
            )
            (audit,) = [v for n, v in documents(z) if type(v) is dict and "archive_equivalence" in v]
            require(
                all(
                    t[key] in json.dumps(audit["archives"])
                    for key in ("source_sha256", "reference_sha256")
                )
                and all(audit["harness_source_identical_both_endpoints"].values())
                and all(h in json.dumps(audit["safe_harness_scan"]) for h in entries(i)),
                "wrong package audit",
            )
        if s != "old":
            continue
        require(lock and body and code, "missing project")
        names = {PurePosixPath(name).stem: h for name, h in code.items()}
        spec = binding_checks().toml(body)
        for x in spec.get("bin", []):
            if x.get("path") in code:
                require(
                    names.setdefault(x["name"], code[x["path"]]) == code[x["path"]], "conflicting source"
                )
        out[d] = (names, fingerprint([code, sha(body), sha(lock)]))
    require(out, "no initial release project")
    return out


def repetition(i, z, expected):
    verified, pre = split_status(i, z)
    require(not verified and pre["state"] in ("defined_abort", "compile_rejection"), "pair changed")
    (original,) = old_roots(i, z).values()
    labels, stamp = original
    (report,) = [v for n, v in documents(z) if type(v) is dict and "miri_jobs" in v]
    require(
        report["case_id"] == TASKS[i]["case_id"]
        and report["all_passed"]
        and len(report["results"]) == pre["observations"]
        and report.get("all_expectations_met", True),
        "wrong runtime scope",
    )
    observed = defaultdict(lambda: defaultdict(list))
    for q in report["results"]:
        if "old" not in q["arm"] or "ctrl" in q["arm"] or "legal" in q["arm"]:
            continue
        raw = read(z, q["log"])
        client = labels[q["bin"]]
        require(
            client in entries(i)
            and ran(raw, labels) == {client}
            and q.get("mode", "miri") == "miri"
            and not q.get("weakening")
            and q["sha256"] == sha(raw)
            and status(z, q["log"])[0] == q["rc"],
            "different original trigger",
        )
        validated(raw, q["rc"])
        observed[client]["debug"].append(fingerprint(q))
    require(
        len(observed) == expected
        and sorted(len(v["debug"]) for v in observed.values()) == ([3, 5] if i == "A-013" else [8]),
        "missing repetition",
    )
    return groups(i, "H84R", observed, [stamp, report])


def matrix(i, z, expected):
    roots = old_roots(i, z)
    names = {}
    for d, (labels, sig) in roots.items():
        for name, h in labels.items():
            if h in entries(i):
                require(names.setdefault(name, h) == h, "ambiguous target")
    archives = defaultdict(list)
    for n in z.index:
        if n.endswith(".log"):
            archives[PurePosixPath(n).parent].append(n)
    if i == "A-083":
        (official,) = [r for n, r in documents(z) if type(r) is dict and "rerun_logs_directory" in r]
        require(
            not official["checks_failed"]
            and official["interpreter_ub_cells"] == 6
            and official["compile_gate_cells"] == 6
            and not official["weakening_flags_used"]
            and official["defect_count"] == expected,
            "wrong scope",
        )
        (repeat,) = [
            p for p in archives if p.name == PurePosixPath(official["rerun_logs_directory"]).name
        ]
        (paired,) = [
            p for p in archives if p != repeat and len(archives[p]) == len(archives[repeat]) == 20
        ]
        active = {repeat, paired}
    else:
        active = set(archives)
    require(len(active) == 2, "unexpected set of measured runs")
    rows = defaultdict(lambda: defaultdict(list))
    groups_by = defaultdict(set)
    abort = defaultdict(set)
    for folder in sorted(active):
        for n in sorted(archives[folder]):
            if "-old-" not in n:
                continue
            b = read(z, n)
            rc, rcid = status(z, n)
            result = table_status(b, rc)
            if result == "normal":
                continue
            require(
                result == "runtime_ub" or (i == "A-036" and result == "defined_abort"),
                "unexpected old outcome",
            )
            (h,) = ran(b, names)
            prof = "debug" if b"/debug/" in b else "release"
            require(
                ("/" + prof + "/").encode() in b and folder not in groups_by[h, prof],
                "ambiguous old profile",
            )
            groups_by[h, prof].add(folder)
            if result == "runtime_ub":
                validated(b, rc, prof)
            else:
                abort[h].add(prof)
            rows[h][prof].append(fingerprint([sha(b), rcid, result]))
    require(
        len(rows) == expected
        and all(
            set(v) == {"debug", "release"} and all(len(x) == 2 for x in v.values()) for v in rows.values()
        )
        and all(p == active for p in groups_by.values()),
        "different repetitions",
    )
    require(
        (len(abort) == 1 and list(abort.values()) == [{"debug"}]) if i == "A-036" else not abort,
        "unexpected panic split",
    )
    return groups(
        i,
        "H84L",
        rows,
        [roots, archives_index()[z.archive_id]["sha256"]],
        {h: dict(old_panic_profiles=sorted(flags)) for h, flags in abort.items()},
    )


def initial(i, z):
    loc = by_hash(z)
    ((names, project),) = old_roots(i, z).values()
    auxiliary = {q["sha256"] for q in original(i)["members"] if "functional_test" in q["roles"]}
    obs = defaultdict(lambda: defaultdict(list))
    controls = {}
    rows = records(z, {"log_sha256", "bin", "repetition", "exit_matches"})
    for q in rows:
        if endpoint(i, q) != "old":
            continue
        client = names[q["bin"]]
        b = read(z, loc[q["log_sha256"]])
        require(
            ran(b, names) == {client}
            and q["has_undefined_behavior"]
            and q["exit_matches"]
            and not q["miriflags"]
            and q["expected_exit_status"] == q["exit_status"]
            and (TASKS[i]["crate"] + "-" + TASKS[i]["version"]).encode() in b,
            "incorrect historical binary",
        )
        validated(b, q["exit_status"])
        if client in auxiliary:
            controls[q["repetition"]] = fingerprint(q)
            continue
        require(client in entries(i), "unknown test")
        obs[client]["debug"].append(fingerprint(q))
    require(
        len(obs) == 2 and len(controls) == 3 and all(len(v["debug"]) == 3 for v in obs.values()),
        "incomplete primary scope",
    )
    return groups(i, "H84I", obs, [project, controls, rows])


def streamed(i, z):
    loc = by_hash(z)
    observed = defaultdict(lambda: defaultdict(list))
    selectors = {}
    t = TASKS[i]
    scope = history()[i]["runtime_evidence"]
    for r in records(z, {"stderr_sha256", "returncode"}):
        if r["stderr_sha256"] not in loc:
            continue
        err = read(z, loc[r["stderr_sha256"]])
        if not log_class(err)["ub"]:
            continue
        if i == "A-063":
            if (
                not r.get("project")
                or not r.get("test")
                or "default" not in str(r.get("miriflags", "")).lower()
            ):
                continue
        elif "round" not in r:
            continue
        p = r.get("project") or r.get("cwd") or r.get("project_path")
        (root,) = near(z, p)
        s, code, dep, pin, body = binding_checks().project(z, root, t)
        eligible = set(code.values()) & entries(i)
        if i == "A-063" and (not eligible or s != "old"):
            continue
        require(
            s == "old"
            and pin
            and code
            and binding_checks().toml(body)["package"]["name"].encode() in err
            and PurePosixPath(root).name.encode() in err
            and (r["stdout_sha256"] == EMPTY or r["stdout_sha256"] in loc)
            and len([x for x in err.splitlines() if b"cargo-miri runner " in x]) == 1,
            "wrong original project",
        )
        if eligible:
            (client,) = eligible
        else:
            require(i == "A-022" and len(code) == 1, "unassigned original program")
            (client,) = code.values()
            require(client in loc and sha(read(z, loc[client])) == client, "unknown program")
        flags = str(r.get("miriflags", r.get("MIRIFLAGS", ""))).lower()
        require(
            not any(v in flags for v in ["disable", "ignore", "permissive"])
            and not any(
                r.get(k)
                for k in (
                    "timed_out",
                    "weakening_flags_used",
                    "native_candidate_execution",
                    "native_binary_executed",
                    "compile_only",
                )
            )
            and r.get("matches_expectation", True)
            and r.get("interpreter_only", True)
            and r.get("expected_returncode", 1) == 1,
            "wrong interpreter scope",
        )
        if i == "A-063":
            require(
                "stacked" in flags
                and r["test"].encode() in err
                and r["diagnostic_lines"]
                and not r.get("passed_marker"),
                "missing default-mode diagnostic",
            )
        validated(err, r["returncode"])
        cfg = "debug-TB" if "tree-borrows" in flags else "debug-SB"
        binding = fingerprint(
            [code, sha(pin), sha(body), flags, r.get("rustflags", r.get("RUSTFLAGS", "")), r.get("test")]
        )
        require(selectors.setdefault(client, binding) == binding, "project or settings changed")
        observed[client][cfg].append(fingerprint([r, binding]))
    n = 2 if i == "A-022" else 1
    rounds = 1 if i == "A-063" else 3
    require(
        len(observed) == n
        and all(len(obs) == 1 and len(next(iter(obs.values()))) == rounds for obs in observed.values()),
        "unmatched source scope",
    )
    return groups(
        i,
        "H84P",
        observed,
        [scope, selectors],
        {
            client: dict(
                additional_registered_project=client not in entries(i), default_check_only=i == "A-063"
            )
            for client in observed
        },
    )


def layer(i, z):
    e = history()[i]["runtime_evidence"]
    t = TASKS[i]
    known = {m["sha256"] for m in original(i)["members"] if "miri_ub_report" in m["roles"]}
    loc = by_hash(z)
    require(t["source_sha256"] in loc, "missing initial release")
    observed = defaultdict(lambda: defaultdict(list))
    extra = {}
    label = binaries(i, z)

    def bind(q, arm, client, raw, tag):
        require(
            endpoint(i, q) == "old"
            and client in entries(i)
            and (t["crate"] + "-" + t["version"]).encode() in raw
            and q["exit_code"] == 1
            and not q.get("timed_out")
            and not q.get("timeout")
            and not q.get("error")
            and q.get("reached_runtime", True),
            "different historical observation",
        )
        validated(raw, q["exit_code"])
        observed[client]["debug-" + arm].append(fingerprint([q, tag]))

    rows = [
        q
        for q in records(z, {"endpoint", "engine", "exit_code", "stderr_sha256"})
        if q["stderr_sha256"] in known
    ]
    require(len(rows) == 2, "wrong original count")
    if i == "A-079":
        (differences,) = records(z, {"inherited_B041_old_TB_UB", "old_SB_UB"})
        require(
            differences["old_SB_UB"] == differences["inherited_B041_old_TB_UB"] == 2
            and differences["excluded_unsupported_option_attempts"] == 1,
            "uncovered diagnostic",
        )
        for q in rows:
            raw = read(z, loc[q["stderr_sha256"]])
            (client,) = ran(raw, label)
            require("stack" in q["engine"] and "ub" in q["verdict"].lower(), "wrong mode")
            bind(q, "SB", client, raw, differences)
        (n,) = [n for n in z.index if n.endswith(".zip")]
        with zipfile.ZipFile(io.BytesIO(read(z, n))) as a:
            a.index = Counter(a.namelist())
            files = by_hash(a)
            (audit,) = [d for n, d in documents(a) if type(d) is dict and "miri_flags" in d]
            require(
                audit["all_checks_passed"]
                and "tree-borrows" in str(audit["miri_flags"]).lower()
                and len(audit["runtime_outcomes"]) == 6
                and audit["miri_flag_evidence"],
                "missing parent settings",
            )
            for q in records(
                a, {"endpoint", "engine", "exit_code", "trigger_source_sha256", "stderr_sha256"}
            ):
                if q["exit_code"] != 1:
                    continue
                client = q["trigger_source_sha256"]
                require(
                    "tree" in q["engine"]
                    and q["trigger_source_sha256_matches_preparation"]
                    and q["miri_undefined_behavior_marker"]
                    and not q["unsupported_behavior_marker"]
                    and q["id"] in json.dumps(audit["runtime_outcomes"])
                    and client in files,
                    "missing primary audit",
                )
                bind(q, "TB", client, read(a, files[q["stderr_sha256"]]), audit)
                extra[client] = dict(tree_mode_from_archived_wrapper=True)
        require(set(observed) == entries(i), "missing second entry")
    else:
        require(i == "A-081" and e["old_runtime_UB_primary_checks"] == 2, "wrong endpoint")
        for q in rows:
            files = set(q["input_sha256"].values())
            (client,) = files & entries(i)
            require(
                files <= set(loc)
                and q["source_manifest_sha256"] in loc
                and q["inputs_unchanged"]
                and q["mode"] == "miri"
                and not q["native_negative"],
                "wrong inputs",
            )
            stream(z, loc, q, "stdout")
            bind(q, q["engine"].upper(), client, stream(z, loc, q, "stderr"), q["input_sha256"])
        require(len(observed) == 1, "wrong number of clients")
    require(
        all(
            set(r) == {"debug-TB", "debug-SB"} and all(len(v) == 1 for v in r.values())
            for r in observed.values()
        ),
        "missing configuration",
    )
    return groups(i, "H84C", observed, [e, archives_index()[z.archive_id]["sha256"]], extra)


def unreduced(z):
    i = "A-102"
    d = Delivery(z)
    _, code, names, pins, proof = d.pair(i)
    from shared_cases import matrix as original_matrix
    from checkpoints import leak_check

    summary = leak_check(d)
    obs = defaultdict(lambda: defaultdict(list))
    for q in original_matrix(d, i):
        if q["ignore_leaks"] or endpoint(i, q) != "old":
            continue
        b = d.raw(q["log_sha256"])
        current = ran(b, names) & pins
        if not current:
            continue
        (client,) = current
        receipt = json.loads(d.raw(q["receipt_sha256"]))
        require(
            receipt["interpreter_started"]
            and client in receipt["source_hashes"].values()
            and not receipt.get("ignore_leaks", False)
            and "ignore-leaks" not in str(receipt["MIRIFLAGS"]),
            "only use unchanged controls",
        )
        cfg = q["profile"] + "-" + q["mode"].upper()
        validated(b, receipt["exit_code"], "debug" if q["profile"] == "dev" else "release")
        obs[client][cfg].append(fingerprint(q))
    require(
        len(obs) == 1 and all(len(v) == 4 and all(len(p) == 3 for p in v.values()) for v in obs.values()),
        "unresolved original settings",
    )
    return groups(i, "H84U", obs, [proof, summary])


def process_gap(z):
    """Missing historical status remains missing. Use the raw diagnostic and the other complete configuration."""
    i = "A-076"
    loc = by_hash(z)
    names = binaries(i, z)
    known = {m["sha256"] for m in original(i)["members"] if "miri_ub_report" in m["roles"]}
    rs = [
        r
        for r in records(z, {"endpoint", "engine", "stderr_sha256", "source_sha256", "exit_code"})
        if r["stderr_sha256"] in known
    ]
    checks = [
        r
        for r in records(z, {"independent_verdict", "endpoint", "engine", "stderr_sha256", "exit_code"})
        if r["stderr_sha256"] in known
    ]
    require(len(rs) == len(checks) == 6, "different audit")
    obs = defaultdict(lambda: defaultdict(list))
    missing = {}
    for q in rs:
        (stub,) = [
            r
            for r in checks
            if all(q[k] == r[k] for k in ("endpoint", "engine", "stderr_sha256", "exit_code"))
        ]
        h = q["source_sha256"]
        b = read(z, loc[q["stderr_sha256"]])
        info = log_class(b)
        require(
            q["reached_runtime"]
            and q["miri_undefined_behavior"]
            and not q["native_executed"]
            and endpoint(i, q) == "old"
            and "repro" in stub["independent_verdict"].lower()
            and info["ub"]
            and info["miri"]
            and h in loc
            and h in entries(i)
            and ran(b, names) == {h}
            and b"/debug/" in b
            and (TASKS[i]["crate"] + "-" + TASKS[i]["version"]).encode() in b,
            "unknown primary diagnostic",
        )
        mode = {"miri-tree-borrows": "debug-TB", "miri-default-stacked-borrows": "debug-SB"}[q["engine"]]
        if q["exit_code"] is None:
            require(
                q["timeout"] is None
                and q["missing_process_metadata_note"]
                and q["reused_existing_logs"]
                and not missing,
                "unbound old metadata",
            )
            missing[h] = dict(missing_process=1, unrecorded_old_exit=mode)
        else:
            require(not q["timeout"], "historical timeout")
            validated(b, q["exit_code"])
        obs[h][mode].append(fingerprint([q, stub]))
    require(
        len(missing) == 1
        and set(obs) == entries(i)
        and all(
            set(v) == {"debug-SB", "debug-TB"} and all(len(k) == 1 for k in v.values())
            for v in obs.values()
        ),
        "expected one incomplete profile with complete counterpart",
    )
    return groups(i, "H84M", obs, [history()[i]["runtime_evidence"], existing_map(i)], missing)


def additional():
    items = {}
    for i, (k, n) in {**REPETITIONS, **COLUMNS}.items():
        with archive(k) as z:
            items[i] = (repetition if i in REPETITIONS else matrix)(i, z, n)
    with archive(184) as z:
        items["A-001"] = initial("A-001", z)
    with archive(178) as z:
        items["A-025"] = split_streams("A-025", z)[0]
    for i, k in STREAMS.items():
        with archive(k) as z:
            items[i] = streamed(i, z)
    for i, k in [("A-079", 109), ("A-081", 116)]:
        with archive(k) as z:
            items[i] = layer(i, z)
    with archive(37) as z:
        items["A-102"] = unreduced(z)
    with archive(110) as z:
        items["A-076"] = process_gap(z)
    old, notes = collect83()
    for i, rows in old.items():
        if notes[i]["state"] == "normal":
            continue
        require(i not in items, "duplicate")
        items[i] = rows
    return items
