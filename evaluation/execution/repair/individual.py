"""Join process tables, split streams and two historical projects using original source digests."""

from pair_support import *
from archived_observations import parse
from contextlib import contextmanager

DIRECT = {"A-003": 170, "A-009": 180, "A-025": 178, "A-087": 179}
RUNS = {"A-013": 323, "A-015": 333, "A-059": 325, "A-066": 329, "A-090": 331, "A-094": 327}


def nested(x, depth=0):
    if depth > 12:
        return
    if type(x) is list:
        for row in x:
            yield from nested(row, depth + 1)
    if not isinstance(x, dict):
        return
    yield x
    for key, v in x.items():
        if type(v) in (list, dict):
            yield from nested(v, depth + 1)


def documents(z):
    for n in sorted(z.index):
        if not n.endswith((".json", ".csv", ".jsonl")) or not z.getinfo(n).file_size:
            continue
        b = read(z, n)
        d = parse(b, PurePosixPath(n).suffix, Counter())
        if d is not None:
            yield n, d


def raw_files(z):
    return {
        sha(read(z, n)): n
        for n in sorted(z.index)
        if n.endswith((".log", ".stderr", ".stdout", ".err", ".out")) and z.getinfo(n).file_size > 0
    }


def near(z, path):
    folders = [n[:-11] for n in z.index if n.endswith("/Cargo.toml")]

    def eq(a, b):
        return a == b or a.endswith("/" + b) or b.endswith("/" + a)

    whole = [d for d in folders if eq(d, path)]
    if whole:
        return whole
    return [d for d in folders if PurePosixPath(path).name == PurePosixPath(d).name]


def table_status(b, rc):
    info = log_class(b)
    if type(rc) is not int:
        return "no_status"
    if info["ub"]:
        return "runtime_ub" if rc and info["miri"] else "unresolved"
    if rc and re.search(rb"error\[E\d+\]", b):
        return "compile_rejection"
    if rc and b"panicked at " in b:
        return "defined_abort"
    if not rc and info["miri"] and not info["error"]:
        return "normal"
    return "unresolved"


def proof(i, k, number, entry, profile, pairs, ref, family, contents, selector=None):
    select = selector if selector is not None else entry
    require(
        HASH.fullmatch(entry) and entry != EMPTY and type(pairs) is int and pairs > 0, "missing source"
    )
    item = make_goal(
        i,
        number,
        family,
        [profile],
        pairs,
        pairs,
        ref,
        [arcname(k), archives_index()[arcname(k)]["sha256"], entry, fingerprint(select), contents],
    )
    match = dict(
        client=entry,
        selector=fingerprint([i, item["goal"], select]),
        route=family,
        index_role=entry in entries(i),
    )
    return item, match


