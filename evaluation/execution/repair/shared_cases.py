"""Bind records in a cumulative archive. Use original project locks and report references as primary keys."""

from individual import *
from defined_scope import by_hash

SHARED = {"A-006": 132, "A-031": 60, "A-071": 101, "A-097": 36, "A-108": 94, "A-106": 9, "A-109": 9}


class Delivery:
    def __init__(self, z):
        self.z = z
        self.loc = by_hash(z)
        self.archive = z.archive_id
        self.origin = history()
        self.manifests = defaultdict(list)
        for n in z.index:
            if n.endswith("/Cargo.toml"):
                self.manifests[sha(read(z, n))].append(n[:-11])

    def raw(self, h):
        require(HASH.fullmatch(h) and (h == EMPTY or h in self.loc), "missing archival object")
        return read(self.z, self.loc[h]) if h != EMPTY else b""

    def report(self, name, h=None):
        (n,) = [n for n in self.z.index if n.endswith(name)]
        raw = read(self.z, n)
        require(not h or sha(raw) == h, "wrong archived record")
        return json.loads(raw)

    def audits(self, i):
        for n, h in self.origin[i]["runtime_evidence"]["bound_audits"].items():
            if not any(k.endswith(n) for k in self.z.index):
                continue
            try:
                v = self.report(n, h)
            except (UnicodeError, json.JSONDecodeError):
                continue
            if type(v) is dict:
                yield v

    def roots(self, i):
        roots = defaultdict(lambda: defaultdict(list))
        z = self.z
        for q in original(i)["projects"]:
            side = q["binding"]
            if side not in SIDES or q["lock_state"] != "linked":
                continue
            for d in self.manifests[q["manifest_sha256"]]:
                if (
                    d + "/Cargo.lock" not in z.index
                    or sha(read(z, d + "/Cargo.lock")) != q["lock_sha256"]
                ):
                    continue
                arm, code, *_ = binding_checks().project(z, d, TASKS[i])
                require(arm == side, "release scope drift")
                roots[fingerprint(code)][side].append(d)
        return roots

    def pair(self, i):
        z = self.z
        candidates = [q for q in self.roots(i).values() if set(q) == set(SIDES)]
        (chosen,) = candidates
        paths = {s: next(iter(chosen[s])) for s in SIDES}
        require(all(len(chosen[s]) == 1 for s in SIDES), "ambiguous client project")
        code, proof = compare_projects(i, z, paths)
        doc = binding_checks().toml(read(z, paths["old"] + "/Cargo.toml"))
        names = {}
        for k, v in code.items():
            stem = PurePosixPath(k).stem
            require(stem not in names or names[stem] == v, "ambiguous input basename")
            names[stem] = v
        for spec in doc.get("bin", []):
            if spec.get("path") in code:
                names[spec["name"]] = code[spec["path"]]
        pins = entries(i) & set(code.values())
        require(pins, "no original client in project")
        return paths, code, names, pins, proof


def ran(b, names):
    tail = [s.rstrip() for s in b.splitlines() if b"cargo-miri runner " in s]
    return {h for n, h in names.items() if any(s.endswith(b"/" + n.encode() + bytes([96])) for s in tail)}


def matrix(d, i):
    evidence = d.origin[i]["runtime_evidence"]
    if i in ("A-006", "A-031"):
        report = d.report(evidence["matrix_report"])
        require(
            report["case_id"] == TASKS[i]["case_id"]
            and report["counts"]["interpreter_executions"] == SHARED[i]
            and report["counts"]["pass"] == evidence["pass"]
            and report["counts"]["target_ub"] == evidence["target_ub"]
            and report["counts"]["other_failure"] == 0,
            "incomplete validation",
        )
        require(
            report["all_checks_passed"]
            or (
                i == "A-006"
                and report["matrix_completed"]
                and evidence["non_matrix_completed_outputs_without_exit_codes"] == 2
            ),
            "unresolved primary measurement",
        )
        return report["records"]
    if i in ("A-071", "A-102"):
        report = d.report(evidence["report"])
        require(
            report["all_checks_passed"] and report["outcome_counts"] == evidence["outcomes"],
            "incorrect outcome counts",
        )
        (records,) = [
            q for q in report.values() if type(q) is list and len(q) == evidence["logical_executions"]
        ]
        return records
    if i == "A-097":
        (report,) = [q for q in d.audits(i) if "target_matrix_cells" in q]
        require(
            report["target_matrix_by_endpoint"] == evidence["primary_target_matrix"]
            and report["primary_target_complete_cells_verified"],
            "incomplete primary matrix",
        )
        return report["target_matrix_cells"]
    if i == "A-108":
        reports = [d.report(n)["records"] for n in evidence["matrix_reports"]]
        (result,) = [r for r in reports if len(r) == evidence["miri"]["completed"]]
        require(evidence["independent_audit_sha256"] in d.loc, "missing audit")
        return result
    (job,) = [
        obj["jobs"] for obj in d.audits(i) if len(obj.get("jobs", [])) == 9 and "engine" in obj["jobs"][0]
    ]
    return job


