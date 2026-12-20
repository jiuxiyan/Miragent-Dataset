"""Passive, content-addressed historical evidence. Only hashes and categorical metadata leave the archive."""

from population import *
from pathlib import PurePosixPath
from functools import lru_cache
import zipfile, collections
from unbound import AUDIT, MATERIAL, ARCHIVE_SHA, hashfile
from origin_links import history

DB = SEALED / "catalog"
OWNERS = {TASKS[i]["case_id"]: i for i in IDS}
NAME_PATTERN = re.compile("|".join(re.escape(name) for name in sorted(OWNERS, key=len, reverse=True)))
HASH = re.compile("[0-9a-f]{64}")
LOG_KEYS = {
    "log_sha",
    "log_sha256",
    "stderr_sha",
    "stderr_sha256",
    "stdout_sha256",
    "raw_stderr_sha256",
    "raw_stdout_sha256",
    "output_sha256",
    "sha256",
    "combined_sha256",
    "output_log_sha256",
    "raw_log_sha256",
    "combined_log_sha256",
    "run_log_sha256",
    "stderr_hash",
    "raw_sha256",
    "log_hash",
}
SOURCE_FIELDS = {
    "harness_source_sha",
    "harness_sha256",
    "input_sha256",
    "entry_sha256",
    "entrypoint_sha256",
    "source_harness_sha256",
    "harness_source_sha256",
    "source_test_sha256",
    "test_sha256",
    "binary_sha256",
    "test_source_sha256",
    "poc_sha256",
    "client_sha256",
    "semantic_test_sha256",
}
SIDE_KEYS = (
    "endpoint_version",
    "crate_version",
    "endpoint_key",
    "endpoint",
    "side",
    "arm",
    "version",
    "release",
)
RC_KEYS = ("returncode", "return_code", "exit_code", "exit_status", "exit", "rc", "process_exit_code")
CONFIG = (
    "borrow_model",
    "aliasing_model",
    "alias_model",
    "mode",
    "model",
    "profile",
    "features",
    "configuration",
    "miriflags",
    "MIRIFLAGS",
)
LABELS = (
    "binary",
    "bin",
    "scenario",
    "test",
    "cell",
    "name",
    "label",
    "harness",
    "test_name",
    "case_name",
    "test_id",
    "key",
    "job",
    "id",
)


def signature(i, v):
    """Make version-neutral group keys. Do not emit argument strings, source or log text."""
    v = str(v).lower().strip()
    for key in ("version", "reference_endpoint"):
        ver = TASKS[i][key]
        if ver:
            v = re.sub(r"(?<!\d)" + re.escape(ver.lower()) + r"(?!\d)", "@version", v)
    return re.sub(
        r"(?<![a-z0-9])(?:old|new|reference|ref|fixed|vulnerable|vuln|patched)(?![a-z0-9])", "@release", v
    )


def match_version(i, value):
    t = TASKS[i]
    v = str(value).lower().strip()
    for s, key in [("old", "version"), ("reference", "reference_endpoint")]:
        ver = t[key].lower()
        if v in (ver, "v" + ver, ver.replace(".", ""), ver.replace(".", "_")):
            return s
    return ""


def endpoint(i, d):
    keys = set()
    for k in SIDE_KEYS:
        value = d.get(k)
        if type(value) not in (str, int):
            continue
        v = str(value).lower()
        if re.search(
            r"rootfix|min(?:imum)?[_-]?fix|overlay|patched[_-]old|old[_-]patch|partial|candidate[_-]patch|mutant",
            v,
        ):
            return "overlay"
        exact = match_version(i, v)
        if exact:
            keys.add(exact)
        if re.search(r"(^|[-_ ])(old|vuln|vulnerable|before)($|[-_ ])", v):
            keys.add("old")
        if re.search(r"(^|[-_ ])(new|reference|ref|fixed|after)($|[-_ ])", v):
            keys.add("reference")
    if len(keys) == 1:
        return next(iter(keys))
    return "conflict" if keys else ""


def log_class(raw):
    ub = b"error: Undefined Behavior" in raw
    run = bool(
        re.search(rb"(?i)(?:cargo-miri|miri-runner|miri_runner|running [^\n]{0,128}miri|miri: )", raw)
    )
    passed = b"test result: ok." in raw
    ran = b"Running " in raw or passed
    bad = bool(
        re.search(
            rb"(?m)(?:^error(?:\[[^\]]+\])?:|panicked at |test result: FAILED|unsupported operation|could not compile)",
            raw,
        )
    )
    return dict(ub=ub, miri=run, executed=ran, clean_test=passed and not bad, error=bad)


def sources():
    require(hashfile(AUDIT / "Miragent-Recovery-Archive-Index.csv") == ARCHIVE_SHA, "source index drift")
    return keyed(AUDIT / "Miragent-Recovery-Archive-Index.csv", "artifact_id")


