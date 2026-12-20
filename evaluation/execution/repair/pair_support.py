"""Read-only identity and outcome checks on existing archival records."""

from archive_index import *
from contextlib import contextmanager
from importlib.util import spec_from_file_location, module_from_spec
from functools import lru_cache


@lru_cache(maxsize=1)
def archives_index():
    return sources()


def arcname(k):
    return f"ART-{k:04d}" if type(k) is int else k


@contextmanager
def archive(k):
    q = archives_index()[arcname(k)]
    p = MATERIAL / "materials" / q["delivery_volume"]
    require(p.resolve() == p and p.is_file(), "archive location changed")
    with zipfile.ZipFile(p) as z:
        require(z.namelist().count(q["delivery_member"]) == 1, "archive name collision")
        raw = z.read(q["delivery_member"])
    require(sha(raw) == q["sha256"], "archive digest changed")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        z.index = Counter(z.namelist())
        z.archive_id = arcname(k)
        yield z


def read(z, n):
    require(
        z.index[n] == 1
        and not {"", "..", "."} & set(n.split("/"))
        and "\\" not in n
        and z.getinfo(n).file_size <= 64 * 1024**2,
        "ambiguous record",
    )
    return z.read(n)


@lru_cache(maxsize=1)
def binding_checks():
    spec = spec_from_file_location("_check_archive_projects", EX / "p3/bindings/audit.py")
    checks = module_from_spec(spec)
    spec.loader.exec_module(checks)
    return checks


def entries(i):
    return {
        m["sha256"]
        for m in original(i)["members"]
        if "harness_entry" in m["roles"] and m["sha256"] != EMPTY
    }


def status(z, n):
    options = [str(PurePosixPath(n).with_suffix(s)) for s in [".rc", ".exit"]] + [n + ".exit", n + ".rc"]
    found = [p for p in options if p in z.index]
    if len(found) != 1:
        return None
    raw = read(z, found[0])
    text = re.sub(rb"^(?:rc|exit)=", b"", raw.strip(), flags=re.I)
    if not re.fullmatch(rb"-?\d{1,4}", text):
        return None
    return int(text), sha(raw)


def compare_projects(i, z, roots, allow_unlocked=False):
    check = binding_checks()
    parsed = {}
    files = {}
    for side, d in roots.items():
        manifest = read(z, d + "/Cargo.toml")
        label, code, dep, pin, original_manifest = check.project(z, d, TASKS[i])
        require(
            original_manifest == manifest
            and (label == side or allow_unlocked and label == side + "_hint"),
            "project targets a different release " + i,
        )
        files[side] = code
        if pin:
            require(read(z, d + "/Cargo.lock") == pin, "lock changed")
        parsed[side] = dict(
            manifest=sha(manifest),
            pin=sha(pin) if pin else "",
            features=dep.get("features", []),
            defaults=dep.get("default-features", True),
            content=fingerprint(code),
            binding=label,
        )
    a, b = (parsed[s] for s in SIDES)
    require(
        all(a[k] == b[k] for k in ("features", "defaults", "content"))
        and bool(a["pin"]) == bool(b["pin"]),
        "different tests or enabled features " + i,
    )
    require(a["pin"] or allow_unlocked, "unlocked history")
    return files["old"], parsed


def bound_code(i, z):
    """Map opaque entry hashes to the two Cargo views recorded for this same case."""
    source = original(i)
    selected = entries(i)
    roots = defaultdict(dict)
    for q in source["members"]:
        if q["artifact_id"] != z.archive_id or q["sha256"] not in selected:
            continue
        n = q["member"]
        if "/src/" not in n and "/tests/" not in n:
            continue
        parent = n.split("/src/", 1)[0].split("/tests/", 1)[0]
        if parent + "/Cargo.toml" not in z.index:
            continue
        require(sha(read(z, n)) == q["sha256"], "entry changed")
        roots[parent][n[len(parent) + 1 :]] = q["sha256"]
    pairs = defaultdict(dict)
    for root in sorted(roots):
        if root + "/Cargo.lock" not in z.index:
            continue
        manifest = sha(read(z, root + "/Cargo.toml"))
        lock = sha(read(z, root + "/Cargo.lock"))
        matches = [
            q
            for q in source["projects"]
            if q["manifest_sha256"] == manifest
            and q["lock_sha256"] == lock
            and q["binding"] in SIDES
            and q["lock_state"] == "linked"
        ]
        if len(matches) != 1:
            continue
        key = fingerprint(roots[root])
        side = matches[0]["binding"]
        require(side not in pairs[key], "ambiguous project pair")
        pairs[key][side] = root
    confirmed = {}
    for k, paths in pairs.items():
        if set(paths) != set(SIDES):
            continue
        code, proof = compare_projects(i, z, paths)
        for n, h in roots[paths["old"]].items():
            require(code[n] == h and h == roots[paths["reference"]][n], "different source")
            label = PurePosixPath(n).stem
            require(label not in confirmed, "ambiguous binary")
            confirmed[label] = (h, proof, paths)
    return confirmed


def make_goal(i, n, source, configs, old, new, outcome, proof, extra=None):
    require(
        outcome in ("normal", "diagnostic_unresolved", "defined_abort", "compile_rejection", "runtime_ub")
        and len(set(configs)) == len(configs) > 0
        and old >= len(configs)
        and new >= 1,
        "bad historical cell",
    )
    q = dict(
        a_id=i,
        goal=i + "-" + source + "-" + f"{n:02}",
        origin=source,
        configurations=" ".join(configs),
        old_records=old,
        missing_process=0,
        reference_records=new,
        reference=outcome,
        receipt=fingerprint([source, DATA[i]["pair_digest"], DATA[i]["index_digest"], proof]),
    )
    if extra:
        q.update(extra)
    return q
