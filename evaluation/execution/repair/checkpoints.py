"""Reconcile older per-process results and independent archive receipts without unpacking executables."""

from shared_cases import *
from embedded_cases import release_src

PROCESS = {"A-021": 118, "A-085": 121}
REJECTED = {
    "A-079": "specific_compile_rejection_not_Miri_pass",
    "A-081": "specific_E0277_compile_rejection_not_runtime_pass",
}


def records(z, keys):
    return list(
        {fingerprint(q): q for n, doc in documents(z) for q in nested(doc) if keys <= set(q)}.values()
    )


def binaries(i, z):
    pinned = entries(i)
    if i == "A-035":
        receipts = records(z, {"miri_exit_code", "source_archive_sha256", "steps", "completed"})
        require(len(receipts) == 6, "incomplete fresh entry")
        pinned = pinned.intersection(*(set(q["input_sha256"].values()) for q in receipts))
        require(len(pinned) == 1, "ambiguous active entry")
    found = {}
    for n in z.index:
        if not n.endswith(".rs"):
            continue
        k = PurePosixPath(n).stem
        digest = sha(read(z, n))
        if digest not in pinned:
            continue
        require(found.setdefault(k, digest) == digest, "ambiguous binary record")
    return found


def stream(z, loc, r, kind):
    h = r[kind + "_sha256"]
    b = b"" if h == EMPTY else read(z, loc[h])
    require(sha(b) == h and len(b) == r[kind + "_bytes"], "changed original stream")
    return b


def triple(i, observed, expected, support, key, archive_name, total, aux=0):
    result = []
    for client, obs in sorted(observed.items()):
        require(
            client in entries(i)
            and set(obs) == {(s, cfg) for s in (*SIDES, "overlay") for cfg in expected},
            "incomplete three-endpoint observation",
        )
        n = len(expected)
        goal = make_goal(
            i,
            len(result) + 1,
            key,
            sorted(expected),
            n,
            n,
            "normal",
            [support, client, sorted(obs.items())],
            dict(maintenance=n),
        )
        result.append(
            (
                goal,
                dict(
                    client=client,
                    selector=fingerprint([i, goal["goal"], support, client]),
                    route=key,
                    index_role=True,
                ),
            )
        )
    require(len(result) > 0 and total == 3 * len(expected) * len(result) + aux, "wrong result count")
    return result, dict(
        archive=archive_name,
        state="normal",
        observations=total,
        checks=len(result),
        auxiliary=aux,
        maintenance=len(expected) * len(result),
    )


