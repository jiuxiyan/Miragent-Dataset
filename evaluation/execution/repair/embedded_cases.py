"""Verify existing test results recorded inside release trees. No checkout, build, or execution."""

from individual import *
import tarfile

EMBEDDED = {"A-058": 77, "A-088": 149, "A-096": 75, "A-103": 72, "A-104": 71}
COMMON = {"command", "log_sha256", "exit_code"}
SPEC = {
    "A-058": {
        "inputs_unchanged",
        "alias_model",
        "inputs_before",
        "frozen_match_before",
        "test",
        "seed",
        "harness_version",
    },
    "A-088": {"inputs_unchanged", "job", "execution", "timed_out"},
    "A-096": {"inputs_before", "inputs_unchanged", "default_features_no_overrides", "selector", "test"},
    "A-103": {"mode", "name", "test", "inputs_match_frozen_before", "inputs_match_frozen_after"},
    "A-104": {"endpoint", "name", "inputs_match_frozen_before", "inputs_match_frozen_after"},
}
EXPECTED = {"A-058": (54, 2), "A-088": (148, 1), "A-096": (53, 5), "A-103": (18, 2), "A-104": (12, 1)}


def release_src(i, z):
    """Map each published Rust source to its content, ignoring generated products."""
    out = {}
    for s, key in [("old", "source_sha256"), ("reference", "reference_sha256")]:
        pin = TASKS[i][key]
        b = next(read(z, n) for n in z.index if n.endswith(".crate") and sha(read(z, n)) == pin)
        with tarfile.open(fileobj=io.BytesIO(b), mode="r:gz") as tar:
            files = {}
            for m in tar:
                if not m.isfile():
                    continue
                root, sep, k = m.name.partition("/")
                require(sep and k not in files and ".." not in k.split("/"), "noncanonical source")
                if k.startswith("src/") and k.endswith(".rs"):
                    files[k] = sha(tar.extractfile(m).read())
        require(files, "missing package source")
        out[s] = files
    return out


def entry_roots(i, z):
    pins = entries(i)
    result = defaultdict(dict)
    for n in z.index:
        if not n.endswith(".rs") or z.getinfo(n).file_size > 10 * 1024**2:
            continue
        h = sha(read(z, n))
        if h not in pins:
            continue
        root = next((str(p) for p in PurePosixPath(n).parents if str(p) + "/Cargo.toml" in z.index), None)
        if root:
            result[root][n[len(root) + 1 :]] = h
    return result


def releases(i, z):
    src = release_src(i, z)
    candidates = entry_roots(i, z)
    identities = {}
    modified = []
    roots = {}
    for root, tests in candidates.items():
        a = read(z, root + "/Cargo.toml")
        lock = read(z, root + "/Cargo.lock")
        pkg = binding_checks().toml(a)["package"]
        side = endpoint(i, pkg)
        require(side in SIDES and pkg["name"] == TASKS[i]["crate"], "unrecognized package")
        found = {n: sha(read(z, root + "/" + n)) for n in src[side]}
        if found != src[side]:
            require(side == "old", "unknown edited reference")
            modified.append(fingerprint(found))
            continue
        require(side not in identities and len(tests) == len(entries(i)), "different evidence closure")
        roots[side] = tests
        identities[side] = dict(
            manifest=sha(a),
            lock=sha(lock),
            original=fingerprint(found),
            tests=fingerprint(tests),
            archive=TASKS[i]["source_sha256" if side == "old" else "reference_sha256"],
        )
    require(
        set(roots) == set(SIDES) and roots["old"] == roots["reference"] and len(modified) == 1,
        "different clients or unknown third tree",
    )
    lookup = {PurePosixPath(n).stem: h for n, h in roots["old"].items()}
    require(
        len(lookup) == len(roots["old"]) and set(lookup.values()) == entries(i), "ambiguous test member"
    )
    return lookup, identities, modified, roots["old"]


def find_tests(row, job, inputs):
    name = job.get("test", job.get("target"))
    if name in inputs:
        return inputs[name]
    hits = {h for k, h in inputs.items() if k in str(row["command"])}
    if len(hits) == 1:
        return next(iter(hits))
    return None