def status_ok(raw, r, side, i, client):
    info = log_class(raw)
    require(
        info["miri"]
        and not re.search(rb"(?i)unsupported operation|test result: FAILED|could not compile", raw)
        and r["exit_code"] == int(side == "old")
        and info["ub"] == (side == "old")
        and not r.get("timed_out")
        and r.get("reached_runtime", True)
        and r.get("program_or_test_started", True)
        and r.get("interpreter_entered", True)
        and r.get("interpreter_started", True),
        "unexpected outcome " + i,
    )
    if side == "reference" and info["error"]:
        require(
            b"panicked at " in raw
            and b"catch_unwind" in blob(client)
            and not re.search(rb"(?m)^error(?:\[[^]]+\])?:", raw)
            and (r.get("success_marker_present") or r.get("caught_unwind")),
            "unexplained diagnostic " + i,
        )


def paired(i, d):
    _, code, names, pins, projects = d.pair(i)
    records = matrix(d, i)
    require(len(records) == SHARED[i], "incorrect number of observations")
    observed = defaultdict(dict)
    modes = defaultdict(set)
    for q in records:
        s = endpoint(i, q)
        if s not in SIDES:
            continue
        h = q.get("log_sha256") or q.get("sha256") or q.get("stderr_sha256")
        if not h or h == EMPTY:
            continue
        raw = d.raw(h)
        label = ran(raw, names) & pins
        if not label:
            continue
        (entry,) = label
        r = q
        if i == "A-071":
            r = json.loads(d.raw(q["receipt_sha256"]))
            if "features" in r:
                require(q["features"] == r["features"], "changed feature selection")
            else:
                require(
                    q["features"] == []
                    and type(r["command"]) is list
                    and not any(
                        key in str(r["command"])
                        for key in ("--features", "--no-default-features", "--all-features")
                    )
                    and r["source_hashes"] == q["source_hashes_recomputed"],
                    "unverified default selection",
                )
            require(
                all(
                    q[k] == r[k]
                    for k in ("profile", "mode", "endpoint", "program", "repetition", "log_sha256")
                )
                and entry in q["source_hashes_recomputed"].values(),
                "feature or input drift",
            )
            require(q["expected_v2_matched"], "different reference")
        if i in ("A-106", "A-109"):
            if r["engine"] == "native":
                continue
            require(
                r["engine"] in ("miri-tb", "miri-sb")
                and r["miri_undefined_behavior"] == (s == "old")
                and len(d.raw(q["stdout_sha256"])) == r["stdout_bytes"]
                and len(raw) == r["stderr_bytes"],
                "wrong engine receipt",
            )
            profile = "release" if b"/release/" in raw else "dev"
            model = r["engine"][5:].upper()
            rep = 1
        else:
            model = (r.get("model") or r.get("mode")).upper()
            profile = r["profile"]
            rep = r["repetition"]
        require(
            model in ("TB", "SB")
            and profile in ("release", "dev")
            and (b"/release/" if profile == "release" else b"/debug/") in raw,
            "profile mismatch",
        )
        mode = profile + "-" + model
        if i == "A-071":
            mode += "-features" if q["features"] else "-default"
        status_ok(raw, r, s, i, entry)
        cell = observed[entry, mode, rep]
        require(s not in cell, "repeated source and configuration")
        cell[s] = fingerprint([q, r, h])
        modes[entry].add(mode)
    require(len(modes) == 1 and all(set(v) == set(SIDES) for v in observed.values()), "missing pair " + i)
    (entry,) = modes
    n = len(observed)
    expect = 2 if i in ("A-106", "A-109") else 14 if i == "A-071" else 12
    require(
        n == expect and len(modes[entry]) == (2 if expect == 2 else 6 if expect == 14 else 4),
        "missing original trials " + i + " " + str(n),
    )
    goal = make_goal(
        i,
        1,
        "H82M",
        sorted(modes[entry]),
        n,
        n,
        "normal",
        [
            entry,
            projects,
            sorted(observed.items()),
            fingerprint(records),
            fingerprint(d.origin[i]["runtime_evidence"]),
        ],
    )
    selected = dict(
        client=entry, selector=fingerprint([i, goal["goal"], entry]), route="H82M", index_role=True
    )
    return [(goal, selected)], dict(
        archive=d.archive,
        state="normal",
        checks=1,
        observations=len(records),
        auxiliary=len(records) - 2 * n,
        paired=n,
    )


