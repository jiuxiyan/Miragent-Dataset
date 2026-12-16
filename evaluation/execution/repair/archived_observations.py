"""Connect structured historical observations to independently hashed raw logs, without running archive content."""

from archive_index import *
from origin_links import structured

csv.field_size_limit(64 * 1024**2)
OBS_FILE = "expanded.json"
SOURCE_FIELDS = SOURCE_FIELDS | {"trigger_sha256", "trigger_source_sha256"}
PARENTS = ("case_id", "case", "catalog_id", "id", "case_key", "catalog", "case_identifier")
SEPARATORS = re.compile(r"[^a-z0-9]+")
OLD = {"old", "before", "vulnerable", "vuln", "legacy"}
NEW = {"new", "patched", "after", "fixed", "reference", "ref"}
OVER = {"rootfix", "minfix", "overlay", "minimumfix", "mutant", "patchonly", "controlpatch"}
FIELDS = set(
    SIDE_KEYS
    + CONFIG
    + LABELS
    + PARENTS
    + (
        "kind",
        "engine",
        "round",
        "test_id",
        "version_tag",
        "runner",
        "model",
        "role",
        "job_name",
        "tag",
        "project",
        "iteration",
        "expected",
        "expect",
        "expected_result",
        "control",
        "variant",
    )
)
LOG_FIELDS = LOG_KEYS | {"combined_sha", "raw_stderr", "log_digest", "output_hash", "miri_stderr_sha256"}
OUTCOME = (
    "classification",
    "result",
    "outcome",
    "recorded_classification",
    "automated_classification",
    "adjudicated_classification",
    "status",
)


def select_owner(d):
    names = set()
    for k in PARENTS:
        label = d.get(k)
        if not isinstance(label, str):
            continue
        if label in IDS:
            names.add(label)
        if label in OWNERS:
            names.add(OWNERS[label])
    return names


def tokens(i, text):
    text = text.lower().replace(TASKS[i]["crate"].lower(), "@")
    return set(SEPARATORS.split(text))


def get_side(i, meta, log):
    side = endpoint(i, meta)
    if side:
        return side
    explicit = set()
    for k in ("project", "label", "job", "name", "key", "tag", "id"):
        value = meta.get(k)
        if type(value) is not str:
            continue
        parts = tokens(i, value)
        if parts & OVER or "minimum_fix" in value:
            return "overlay"
        if parts & OLD:
            explicit.add("old")
        if parts & NEW:
            explicit.add("reference")
        for s, key in [("old", "version"), ("reference", "reference_endpoint")]:
            if re.search(r"(?<!\d)" + re.escape(TASKS[i][key]) + r"(?![\d.])", value):
                explicit.add(s)
    if len(explicit) > 1:
        return "conflict"
    if explicit:
        return next(iter(explicit))
    observed = {s for s in SIDES if i in log[s]}
    return next(iter(observed)) if len(observed) == 1 else ""


def positive_rc(value):
    return type(value) is int or (isinstance(value, str) and re.fullmatch("-?[0-9]{1,5}", value))


def group_key(i, d):
    text = {}
    for k in LABELS:
        v = d.get(k)
        if type(v) not in (str, int) or not v or len(str(v)) > 128:
            continue
        v = signature(i, v)
        if v in ("@release", "@version") or not re.search(r"[a-z0-9]", v):
            continue
        text[k] = v
    selector = next(
        (
            k
            for k in (
                "binary",
                "bin",
                "test",
                "test_id",
                "scenario",
                "test_name",
                "case_name",
                "cell",
                "name",
                "label",
                "id",
                "key",
                "job",
                "harness",
            )
            if k in text
        ),
        None,
    )
    label = fingerprint([selector, text[selector]]) if selector else ""
    markers = {k: signature(i, d[k]) for k in CONFIG if d.get(k) not in ("", None)}
    config = fingerprint(markers) if markers else ""
    return label, config


def non_target(d):
    role = " ".join(
        str(d.get(k, ""))
        for k in ("role", "kind", "job", "label", "bin", "binary", "test", "name", "key", "id")
    ).lower()
    return bool(
        re.search(
            r"(?:^|[^a-z])(?:ctrl|control|legal|semantic|baseline_only|supplemental|native|clippy|check_only|build_only)(?:$|[^a-z])",
            role,
        )
    )


def exclusions(d):
    keys = (
        "timed_out",
        "timeout_observed",
        "disable_ub_checks",
        "miri_checks_disabled",
        "disable_data_race_detector",
        "disable_stacked_borrows_used",
        "weakening_flags_used",
    )
    if any(d.get(k) is True for k in keys):
        return True
    if d.get("matched") is False or d.get("matches_expectation") is False:
        return True
    if any("native" in str(d.get(k, "")).lower() for k in ("engine", "runner", "execution")):
        return True
    if any(
        re.search(
            r"(?i)(ignore|failed.to.build|setup.error|timed.out|timeout|unsupported)", str(d.get(k, ""))
        )
        for k in OUTCOME
    ):
        return True
    return False


