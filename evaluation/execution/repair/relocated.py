"""Account for dependency path relocation in the historical process sidecars, without running any package."""

from sidecars import *
from individual import documents
from defined_scope import by_hash

MOVED = {"A-101": 375, "A-116": 376}


def relocated_digest(manifest, dependency, log, receipt):
    """Only replace a single path with a path seen in this process. Preserve all other bytes."""
    old = dependency["path"].encode()
    tail = PurePosixPath(receipt["crate_tree_path"])
    require(
        old.endswith(b"/" + str(tail).encode())
        and manifest.count(old) == 1
        and tail.name
        and ".." not in tail.parts,
        "ambiguous manifest path",
    )
    pattern = (
        rb"(?<![a-zA-Z0-9./-])(/(?:[a-zA-Z0-9_+.-]+/){1,30}"
        + re.escape(tail.name.encode())
        + rb")(?=$|[^a-zA-Z0-9_.-])"
    )
    names = set(re.findall(pattern, log))
    require(
        len(names) == 1 and not {"..", "."} & set(next(iter(names)).decode().split("/")),
        "process did not identify a single dependency",
    )
    (path,) = names
    moved = manifest.replace(old, path, 1)
    expected = receipt["probe_manifest_sha"]
    require(sha(moved) == expected and sha(manifest) != expected, "unexplained manifest change")
    return expected


def relocated(i, z):
    items, details = evaluate(i, z)
    require(
        items == get(77, "added.json")[i] and details["historical_manifest_differs"],
        "previous audit changed",
    )
    clients = bound_code(i, z)
    pairs, matrices = inspect_json(i, z)
    loc = by_hash(z)
    docs = [v for n, v in documents(z) if type(v) is dict]
    (summary,) = [v for v in docs if "trees" in v]
    (authorization,) = [v for v in docs if "cell_plan" in v and "packages" in v]
    (report,) = [v for v in docs if "matrix" in v and "ub_spans" in v]
    require(
        report["matrix"] == matrices[0]
        and report["checks_failed"] == 0
        and len(report["checks"]) == report["checks_total"]
        and all(x["ok"] for x in report["checks"]),
        "missing source audit",
    )
    trees = {v["version"]: v for v in summary["trees"]}
    files = {}
    for s in SIDES:
        t = TASKS[i]
        arm = "old" if s == "old" else "new"
        version = t["version" if s == "old" else "reference_endpoint"]
        pin = t["source_sha256" if s == "old" else "reference_sha256"]
        record = trees[version]
        require(record.get("archive_sha256", record.get("crate_sha256")) == pin, "wrong release tree")
        (path,) = {roots[s] for client, receipt, roots in clients.values()}
        manifest = read(z, path + "/Cargo.toml")
        (dep,) = binding_checks()._deps(binding_checks().toml(manifest), t["crate"])
        (package,) = [v for v in authorization["packages"].values() if v["crate_version"] == version]
        lock = sha(read(z, path + "/Cargo.lock"))
        require(
            lock == package["lock_sha256"] and sha(manifest) == package["manifest_sha256"],
            "different lock or manifest",
        )
        files[arm] = (version, record["tree_sha256"], lock, manifest, dep)
    observations = []
    flagged = Counter()
    for digest, rs in pairs.items():
        raw = read(z, loc[digest])
        for q in rs:
            version, tree, lock, manifest, dep = files[q["arm"]]
            require(
                q["crate_tree_sha"] == tree
                and q["cargo_lock_sha"] == lock
                and q["crate_version"] == version
                and q["log_sha"] == digest,
                "unconfirmed measurement",
            )
            pin = relocated_digest(manifest, dep, raw, q)
            observations.append([fingerprint(q), pin, tree, lock])
            client = q["harness_source_sha"]
            if q["arm"] == "old" and q["exit_code"] == 1 and client in entries(i):
                require(log_class(raw)["ub"] and client == clients[q["bin"]][0], "test mismatch")
                flagged[client, q["profile"]] += 1
    selected = sorted({h for h, p in flagged})
    repetitions = {"A-101": 44, "A-116": 72}
    require(
        len(observations) == repetitions[i] and len(selected) == len(items) == 3,
        "incomplete manifest binding",
    )
    result = []
    seal = fingerprint([details, report, authorization, summary, sorted(observations)])
    for j, (client, old) in enumerate(zip(selected, items), 1):
        profiles = old["configurations"].split()
        require(
            all(flagged[client, p] > 0 for p in profiles)
            and sum(flagged[client, p] for p in profiles)
            == old["old_records"]
            == old["reference_records"]
            and old["reference"] == "normal",
            "incomplete historical comparison",
        )
        goal = make_goal(
            i,
            j,
            "H83R",
            profiles,
            old["old_records"],
            old["reference_records"],
            "normal",
            [seal, old, client],
            dict(manifest_relocation_verified=True),
        )
        result.append(
            (
                goal,
                dict(
                    client=client,
                    selector=fingerprint([i, goal["goal"], client]),
                    route="H83R",
                    index_role=True,
                ),
            )
        )
    return result, dict(
        archive=z.archive_id,
        state="normal",
        checks=len(result),
        evidence=seal,
        manifest_relocation_verified=len(observations),
        release_trees=2,
        other_revision_pairs=details["other_revision_pairs"],
        contract_sensitive=i == "A-116",
        paired_records=details["pairs"],
    )
