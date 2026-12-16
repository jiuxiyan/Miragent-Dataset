"""Reconcile archived interpreter receipts with the selected client's manifest, lock, source and repetitions."""

from embedded_cases import *

CLIENTS = {"A-023": 64, "A-032": 66, "A-048": 68, "A-054": 69}
RECORDS = {"A-023": 18, "A-032": 18, "A-048": 54, "A-054": 45}


def read_jobs(i, z):
    required = {
        "argv",
        "returncode",
        "engine",
        "input_binding_sha256",
        "binary",
        "mode",
        "endpoint",
        "log_sha256",
    }
    loc = {}
    jobs = {}
    for n, d in documents(z):
        if n.endswith(".json"):
            loc[sha(read(z, n))] = n
        for r in nested(d):
            if required <= set(r) and r["mode"] == "miri" and endpoint(i, r) in SIDES:
                jobs[fingerprint(r)] = r
    require(
        len(jobs) == RECORDS[i] and all(q["input_binding_sha256"] in loc for q in jobs.values()),
        "wrong interpreter receipts " + i,
    )
    return jobs, loc


def root_for(i, roots, b, r):
    if i == "A-048":
        matches = [d for d in roots if d.encode() in b]
    else:
        matches = [
            d
            for d in roots
            if any(PurePosixPath(d).name in PurePosixPath(str(s)).parts for s in r["argv"])
        ]
    (d,) = matches
    return d


def selected_file(z, d, r):
    pkg = binding_checks().toml(read(z, d + "/Cargo.toml"))
    bins = [q["path"] for q in pkg.get("bin", []) if q.get("name") == r["binary"]]
    require(len(bins) <= 1, "ambiguous Cargo entry")
    name = bins[0] if bins else "src/bin/" + r["binary"] + ".rs"
    require(name.startswith("src/") and name.endswith(".rs"), "entry outside the archive scope")
    return sha(read(z, d + "/" + name))


def recover_clients(i, z):
    roots = entry_roots(i, z)
    jobs, locations = read_jobs(i, z)
    used = {r["log_sha256"] for r in jobs.values()}
    logs = {
        h: n
        for n in z.index
        if not n.endswith("/")
        and 0 < z.getinfo(n).file_size <= 8 * 1024**2
        and (h := sha(read(z, n))) in used
    }
    release = release_src(i, z)
    info = {}
    observations = defaultdict(lambda: defaultdict(list))
    selected = defaultdict(lambda: defaultdict(set))
    exclusions = Counter()
    for key, r in sorted(jobs.items()):
        require(r["input_binding_before"] is r["input_binding_after"] is True, "input identity changed")
        if r.get("timeout"):
            require(r["returncode"] < 0, "unexpected timeout")
            exclusions["timeout"] += 1
            continue
        if i == "A-032" and r["returncode"] == 66 and r["log_sha256"] == EMPTY:
            exclusions["empty_log"] += 1
            continue
        signature = r["input_binding_sha256"]
        if signature not in info:
            obj = json.loads(read(z, locations[signature]))
            info[signature] = set(obj["files"].values()) | set(obj.get("continuation_files", {}).values())
        b = read(z, logs[r["log_sha256"]])
        d = root_for(i, roots, b, r)
        client = selected_file(z, d, r)
        if client not in roots[d].values():
            if log_class(b)["ub"]:
                require(i == "A-023" and client not in info[signature], "unknown target")
                exclusions["different_revision"] += 1
            else:
                exclusions["other_test"] += 1
            continue
        if r["returncode"] not in (0, 1):
            require((i, r["returncode"]) in {("A-032", 66), ("A-048", 101)}, "unknown continuation")
            exclusions["other_attempt"] += 1
            continue
        require(
            {sha(read(z, d + "/" + f)) for f in ("Cargo.toml", "Cargo.lock")} | {client}
            <= info[signature],
            "target identity not present in preserved input",
        )
        side = endpoint(i, r)
        st = log_class(b)
        require(
            st["miri"]
            and b"/release/" in b
            and b"/debug/" not in b
            and r["engine"] in ("sb", "tb")
            and type(r["seed"]) is int,
            "not a known configuration",
        )
        mode = "release-" + r["engine"].upper() + "-seed" + str(r["seed"])
        if side == "old":
            require(st["ub"] and r["returncode"] == 1, "unexpected original outcome")
        else:
            require(
                r["returncode"] == 0
                and not st["ub"]
                and not re.search(
                    rb"(?m)^error(?:\[.*?\])?:|test result: FAILED|unsupported operation", b
                ),
                "not a complete reference run",
            )
            if b"panicked at " in b:
                require(
                    b"catch_unwind" in blob(client) and b"assert" in blob(client), "unexplained panic"
                )
        observations[client, mode][side].append(key)
        selected[client][side].add(d)
    require(len(selected) == (2 if i == "A-054" else 1), "unexpected number of selected tests")
    approved = []
    for client, dirs in sorted(selected.items()):
        require(
            set(dirs) == set(SIDES) and all(len(v) == 1 for v in dirs.values()), "different client root"
        )
        projects = {s: next(iter(k)) for s, k in dirs.items()}
        code, evidence = compare_projects(i, z, projects)
        require(client in code.values(), "missing client")
        scopes = {m: arms for (h, m), arms in observations.items() if h == client}
        require(
            len(scopes) == 6 and all(set(v) == set(SIDES) for v in scopes.values()),
            "incomplete paired observations",
        )
        old, new = [sum(len(pair[s]) for pair in scopes.values()) for s in SIDES]
        goal = make_goal(
            i,
            len(approved) + 1,
            "H81C",
            sorted(scopes),
            old,
            new,
            "normal",
            [archives_index()[z.archive_id]["sha256"], client, evidence, fingerprint(release), scopes],
        )
        approved.append(
            (
                goal,
                dict(
                    client=client,
                    selector=fingerprint([i, goal["goal"], client]),
                    route="H81C",
                    index_role=True,
                ),
            )
        )
    return approved, dict(
        archive=z.archive_id,
        state="normal",
        observations=len(jobs),
        checks=len(approved),
        auxiliary=sum(exclusions.values()),
        details=dict(exclusions),
    )


def collect_clients():
    data = {}
    audit = {}
    for i, k in CLIENTS.items():
        with archive(k) as z:
            data[i], audit[i] = recover_clients(i, z)
    return data, audit


if __name__ == "__main__":
    print(collect_clients()[1])