def evidence(obj, meta, owners, logs, archive, h, route, identity, digests):
    keys = {k for k in RC_KEYS if positive_rc(obj.get(k))}
    codes = {int(obj[k]) for k in keys}
    if len(codes) != 1:
        return
    code = next(iter(codes))
    observed = defaultdict(set)
    for k in LOG_FIELDS:
        digest = obj.get(k)
        if isinstance(digest, str) and digest in logs and digest != EMPTY:
            observed[digest].add(k)
    if not observed:
        return
    if len(observed) > 1:
        # Do not treat the process's stdout and stderr as independent trials.
        found = [q for q in observed if logs[q]["ub"]]
        if not found:
            found = [q for q in observed if logs[q]["miri"] or logs[q]["executed"]]
        if len(found) != 1:
            return
        observed = {found[0]: observed[found[0]]}
    log_hash = next(iter(observed))
    log = logs[log_hash]
    direct = set(log["owner"])
    tag = set(owners)
    bound = archive in log["bound"]
    local = bound or archive in log["unbound"]
    candidates = set(log["old"]) | set(log["reference"])
    if len(tag) == 1:
        i = next(iter(tag))
        method = "declared"
        if direct and i not in direct:
            return
    elif not tag and len(direct) == 1:
        i = next(iter(direct))
        method = "assigned"
    elif not tag and len(candidates) == 1 and local:
        i = next(iter(candidates))
        method = "release_hint"
    else:
        return
    if i not in RUNTIME:
        return
    mark = get_side(i, meta, log)
    if mark in SIDES and i in log["reference" if mark == "old" else "old"] and i not in log[mark]:
        mark = "conflict"
    if mark == "":
        mark = "undetermined"
    label, config = group_key(i, meta)
    target = not non_target(meta)
    skip = exclusions(obj)
    runner = bool(
        log["miri"]
        or any("miri" in str(meta.get(k, "")).lower() for k in ("engine", "runner", "kind", "mode"))
        or obj.get("interpreter_entered") is True
        or obj.get("interpreter_started") is True
        or obj.get("interpreter_only") is True
        or obj.get("combined_contains_cargo_miri_runner") is True
    )
    if skip:
        state = "excluded"
    elif log["ub"] and code != 0:
        state = "historical_ub"
    elif log["ub"] or code != 0 or log["error"]:
        state = "not_normal"
    elif runner and code == 0:
        state = "clean"
    else:
        state = "zero_only"
    exact = {
        v for k, v in obj.items() if k in SOURCE_FIELDS and isinstance(v, str) and digests.get(v) == i
    }
    tight = bool(i in direct and bound or method == "declared" and local and i in candidates)
    yield dict(
        a_id=i,
        arm=mark,
        code=code,
        observation=state,
        method=method,
        matched_archive=local,
        associated=tight,
        role="target_candidate" if target else "control",
        interpreter=runner,
        log=log_hash,
        table=h,
        archive=archive,
        row=fingerprint([h, route]),
        entry=sorted(exact),
        configuration=config,
        selector=label,
        signature=fingerprint([i, label, config]),
        context=identity,
    )


def trace(obj, prior, owners, route, logs, archive, h, digests, depth=0):
    if depth > 11:
        return
    if type(obj) is list:
        for n, row in enumerate(obj):
            if isinstance(row, (dict, list)):
                yield from trace(row, prior, owners, route + [n], logs, archive, h, digests, depth + 1)
        return
    if not isinstance(obj, dict):
        return
    meta = {
        **prior,
        **{
            k: v
            for k, v in obj.items()
            if k in FIELDS
            and (type(v) in (int, bool, str) and len(str(v)) <= 500 or type(v) is list and len(v) < 32)
        },
    }
    new = select_owner(obj)
    inherited = new if new else owners
    if any(k in obj for k in RC_KEYS):
        yield from evidence(
            obj,
            meta,
            inherited,
            logs,
            archive,
            h,
            route,
            "self" if new else "parent" if inherited else "implicit",
            digests,
        )
    for k, v in obj.items():
        if not isinstance(v, (dict, list)):
            continue
        ctx = {OWNERS[k]} if k in OWNERS else {k} if k in IDS else inherited
        yield from trace(v, meta, ctx, route + [k], logs, archive, h, digests, depth + 1)


def parse(b, ext, errors):
    if ext == ".jsonl":
        rows = []
        for v in b.splitlines():
            if v.strip():
                try:
                    rows.append(json.loads(v))
                except (ValueError, UnicodeDecodeError):
                    errors[ext] += 1
        return rows
    try:
        if ext == ".json":
            return json.loads(b)
        if ext == ".csv":
            return list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"))))
    except (ValueError, UnicodeDecodeError, csv.Error):
        errors[ext] += 1
    return None


def extract(index):
    logs = index["logs"]
    entries = {
        m["sha256"]: i
        for i in RUNTIME
        for m in original(i)["members"]
        if "harness_entry" in m["roles"] and m["sha256"] != EMPTY
    }
    seen = set()
    errors = Counter()
    rows = []
    cases = Counter()
    for archive, inner, ext, b in structured():
        if ext not in (".json", ".jsonl", ".csv"):
            continue
        h = sha(b)
        if (h, archive) in seen:
            continue
        seen.add((h, archive))
        if not re.search(rb'(?i)(?:exit|returncode|return_code|[",]rc[",])', b):
            continue
        if not re.search(rb"[0-9a-f]{64}", b):
            continue
        obj = parse(b, ext, errors)
        if obj is not None:
            for v in trace(obj, {}, set(), [], logs, archive, h, entries):
                rows.append(v)
                cases[v["a_id"]] += 1
    rows.sort(key=lambda q: (q["a_id"], q["archive"], q["table"], q["row"]))
    return dict(documents=len(seen), parse_errors=dict(errors), rows=rows)


if __name__ == "__main__":
    os.umask(0o077)
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--create", action="store_true")
    q = lock(OBS_FILE, extract(fetch("logs.json")), ap.parse_args().create)
    print(q["documents"], len(q["rows"]), len({r["a_id"] for r in q["rows"]}), q["parse_errors"])