def version_table():
    tags = defaultdict(list)
    for i in sorted(RUNTIME):
        for s, k in [("old", "version"), ("reference", "reference_endpoint")]:
            t = TASKS[i]
            for sep in ("-", " v"):
                tags[(t["crate"] + sep + t[k]).encode()].append((i, s))
    reg = re.compile(
        rb"(?<![A-Za-z0-9_-])(?:"
        + b"|".join(map(re.escape, sorted(tags, key=len, reverse=True)))
        + rb")(?![\d.])"
    )
    return tags, reg


def raw_index():
    m = sources()
    listing = AUDIT / "Miragent-Recovery-Inventory.csv"
    expected = load(EX.parent / "data/recovered/summary.json")
    require(hashfile(listing) == expected["inventory_sha256"], "inventory drift")
    take = defaultdict(dict)
    flags = defaultdict(lambda: defaultdict(set))
    count = Counter()
    with listing.open(encoding="utf-8-sig", newline="") as fl:
        for r in csv.DictReader(fl):
            if "raw_run_log" not in r["artifact_type"] or r["sha256"] == EMPTY:
                continue
            state = r["recovery_status"]
            count[state] += 1
            if state not in ("recovered_case_bound", "recovered_unbound_member"):
                continue
            volume, archive, name = r["recovered_path"].split("::")
            k = r["artifact_id"]
            h = r["sha256"]
            require(
                m[k]["delivery_volume"] == volume
                and m[k]["delivery_member"] == archive
                and name.rsplit("/", 1)[-1] == r["file_name"]
                and HASH.fullmatch(h)
                and 0 < int(r["file_size"]) <= 64 * 1024**2,
                "unbound inventory",
            )
            require(
                take[k].setdefault(name, (h, int(r["file_size"]))) == (h, int(r["file_size"])),
                "collision",
            )
            if state == "recovered_case_bound":
                flags[h]["owner"].add(OWNERS[r["case_id"]])
                flags[h]["bound"].add(k)
                if "fixed_arm_raw_evidence" in r["artifact_type"]:
                    flags[h]["fixed_label"].add(OWNERS[r["case_id"]])
                if "miri_ub_report" in r["artifact_type"]:
                    flags[h]["diagnosis_label"].add(OWNERS[r["case_id"]])
            else:
                flags[h]["unbound"].add(k)
            flags[h]["locations"].add(fingerprint([k, name]))
    seen = {}
    tags, reg = version_table()
    reqs = {q["delivery_volume"]: [] for q in m.values()}
    for k in take:
        reqs[m[k]["delivery_volume"]].append(k)
    for volume, ks in sorted(reqs.items()):
        if not ks:
            continue
        path = MATERIAL / "materials" / volume
        require(path.resolve() == path and path.is_file(), "volume drift")
        with zipfile.ZipFile(path) as z:
            for k in sorted(ks):
                ref = m[k]
                content = z.read(ref["delivery_member"])
                require(sha(content) == ref["sha256"], "different archive")
                with zipfile.ZipFile(io.BytesIO(content)) as sub:
                    freq = Counter(sub.namelist())
                    for name, (h, n) in sorted(take[k].items()):
                        require(
                            freq[name] == 1 and sub.getinfo(name).file_size == n,
                            "ambiguous archive input",
                        )
                        raw = sub.read(name)
                        require(sha(raw) == h, "log drift")
                        if h in seen:
                            continue
                        info = log_class(raw)
                        found = defaultdict(set)
                        for tag in set(reg.findall(raw)):
                            for i, s in tags[tag]:
                                found[s].add(i)
                        info["old"] = sorted(found["old"])
                        info["reference"] = sorted(found["reference"])
                        info["ids"] = sorted(
                            {OWNERS[k] for k in NAME_PATTERN.findall(raw.decode(errors="ignore"))}
                        )
                        info["bytes"] = n
                        seen[h] = info
    require(set(flags) == set(seen), "log scope changed")
    ledger = {
        h: dict(
            **v,
            **{
                k: sorted(flags[h][k])
                for k in ("owner", "bound", "unbound", "fixed_label", "diagnosis_label", "locations")
            },
        )
        for h, v in seen.items()
    }
    return dict(count=dict(count), archives=len(take), logs=ledger)


def lock(name, content, create):
    path = DB / name
    require(path.resolve() == path and SEALED in path.parents, "wrong private index")
    compare({path: encoded(content)}, create)
    return content


def fetch(name):
    return json.loads(controlled(DB / name))


if __name__ == "__main__":
    os.umask(0o077)
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--create", action="store_true")
    data = lock("logs.json", raw_index(), ap.parse_args().create)
    print(data["count"], data["archives"], len(data["logs"]))