LABELLED = ("A-047", "A-049", "A-099", "A-114")


def named_client(i, d):
    z = d.z
    paths, _, names, pins, projects = d.pair(i)
    rec = d.origin[i]
    (client,) = [sha(read(z, n)) for n in z.index if n.endswith(rec["artifact_poc_path"])]
    require(client in pins and sha(blob(client)) == client, "archived entry does not match declared file")
    (label,) = [n for n, h in names.items() if h == client]
    selected = {}
    modes = Counter()

    def observe(n, s, model, turn, code, proof):
        b = read(z, n)
        rc = int(code)
        require(
            rc == int(s == "old")
            and log_class(b)["ub"] == bool(rc)
            and b"/debug/" in b
            and label.encode() in b
            and log_class(b)["miri"],
            "execution role mismatch",
        )
        if s == "reference":
            require(
                re.search(rb"test result: ok\. [1-9]\d* passed; 0 failed;", b)
                and not log_class(b)["error"],
                "unclean release",
            )
        require(
            (s, model, turn) not in selected and all(p[0] != n for p in selected.values()),
            "duplicate execution",
        )
        selected[s, model, turn] = (n, sha(b), proof, rc)
        modes[model] += 1

    if i == "A-114":
        summary = d.report(rec["artifact_validation_audit"])
        require(
            summary["primary_repetitions_per_release"] == 3 and len(summary["miri_runs"]) == 10,
            "changed matrix scope",
        )
        for r in summary["miri_runs"]:
            require(r["case_id"] == rec["case_id"], "different case")
            if r["test"] != label:
                require(not r["miri_ub"] and r["exit_code"] == 0, "different register")
                continue
            mode = "TB" if "tree" in r["model"].lower() else "SB" if "stack" in r["model"].lower() else ""
            (n,) = [n for n in z.index if n.endswith(r["log"])]
            require(
                mode
                and status(z, n)[0] == r["exit_code"]
                and sha(read(z, n)) == r["log_sha256"]
                and len(read(z, n)) == r["log_bytes"]
                and r["miri_ub"] == bool(r["exit_code"]),
                "incorrect status",
            )
            observe(n, endpoint(i, r), mode, r["repetition"] or 1, r["exit_code"], fingerprint(r))
        require(modes == {"TB": 6, "SB": 2}, "lost comparison")
    else:
        tag = TASKS[i]["case_id"]
        assigned = [n for n in z.index if tag in n]
        for f in sorted(n for n in assigned if n.endswith(".tsv")):
            p = PurePosixPath(f)
            tree = "tree" in p.name.lower()
            data = read(z, f)
            rows = list(csv.reader(io.StringIO(data.decode()), delimiter="\t"))
            require(len(rows) == 6 and all(len(q) == 3 for q in rows), "incorrect split run status")
            for turn, ver, code in rows:
                s = match_version(i, ver)
                require(s in SIDES and turn in ("1", "2", "3"), "wrong version")

                def accepted(n):
                    path = PurePosixPath(n)
                    if path.parent != p.parent or not n.endswith("-" + ver + ".log"):
                        return False
                    prefix = path.stem[: -len(ver) - 1]
                    return re.findall(r"\d+", prefix) == [turn] and ("tree" in prefix.lower()) == tree

                (name,) = [n for n in assigned if accepted(n)]
                observe(name, s, "TB" if tree else "default", int(turn), code, sha(data))
        require(
            modes == ({"TB": 6} if i == "A-099" else {"TB": 6, "default": 6}), "wrong repetition count"
        )
    require(
        {k[1:] for k in selected if k[0] == "old"} == {k[1:] for k in selected if k[0] == "reference"},
        "incomplete arm",
    )
    goal = make_goal(
        i,
        1,
        "H82T",
        sorted("dev-" + m for m in modes),
        len(selected) // 2,
        len(selected) // 2,
        "normal",
        [client, projects, sorted(selected.items()), archives_index()[d.archive]["sha256"]],
    )
    details = dict(
        client=client, selector=fingerprint([i, goal["goal"], client]), route="H82T", index_role=True
    )
    return [(goal, details)], dict(
        archive=d.archive, state="normal", checks=1, observations=len(selected), auxiliary=0
    )