def observations(i, z):
    tests, identity, modified, paths = releases(i, z)
    logs = raw_files(z)
    required = SPEC[i] | COMMON
    rows = {}
    for n, d in documents(z):
        for v in nested(d):
            if required <= set(v) and v["log_sha256"] in logs:
                rows[fingerprint(v)] = v
    external_count = len(rows)
    if i == "A-058":
        kept = {
            m: r for m, r in rows.items() if all(r["inputs_before"].get(n) == v for n, v in paths.items())
        }
        prior = [r for m, r in rows.items() if m not in kept]
        require(
            len(prior) == 54
            and len({r["harness_version"] for r in prior}) == 1
            and len({r["harness_version"] for r in kept.values()}) == 1
            and len({r["harness_version"] for r in rows.values()}) == 2
            and sum(
                endpoint(i, r) == "reference" and log_class(read(z, logs[r["log_sha256"]]))["ub"]
                for r in prior
            )
            == 6,
            "cannot distinguish test revisions",
        )
        rows = kept
    require(len(rows) == EXPECTED[i][0], "process coverage " + i + " " + str(len(rows)))
    jobs = defaultdict(lambda: defaultdict(list))
    targets = set()
    other = Counter()
    for mark, r in sorted(rows.items()):
        j = r.get("job", r)
        side = endpoint(i, j)
        mode = j.get("mode", "miri" if "miri" in str(r["command"]) else "other")
        if side not in SIDES or mode != "miri":
            other["other_mode_or_tree"] += 1
            continue
        h = find_tests(r, j, tests)
        raw = read(z, logs[r["log_sha256"]])
        require(sha(raw) == r["log_sha256"] and "miri" in str(r["command"]), "unbound process")
        flags = log_class(raw)
        if not h:
            require(not flags["ub"], "unknown adverse test")
            other["other_program"] += 1
            continue
        require(
            not r.get("timed_out")
            and not r.get("leak_check_disabled")
            and all(
                r.get(s, True) is True
                for s in (
                    "inputs_unchanged",
                    "frozen_match_before",
                    "frozen_match_after",
                    "inputs_match_frozen_before",
                    "inputs_match_frozen_after",
                )
            ),
            "non-comparable process",
        )
        if "inputs_before" in r:
            d = r["inputs_before"]
            require(
                d == r["inputs_after"]
                and all(d.get(n) == v for n, v in paths.items())
                and d["Cargo.lock"] == identity[side]["lock"]
                and d["Cargo.toml"] == identity[side]["manifest"],
                "test or package drift " + i,
            )
        profile = {"stacked_borrows": "SB", "tree_borrows": "TB", "miri": "miri"}[
            j.get("model") or j.get("alias_model") or "miri"
        ]
        seed = j.get("seed")
        require(seed is None or type(seed) is int and seed >= 0, "unrecognized seed")
        if seed is not None:
            profile += "-seed" + str(seed)
        if flags["ub"]:
            require(side == "old" and r["exit_code"] == 1 and flags["miri"], "not an old diagnostic")
            targets.add(h)
            state = "flag"
        elif r["exit_code"] == 0 and re.search(rb"test result: ok\. [1-9]\d* passed; 0 failed;", raw):
            require(
                not re.search(rb"(?m)^error(?:\[[^]]+\])?:|test result: FAILED", raw), "contained error"
            )
            state = "handled" if b"panicked at " in raw else "normal"
        else:
            state = "other"
        jobs[h, profile][side].append((state, r["log_sha256"], mark))
    require(len(targets) == EXPECTED[i][1], "unexpected historical targets " + i)
    approved = []
    paired = 0
    for h in sorted(targets):
        match = {}
        for (client, profile), group in sorted(jobs.items()):
            if client != h:
                continue
            require(
                set(group) == set(SIDES)
                and len(group["old"]) == len(group["reference"])
                and {s for s, _, _ in group["old"]} == {"flag"}
                and all(s in ("normal", "handled") for s, _, _ in group["reference"]),
                "mixed result " + i,
            )
            if any(s == "handled" for s, _, _ in group["reference"]):
                require(b"catch_unwind" in blob(h) and b"assert" in blob(h), "unknown handling")
            match[profile] = group
        require(match, "no proof of the matched release")
        paired += sum(len(v["old"]) for v in match.values())
        count = sum(len(v["old"]) for v in match.values())
        number = len(approved) + 1
        goal = make_goal(
            i,
            number,
            "H81E",
            sorted(match),
            count,
            count,
            "normal",
            [z.archive_id, archives_index()[z.archive_id]["sha256"], h, identity, modified, match],
            dict(seed_scopes=len(match), verified_source=True),
        )
        selected = dict(
            client=h, selector=fingerprint([i, goal["goal"], h]), route="H81E", index_role=True
        )
        approved.append((goal, selected))
    return approved, dict(
        archive=z.archive_id,
        state="normal",
        observations=external_count,
        checks=len(approved),
        auxiliary=external_count - 2 * paired,
    )


def collect_embedded():
    data = {}
    stats = {}
    for i, k in EMBEDDED.items():
        with archive(k) as z:
            data[i], stats[i] = observations(i, z)
    return data, stats


if __name__ == "__main__":
    print(collect_embedded()[1])