def split_streams(i, z):
    raw = raw_files(z)
    hits = defaultdict(dict)
    for n, d in documents(z):
        for r in nested(d):
            if not {"returncode", "stderr_sha256", "round"} <= set(r) or r["stderr_sha256"] not in raw:
                continue
            if r.get("interpreter_only") is not True:
                continue
            path = r.get("project_path") or r.get("project") or r.get("cwd")
            if not path:
                continue
            hits[path][fingerprint(r)] = r
    mapped = defaultdict(dict)
    pins = entries(i)
    for path, vs in hits.items():
        (root,) = near(z, path)
        tag, code, dep, lock, body = binding_checks().project(z, root, TASKS[i])
        require(tag in SIDES and lock and len(vs) == 3, "incomplete stream group " + i)
        (h,) = set(code.values()) & pins
        rounds = {}
        for mark, q in vs.items():
            require(
                q["round"] not in rounds
                and q.get("matches_expectation", True) is True
                and not any(
                    q.get(s)
                    for s in [
                        "native_candidate_execution",
                        "native_binary_executed",
                        "timed_out",
                        "weakening_flags_used",
                        "compile_only",
                    ]
                ),
                "wrong kind of process",
            )
            b = read(z, raw[q["stderr_sha256"]])
            require(sha(b) == q["stderr_sha256"] and b"/debug/" in b, "incorrect log family")
            seen = table_status(b, q["returncode"])
            require(seen != "unresolved", "unverified stderr")
            env = fingerprint([q.get(s) for s in ("aliasing_model", "miriflags", "RUSTFLAGS")])
            rounds[q["round"]] = (seen, env, mark)
        require(tag not in mapped[h], "duplicate arm")
        mapped[h][tag] = (root, rounds)
    prepared = []
    auxiliary = 0
    for h, pair in sorted(mapped.items()):
        require(set(pair) == set(SIDES), "missing matched reference")
        code, projects = compare_projects(i, z, {side: pair[side][0] for side in SIDES})
        old, new = (pair[s][1] for s in SIDES)
        require(
            set(old) == set(new)
            and all(old[n][1] == new[n][1] for n in old)
            and len({q[1] for q in old.values()}) == 1
            and h in code.values(),
            "incompatible execution",
        )
        (prior,) = {v[0] for v in old.values()}
        (ref,) = {v[0] for v in new.values()}
        if prior == "normal":
            require(ref == "normal", "different auxiliary control")
            auxiliary += 1
            continue
        require(
            prior == "runtime_ub" and ref == ("defined_abort" if i == "A-025" else "normal"),
            "different paired output",
        )
        profile = "debug-SB" if i != "A-003" else "debug"
        prepared.append(
            proof(
                i,
                z.archive_id,
                len(prepared) + 1,
                h,
                profile,
                len(old),
                ref,
                "H81S",
                [projects, sorted(old.items()), sorted(new.items())],
            )
        )
    require(len(prepared) == 1, "unrecognized raw pairs")
    return prepared, dict(
        archive=z.archive_id,
        state=prepared[0][0]["reference"],
        observations=sum(map(len, hits.values())),
        checks=1,
        auxiliary=auxiliary,
    )


def split_status(i, z):
    records = {}
    for n, d in documents(z):
        for v in nested(d):
            if {"arm", "bin", "rc", "sha256", "log"} <= set(v):
                records[fingerprint(v)] = v
    scopes = defaultdict(list)
    for mark, r in records.items():
        require(r.get("ok", r.get("passed")) is True and not r.get("weakening"), "unreconciled check")
        b = read(z, r["log"])
        require(sha(b) == r["sha256"] and status(z, r["log"])[0] == r["rc"], "different process record")
        result = table_status(b, r["rc"])
        if "ctrl" in r["arm"] or "legal" in r["arm"]:
            require(result == "normal", "wrong control")
            continue
        require(("old" in r["arm"]) != ("new" in r["arm"]), "unclear side")
        side = "old" if "old" in r["arm"] else "reference"
        scopes[side].append((r, mark, result))
    old = scopes["old"]
    new = scopes["reference"]
    require(len(old) == 8 and all(r[2] == "runtime_ub" for r in old) and new, "no archived comparison")
    (result,) = {r[2] for r in new}
    stats = dict(archive=z.archive_id, state=result, observations=len(records), checks=0, auxiliary=0)
    if result != "normal":
        require(result in ("compile_rejection", "defined_abort"), "unresolved reference")
        return [], stats
    codes = bound_code(i, z)
    (label,) = codes
    h, project, roots = codes[label]
    compare = defaultdict(dict)
    for side, rows in scopes.items():
        require(len(rows) == 8, "missing trials")
        for r, mark, state in rows:
            b = read(z, r["log"])
            require(
                r["probe"] == PurePosixPath(roots[side]).name
                and label == r["bin"]
                and r["arm"] in r["tag"]
                and b"/debug/" in b
                and len([x for x in b.splitlines() if b"cargo-miri runner " in x]) == 1,
                "different selected entry",
            )
            trial = fingerprint([r["tag"].replace(r["arm"], "@"), r.get("profile"), r.get("miriflags")])
            require(side not in compare[trial], "duplicate round")
            compare[trial][side] = mark
    require(
        len(compare) == 8 and all(set(p) == set(SIDES) for p in compare.values()), "unpaired repetition"
    )
    stats.update(checks=1, auxiliary=len(records) - 16)
    return [proof(i, z.archive_id, 1, h, "debug", 8, result, "H81R", [project, compare])], stats


def collect():
    observations = {}
    audits = {}
    for i, k in {**DIRECT, **RUNS}.items():
        with archive(k) as z:
            prepared, audits[i] = (split_streams if i in DIRECT else split_status)(i, z)
        if prepared:
            observations[i] = prepared
    return observations, audits


if __name__ == "__main__":
    print(collect()[1])