PRIMARY = ("A-024", "A-055", "A-089", "A-112")


def primary_input(i, d):
    import tarfile
    from catalog import archives

    z = d.z
    t = TASKS[i]
    desc = d.origin[i]
    h = desc.get("sanitized_trigger_sha256") or desc.get("repair_input_trigger_sha256")
    require(h in entries(i) and sha(blob(h)) == h, "wrong declared input")

    def getdoc(label):
        return d.report(desc["audits"][label])

    expected = 3
    profile = "release" if i in ("A-024", "A-112") else "dev"
    selected = defaultdict(dict)
    extra = {}
    labels = {}

    def check(client, tag, side, mode, rep, code, digest, doc):
        require(
            mode in ("sb", "tb")
            and side in SIDES
            and code == int(side == "old")
            and doc["matched"] is True,
            "job did not match verified outcome",
        )
        b = d.raw(digest)
        require(
            log_class(b)["ub"] == bool(code)
            and log_class(b)["miri"]
            and (b"/debug/" if profile == "dev" else b"/release/") in b,
            "wrong configuration",
        )
        if side == "reference":
            require(
                not re.search(rb"(?m)^error(?:\[.*?\])?:|test result: FAILED|unsupported operation", b),
                "unclean reference",
            )
            if b"panicked at " in b:
                require(
                    i == "A-112"
                    and b"catch_unwind" in blob(client)
                    and doc["expected"] == doc["outcome"],
                    "unknown reference panic",
                )
        require(labels.setdefault(tag, client) == client, "substituted test")
        key = (side, mode, rep)
        require(key not in selected[tag], "duplicate")
        selected[tag][key] = fingerprint([doc, digest])

    if i == "A-112":
        report = d.report(desc["validation_evidence"])
        (docs,) = [p for p in z.index if p.endswith("/" + report["neutral_repair_input_final"])]
        q = json.loads(read(z, docs))
        audit = d.report(desc["source_audit"])
        require(
            all(t[k] in json.dumps(audit) for k in ("source_sha256", "reference_sha256"))
            and audit["repair_input_trigger_sha256"] == h == q["trigger_sha256"]
            and q["old_crate_sha256"] == t["source_sha256"]
            and q["case_id"] == t["case_id"]
            and q["count"] == len(q["runs"]) == 28
            and q["all_expected_matched"]
            and q["both_entries_old_ub_new_clean_native_tb_sb"]
            and q["miri_repetitions_per_entry_mode"] == 3,
            "wrong two-entry matrix",
        )
        for r in q["runs"]:
            if r["mode"] == "native":
                continue
            s = endpoint(i, r)
            require(
                r["version"] == t["version" if s == "old" else "reference_endpoint"] and r["isolated"],
                "wrong endpoint",
            )
            check(h, r["entry"], s, r["mode"], r["repeat"], r["exit"], r["sha256"], r)
        require(len(selected) == 2, "lost second entry")
        commitment = fingerprint([q, report, audit])
        count = 28
    else:
        _, code, names, pins, projects = d.pair(i)
        closure = getdoc("closure")
        require(
            not closure["issues"]
            and all(t[k] in json.dumps(closure) for k in ("source_sha256", "reference_sha256")),
            "incomplete release audit",
        )
        q = getdoc("repair_input")
        require(h in q["file_sha256"].values(), "sample is not the original input")
        if i == "A-024":
            (f,) = [n for n in z.index if n.endswith(desc["audits"]["matrix"])]
            rows = [json.loads(l) for l in read(z, f).splitlines() if l.strip()]
            require(
                len(rows) == 52
                and closure["canonical_matrix_records"] == 51
                and not closure["log_hash_mismatches"]
                and closure["initial_reset_expectation_disproved"] == 1,
                "incorrect matrix",
            )
            candidates = []
            for r in rows:
                s = endpoint(i, r)
                if s not in SIDES or r["mode"] == "native" or r["diagnostic_only"]:
                    continue
                client = names.get(r["binary"])
                if client not in pins:
                    continue
                b = d.raw(r["sha256"])
                require(
                    client in ran(b, names) and client in json.dumps(closure["harness_file_sha256"]),
                    "different target",
                )
                candidates.append(client)
                check(client, r["binary"], s, r["mode"], r["repeat"], r["exit"], r["sha256"], r)
            require(len(candidates) == 12 and len(set(candidates)) == 1, "incomplete primary comparison")
            extra["input_scope"] = "registered_paired_project"
            count = len(rows)
            commitment = fingerprint([closure, projects, q, rows])
        elif i == "A-055":
            rows = getdoc("repeats")
            require(
                q["source_trigger_identical_to_primary"]
                and h in pins
                and rows["all_matched"]
                and rows["jobs_completed"] == len(rows["rows"]) == 18,
                "different primary evidence",
            )
            hashes = {}
            for s, p, digest in archives(t):
                require(
                    sha(original_bytes(p))
                    == digest
                    == t["source_sha256" if s == "old" else "reference_sha256"],
                    "different release",
                )
                with tarfile.open(p, "r:gz") as tar:
                    hashes[s] = {sha(tar.extractfile(m).read()) for m in tar if m.isfile()}
            for r in rows["rows"]:
                s = endpoint(i, r)
                if s not in SIDES:
                    continue
                require(
                    r["trigger_sha256"] == h
                    and r["endpoint_version"] == t["version" if s == "old" else "reference_endpoint"]
                    and {r["package_error_sha256"], r["package_ptr_sha256"]} <= hashes[s]
                    and ran(d.raw(r["log_sha256"]), names) == {h},
                    "different actual release files",
                )
                check(h, "paired", s, r["mode"], r["repeat"], r["exit_code"], r["log_sha256"], r)
            count = len(rows["rows"])
            extra["subsequent_archive_mismatch"] = True
            commitment = fingerprint([closure, projects, q, rows])
        else:
            fixed = getdoc("repair_input_fixed")
            binding = getdoc("source_binding")
            require(
                binding["all_three_repair_verification_harnesses_match"]
                and binding["exact_sanitized_trigger_sha256"] == h
                and len(q["miri_runs"]) == 2
                and len(fixed["rows"]) == 4
                and q["all_matched"]
                and fixed["all_matched"],
                "unconfirmed evaluation pair",
            )
            expected = 1
            for r in q["miri_runs"]:
                check(h, "single", "old", r["mode"], 1, r["exit"], r["sha256"], r)
            for r in fixed["rows"]:
                require(r["trigger_sha256"] == h, "different input revision")
                if endpoint(i, r) != "reference":
                    continue
                check(h, "single", "reference", r["mode"], 1, r["exit"], r["sha256"], r)
            count = 6
            extra["behavior_variance"] = True
            commitment = fingerprint([closure, projects, q, fixed, binding])
    result = []
    for tag, rows in sorted(selected.items()):
        client = labels[tag]
        require(
            all(
                len([q for q in rows if q[:2] == (s, m)]) == expected for s in SIDES for m in ("sb", "tb")
            )
            and {q[1:] for q in rows if q[0] == "old"} == {q[1:] for q in rows if q[0] == "reference"},
            "unpaired historical repetitions",
        )
        goal = make_goal(
            i,
            len(result) + 1,
            "H82P",
            [profile + "-SB", profile + "-TB"],
            expected * 2,
            expected * 2,
            "normal",
            [client, commitment, sorted(rows.items()), tag],
            extra,
        )
        result.append(
            (
                goal,
                dict(
                    client=client,
                    selector=fingerprint([i, goal["goal"], tag]),
                    route="H82P",
                    index_role=True,
                ),
            )
        )
    require(result, "no target")
    return result, dict(
        archive=d.archive,
        state="normal",
        observations=count,
        checks=len(result),
        auxiliary=count - len(result) * 4 * expected,
        details=extra,
    )