def process(i, z, e, signoff):
    loc = by_hash(z)
    names = binaries(i, z)
    src = release_src(i, z)
    rs = [
        q
        for q in records(
            z, {"exit_code", "input_sha256", "endpoint", "binary", "engine", "stderr_sha256"}
        )
        if q["stderr_sha256"] in loc and (i == "A-085" or "configuration" in q)
    ]
    require(
        e["old_runtime_UB_primary_checks"] == 4
        and e["fixed_runtime_passes"] == 8
        and not e["miri_validation_and_alias_checks_disabled"]
        and e["profile"] == "dev"
        and len(rs) == (62 if i == "A-021" else 36),
        "different process batch",
    )
    expected = {"dev-SB", "dev-TB"}
    if i == "A-085":
        require(
            e["tested_seeds"] == [0, 1] and not e["data_race_or_weak_memory_disabled"],
            "incorrect settings",
        )
        expected = {q + "-seed" + str(seed) for q in expected for seed in e["tested_seeds"]}
    obs = defaultdict(dict)
    params = {}
    for r in rs:
        if r.get("mode") != "miri" or r["binary"] not in names:
            continue
        s = endpoint(i, r)
        client = names[r["binary"]]
        files = set(r["input_sha256"].values())
        require(
            client in files
            and files <= set(loc)
            and (s == "overlay" or set(src[s].values()) <= files)
            and not r["timed_out"]
            and not r["error"]
            and not r["native_negative"]
            and r["inputs_unchanged"],
            "wrong endpoint process",
        )
        out = stream(z, loc, r, "stdout")
        raw = stream(z, loc, r, "stderr")
        data = log_class(raw)
        require(
            data["miri"]
            and b"/debug/" in raw
            and data["ub"] == (s == "old")
            and data["error"] == (s == "old")
            and r["exit_code"] == int(s == "old")
            and ran(raw, names) == {client}
            and out,
            "wrong historical endpoint",
        )
        cfg = "dev-" + r["engine"].upper()
        if i == "A-021":
            require(
                r["rustflags"] == " ".join(e["rustflags"])
                and r["profile"] == e["profile"]
                and not r["miri_validation_and_alias_checks_disabled"]
                and r["executor_unchanged"]
                and r["direct_miri_ub_diagnostic"] == (s == "old")
                and r["semantic_pass"],
                "different settings",
            )
            flags = [r["configuration"], r["miriflags"], r["rustflags"]]
        else:
            require(
                r["read_only_inputs"] and r["lockfile_sha256"] in loc and r["seed"] in e["tested_seeds"],
                "unverified protected inputs",
            )
            cfg += "-seed" + str(r["seed"])
            flags = r["miri_flags"]
        require(params.setdefault(cfg, flags) == flags and (s, cfg) not in obs[client], "settings differ")
        obs[client][s, cfg] = fingerprint(r)
    require(set(obs) == entries(i), "lost registered input")
    return triple(
        i,
        obs,
        expected,
        fingerprint([signoff, params, archives_index()[z.archive_id]["sha256"]]),
        "H82C",
        z.archive_id,
        len(rs),
        len(rs) - 12,
    )


def leak_check(d):
    i = "A-102"
    _, _, names, pins, projects = d.pair(i)
    rs = matrix(d, i)
    states = Counter()
    for r in rs:
        s = endpoint(i, r)
        if s not in SIDES:
            continue
        raw = d.raw(r["log_sha256"])
        if not (ran(raw, names) & pins):
            continue
        q = json.loads(d.raw(r["receipt_sha256"]))
        ignored = r["ignore_leaks"]
        require(
            q["interpreter_started"]
            and q.get("ignore_leaks", False) == ignored
            and ("ignore-leaks" in str(q["MIRIFLAGS"])) == ignored
            and all(
                q[k] == r[k]
                for k in ("profile", "repetition", "endpoint", "mode", "program", "log_sha256")
            )
            and r["observed"] == ("miri_ub" if s == "old" else "pass" if ignored else "leak_only")
            and log_class(raw)["ub"] == (s == "old")
            and q["exit_code"] == int(s == "old" or not ignored),
            "unexpected leak evidence",
        )
        states[s, ignored, r["profile"], r["mode"]] += 1
    require(
        states
        == {
            (s, x, p, m): (1 if s == "reference" and not x else 3)
            for s in SIDES
            for x in (True, False)
            for p in ("dev", "release")
            for m in ("sb", "tb")
        },
        "unverified checks",
    )
    return dict(
        archive=d.archive,
        state="weakened_checks_only",
        checks=0,
        observations=len(rs),
        reference_unmodified_failures=4,
        reference_relaxed_passes=12,
        proof=fingerprint([rs, projects]),
    )


def signed(i, z, e):
    proof = []
    for suffix, h in e["bound_audits"].items():
        (n,) = [k for k in z.index if k.endswith(suffix)]
        require(sha(read(z, n)) == h, "incorrect primary document")
        proof.append(h)
    require(len(proof) > 0, "missing archive cross check")
    return fingerprint([e, sorted(proof), archives_index()[z.archive_id]["sha256"]])


PACKETS = {"A-035": "archive", "A-044": "B071_archive", "A-111": "checkpoint"}
B056 = "a8176204468d9eab9a48529572a2c711c248ba1881b2759178fbbadbe6297536"


def paired_packet(i, parent, origin):
    e = origin[i]["runtime_evidence"]
    if i == "A-012":
        options = {
            sha(b): b
            for n in parent.index
            if n.endswith(".zip") and "056" in n and parent.getinfo(n).file_size > 100000
            for b in [read(parent, n)]
        }
        require(set(options) == {B056}, "wrong batch B056")
        raw = options[B056]
    else:
        (n,) = [n for n in parent.index if n.endswith(e[PACKETS[i]])]
        raw = read(parent, n)
    pins = [TASKS[i][k] for k in ("source_sha256", "reference_sha256")]
    require(all(p in json.dumps(origin[i]["package_releases"]) for p in pins), "wrong source pair")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        z.index = Counter(z.namelist())
        z.archive_id = parent.archive_id
        require(
            len(z.index) < 5000
            and max(z.index.values()) == 1
            and sum(q.file_size for q in z.infolist()) < 256 * 1024**2,
            "unbounded checkpoint",
        )
        loc = by_hash(z)
        names = binaries(i, z)
        (client,) = set(names.values())
        results = defaultdict(dict)
        profile = "dev" if i == "A-012" else "release"
        seed = 1 if i == "A-012" else e["seed"] if i == "A-035" else None

        def config(label):
            return profile + "-" + label.upper() + ("-seed" + str(seed) if seed is not None else "")

        expected = {config(m) for m in ("sb", "tb")}

        def add(s, engine, q, err, support):
            info = log_class(err)
            require(
                info["miri"]
                and info["ub"] == (s == "old")
                and q["exit_code"] == int(s == "old")
                and ran(err, names) == {client}
                and (b"/debug/" if profile == "dev" else b"/release/") in err
                and not q["error"]
                and not q["timed_out"]
                and not re.search(
                    rb"(?i)unsupported operation|test result: FAILED|could not compile", err
                ),
                "different execution",
            )
            if s != "old":
                require(not re.search(rb"(?m)^error(?:\[[^]]+\])?:", err), "additional failure")
                if info["error"]:
                    require(
                        i in ("A-035", "A-044")
                        and err.count(b"panicked at") == 1
                        and b"catch_unwind" in read(z, loc[client]),
                        "unexpected panic",
                    )
            key = (s, config(engine))
            require(key not in results[client], "ambiguous exercise")
            results[client][key] = fingerprint([q, support])

        if i == "A-035":
            require(
                not e["Miri_checks_disabled"]
                and e["B061_fresh_entry_Miri_runs"] == 6
                and e["B061_aggregate_final_receipt_available"]
                and e["profile"] == profile,
                "entry scope",
            )
            for r in records(z, {"miri_exit_code", "source_archive_sha256", "steps", "completed"}):
                s = endpoint(i, r)
                q = r["steps"][-1]
                require(
                    r["completed"]
                    and r["inputs_unchanged"]
                    and r["toolchain_unchanged"]
                    and r["package_source_unchanged_after_overlay"]
                    and r["source_archive_sha256"] == pins[int(s == "reference")]
                    and (s == "old" or r["fixed_endpoint_passed"])
                    and r["miri_exit_code"] == q["exit_code"]
                    and client in r["input_sha256"].values()
                    and set(r["input_sha256"].values()) <= set(loc)
                    and str(seed) in r["effective_miriflags"]
                    and r["rustflags"] == e["rustflags"]
                    and ("tree-borrows" in r["effective_miriflags"]) == (r["engine"] == "tb"),
                    "different builder",
                )
                stream(z, loc, q, "stdout")
                add(s, r["engine"], q, stream(z, loc, q, "stderr"), r)
        elif i == "A-012":
            src = release_src(i, z)
            require(
                e["B056_fixed_trigger_passes"] == 4 and not e["Miri_checks_disabled"], "unexpected batch"
            )
            for r in records(
                z, {"engine", "exit_code", "endpoint", "mode", "binary", "receipt_sha256", "job"}
            ):
                if r["binary"] not in names or r["mode"] != "miri":
                    continue
                q = json.loads(read(z, loc[r["receipt_sha256"]]))
                s = endpoint(i, r)
                require(
                    all(
                        q[k] == r[k] for k in ("engine", "exit_code", "endpoint", "mode", "binary", "job")
                    )
                    and q["seed"] == seed
                    and q["pre_inputs"] == q["post_inputs"]
                    and q["inputs_unchanged"]
                    and q["inputs_acceptable"]
                    and q["toolchain_unchanged"]
                    and q["runtime_started"]
                    and q["undefined_behavior"] == (s == "old")
                    and q["marker_seen"] == (s != "old")
                    and q["evaluation"]["passed"]
                    and q["evaluation"]["behavior_matches_expected"]
                    and not q["gate_errors"]
                    and not q["boundary_errors"]
                    and client in json.dumps(q["pre_inputs"]["harness"])
                    and all(v in json.dumps(q["pre_inputs"]["package"]) for v in src.get(s, {}).values()),
                    "different measured inputs",
                )
                stream(z, loc, q, "stdout")
                add(s, r["engine"], q, stream(z, loc, q, "stderr"), r)
        else:
            (rows,) = [
                d["rows"]
                for n, d in documents(z)
                if type(d) is dict
                and d.get("all_match_expected")
                and len(d["rows"]) == 6
                and all(q.get("binary") in names for q in d["rows"])
            ]
            require(
                (
                    i == "A-111"
                    and e["entry_v3"]["Miri_executions"] == 6
                    and e["entry_v3"]["fixed_passes"] == 4
                )
                or (
                    i == "A-044"
                    and e["B071_fresh_entry_Miri_runs"] == 6
                    and not e["Miri_checks_disabled"]
                ),
                "wrong fresh-entry scope",
            )
            require(
                any(
                    r["package_sha256"] == pins[0] and r["trigger_sha256"] == client
                    for r in records(z, {"package_sha256", "trigger_sha256", "allowed_input"})
                ),
                "missing original package and client policy",
            )
            for r in rows:
                q = json.loads(read(z, loc[r["receipt_sha256"]]))
                s = endpoint(i, r)
                require(
                    q["job"] == r["job"]
                    and r["profile"] == profile
                    and r["matches_expected"]
                    and r["mode"] == "miri"
                    and not r["timed_out"]
                    and not r.get("compile_error")
                    and r.get("target_UB", r.get("UB_observed")) == (s == "old")
                    and q["command_files_unchanged"]
                    and r["exit_code"] == q["exit_code"],
                    "unconfirmed observation",
                )
                for meta in q["streams"].values():
                    require(meta["bytes"] == len(read(z, loc[meta["sha256"]])), "changed stream")
                if i == "A-044":
                    require(
                        r["SB_input_metadata_TB_overridden_for_evaluator"] == (r["engine"] == "sb"),
                        "wrong evaluator mode",
                    )
                else:
                    require(
                        len(r["raw_markers"]) == (1 if s == "old" else 2), "missing completion marker"
                    )
                add(s, r["engine"], q, read(z, loc[q["streams"]["stderr"]["sha256"]]), r)
        return triple(i, results, expected, fingerprint([sha(raw), pins, e]), "H82Z", z.archive_id, 6)


def collect82():
    more = {}
    notes = {}
    with archive(37) as z:
        d = Delivery(z)
        for family, func in ((SHARED, paired), (LABELLED, named_client), (PRIMARY, primary_input)):
            for i in family:
                more[i], notes[i] = func(i, d)
        notes["A-102"] = leak_check(d)
        origin = d.origin
        del d
    with archive(63) as z:
        for i in [*REJECTED, *PROCESS]:
            e = origin[i]["runtime_evidence"]
            proof = signed(i, z, e)
            if i in REJECTED:
                require(e["fixed_negative_result"] == REJECTED[i], "new reference verdict")
                notes[i] = dict(archive=z.archive_id, state="compile_rejection", checks=0, proof=proof)
            else:
                with archive(PROCESS[i]) as a:
                    more[i], notes[i] = process(i, a, e, proof)
        for i in [*PACKETS, "A-012"]:
            more[i], notes[i] = paired_packet(i, z, origin)
    return more, notes
