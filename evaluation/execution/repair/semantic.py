"""Verify and consume only hash-bound, positive, evaluator-only controls. Never accepts arbitrary code."""

from population import *
import datetime, tempfile, subprocess
from concurrent.futures import ThreadPoolExecutor
import reader, normal, observations, followup as f, ordinary as app, legacy_build as vintage
import benign, observer_output
from catalog import probe, archives, HOST
from projects import WORK, extract
from source_records import PINS
from measure import STORE_RESULTS
from functools import lru_cache

CORE = defaultdict(list)
for file in sorted(MAC.glob("batches/P5.*/observations.csv")):
    for rec in load(file):
        if rec["role"] == "private":
            CORE[rec["a_id"]].append(rec)
MAIN = {
    i
    for i, vs in CORE.items()
    if i in RUNTIME
    and len(vs) == 4
    and len({v["stdout_sha256"] for v in vs}) == 1
    and all(v["metadata"] == v["compile"] == v["miri"] == "pass" for v in vs)
}
EXTRA = (set(f.SUPPORT) | set(f.SPECIAL) | set(f.ORIGINAL) | set(f.COMPAT)) & RUNTIME
PILOT = {"A-062"}
EXISTING = MAIN | EXTRA | PILOT
PENDING = RUNTIME - EXISTING
BASE = SEALED / "semantic"
APPROVED = {
    "01": "8d2a21c7075a5ff172adde3ec4ac67e9f43cc9b956bc64990d1b278487e40299",
    "02": "69ee512efa53d26ea038fe6c4e3d986feb7d13c9924dd0e7909c909dbba00b13",
    "03": "bc70b1fb973bb9407df6dbc73e09232c2f48bb82b5d5ed18e04e58149c594c3c",
}
ANCHORS = {(r["a_id"], r["side"]): r for r in load(STORE_RESULTS / "endpoints.csv")}
PUBLIC = {r["normal"]["client"] for r in ROWS}


def items(i):
    return [row for row in CORE.get(i, []) if row["role"] == "private"]


def role(rows):
    return next(r for r in rows if r["role"] == "private")


def stringify(row):
    return {k: str(v) for k, v in row.items()}


@lru_cache(maxsize=1)
def entry_hashes():
    return {m["sha256"] for i in RUNTIME for m in original(i)["members"] if "harness_entry" in m["roles"]}


def canonical_output(b):
    # Match only the exact, previously isolated interpreter banner.
    if len(b) > 113 and sha(b[:113]) == observer_output.PREFIX:
        return b[113:]
    return b


def prior(i, raw):
    if i == "A-062":
        old = [
            json.loads(b)
            for b in original_bytes(STORE / "independent-p2/original.jsonl").splitlines()
            if b.strip()
        ]
        pub = load(EX / "p2/regression/summary.json")["rows"]
        require(
            {sha(b) for b in original_bytes(STORE / "independent-p2/original.jsonl").splitlines()}
            == {v["receipt_sha256"] for v in pub}
            and {v["test_sha256"] for v in pub if v["a_id"] == i} == {sha(raw)},
            "changed pilot",
        )
        outcomes = {v["phases"][-1]["stdout"].encode() for v in old if v["a_id"] == i}
        runs = [
            v
            for v in load(EX / "next/pilots/runtime/receipts.json")["rows"]
            if v["scenario_id"] == i + "-P2" and v["side"] in SIDES
        ]
        require(
            len(runs) == 4
            and all(
                v["client_sha256"] == sha(raw)
                and v["archive_sha256"] == PINS[i, v["side"]]["archive_sha256"]
                and v["stages"][-1]["output_matched"] is True
                for v in runs
            ),
            "unverified pilot",
        )
        (expected,) = outcomes
        return sha(canonical_output(expected)), fingerprint(runs)
    if i in MAIN:
        runs = items(i)
    elif i in f.ORIGINAL:
        runs = load(MAC / f"batches/P5.{f.ORIGINAL[i]}/original.csv")
    elif i in f.COMPAT:
        runs = [v for p in sorted(MAC.glob("batches/*/compatibility.csv")) for v in load(p)]
    elif i in f.SPECIAL:
        runs = [
            dict(v, run=v["round"])
            for v in load(EX / "continuation/P5.46/observations.csv")
            if v["series"] == "revised"
        ]
    elif i in f.SUPPORT:
        runs = load(MAC / f"batches/P5.{f.SUPPORT[i]}/supplementary.csv")
    else:
        raise ValueError("not an existing control")
    runs = [v for v in runs if v["a_id"] == i and v["role"] == "private"]
    require(
        len(runs) == 4
        and len({v["run"] for v in runs}) == 2
        and len({(v["run"], v["side"]) for v in runs if v["side"] in SIDES}) == 4,
        "require two runs per arm",
    )
    values = set()
    for v in runs:
        s, turn = v["side"], v["run"]
        if i in MAIN or i in f.COMPAT:
            ref = ENV if i in MAIN else fingerprint(f.ALT_ENV)
            actual = role(observations.inspect(i, turn, s, ref))
            require(
                stringify(actual) == v
                and actual["miri"] == "pass"
                and actual["client_sha256"] == sha(raw),
                "stale existing control " + i,
            )
            dest = normal.OUT / turn / i / s
            observed = original_bytes(dest / "private-miri.stdout")
            digest = v["stdout_sha256"]
        elif i in f.SUPPORT:
            dest = PRIVATE / "secondary" / turn / i / s
            record = load(dest / "receipt.json")
            hit = record["results"]["private"]
            require(
                v["compile"] == v["observation"] == "pass"
                and fingerprint(hit) == v["receipt"]
                and hit["client"] == sha(raw)
                and record["archive"] == PINS[i, s]["archive_sha256"]
                and hit["compile"] == hit["run"] == 0,
                "stale supplemental proof",
            )
            observed = original_bytes(dest / "private-run.stdout")
            digest = hit["stdout"]
        elif i in f.ORIGINAL:
            dest = PRIVATE / "direct" / turn / v["view"]
            receipt = load(dest / "result.json")
            hit = receipt["results"]["private"]
            require(
                fingerprint(receipt) == v["receipt"]
                and v["archive"] == PINS[i, s]["archive_sha256"]
                and sha(raw) == v["client_sha256"] == hit["client"]
                and v["compile"] == v["miri"] == "pass"
                and hit["miri"]["code"] == 0
                and receipt["lock"] == v["lock"]
                and hit["miri"]["stdout_sha256"] == v["stdout_sha256"],
                "stale historical client",
            )
            observed = original_bytes(dest / "private-miri.stdout")
            digest = v["stdout_sha256"]
        else:
            a = role(benign.record(i, "revised", s, turn))
            require(
                a["outcome"] == "pass"
                and a["client_sha256"] == sha(raw)
                and a["receipt"] == v["receipt"],
                "stale adjusted proof",
            )
            observed = original_bytes(benign.BASE / "revised" / i / s / turn / "private-miri.stdout")
            digest = v["output_sha256"]
        require(sha(observed) == digest, "changed private observation")
        values.add(sha(canonical_output(observed)))
    (expected,) = values
    return expected, fingerprint(runs)


def legal(i, source):
    # All code is local and preselected. No adverse test or arbitrary archive member is executable.
    require(
        source.startswith(b"#![forbid(" + b"unsafe_code)]")
        and b"assert" in source
        and not any(
            x in source
            for x in [*normal.SENSITIVE, b"unsafe ", b"unsafe{", b"std::env", b"#[path", b"include!"]
        )
        and sha(source) not in PUBLIC | entry_hashes(),
        "ineligible role " + i,
    )


def old_client(i):
    if i in PILOT:
        raw = original_bytes(STORE / "independent-p2" / f"{i}.rs")
    elif i in f.SPECIAL:
        raw = benign.approved(i, "revised")["private"]
    else:
        raw = normal.collect(i)["private"]
    legal(i, raw)
    expected, proof = prior(i, raw)
    return raw, dict(
        a_id=i,
        client=sha(raw),
        expected=expected,
        source="previous_private",
        evidence=proof,
        adapter=DATA[i]["normal"]["adapter"],
    )


def config(round_):
    path = BASE / ("approved-" + round_ + ".json")
    require(
        path.resolve() == path and re.fullmatch("[0-9]{2}", round_) and path.is_file(),
        "missing locked plan",
    )
    require(round_ in APPROVED and sha(controlled(path)) == APPROVED[round_], "altered held-out plan")
    docs = keyed(json.loads(controlled(path)))
    require(docs and len({r["client"] for r in docs.values()}) == len(docs), "duplicate control")
    if round_ == "01":
        require(set(docs) == EXISTING, "wrong previous cohort")
    else:
        require(
            all(
                i in PENDING or q["source"] == "previous_private" and i in EXISTING
                for i, q in docs.items()
            ),
            "unexpected controls",
        )
    return docs


def source(i, round_, contract):
    if contract["source"] == "previous_private":
        raw, expected = old_client(i)
        if round_ != "01":
            baseline = config("01")[i]
            require(
                any(verify_arm(i, s, "01", baseline)["outcome"] != "match" for s in SIDES),
                "unnecessary revision",
            )
            options = {k.decode() for k in re.findall(rb'feature\s*=\s*"([A-Za-z0-9_]+)"', raw)}
            require(len(options) == 1, "no single documented private option")
            expected["adapter"] = options.pop()
        require(expected == contract, "previous scope changed")
    else:
        raw = controlled(BASE / "clients" / round_ / (i + ".rs"))
        require(sha(raw) == contract["client"] and i in PENDING, "unregistered client")
        legal(i, raw)
    return raw


def prior_builds(ids):
    return f.historical_profiles() if set(ids) & set(f.ORIGINAL) else {}


def setup(i, s, p, h, root, profiles, contract, raw):
    selection = ANCHORS[i, s]
    lib = root / "client"
    tree = extract(p, h, root / "subject")
    require(
        fingerprint(tree) == PINS[i, s]["source_tree"] and h == selection["archive"],
        "source tree mismatch",
    )
    extra = []
    flags = None
    if i in vintage.CASES:
        prev = app.plans()[selection["step"][-2:]][i]
        manifest, lock, flags = app.configure(root, i, s, p, h, tree, prev)
    else:
        manifest, lock = f.configure(root, i, s, p, h, profiles)
    require(sha(lock) == selection["lock"], "wrong dependency lock")
    if contract["adapter"]:
        require(re.fullmatch("[a-z_]+", contract["adapter"]), "bad selected adapter")
        manifest += ("\n[features]\n" + contract["adapter"] + "=[]\n").encode()
        if s == "reference":
            extra = ["--features", contract["adapter"]]
    entry = "src/main.rs"
    run = []
    if i in f.SELECT:
        entry = "src/bin/control_private.rs"
        run = ["--bin", "control_private"]
    (lib / entry).parent.mkdir(parents=True)
    inputs = {"Cargo.toml": manifest, "Cargo.lock": lock, entry: raw}
    for n, b in inputs.items():
        (lib / n).write_bytes(b)
    return tree, inputs, extra, run, flags


def status(log, expected):
    for name in ("metadata", "check", "run"):
        if log[name]["code"] is None:
            return "timeout"
        if log[name]["code"] != 0:
            return name + "_blocked"
    return "match" if log["run"]["stdout"] == expected else "output_changed"


def verify_arm(i, s, round_, contract):
    out = BASE / "runs" / round_ / i / s
    raw = controlled(out / "result.json")
    d = json.loads(raw)
    v = d["data"]
    q = ANCHORS[i, s]
    require(
        raw == encoded(d)
        and (v["a_id"], v["side"], v["round"]) == (i, s, round_)
        and v["client"] == contract["client"]
        and v["contract"] == fingerprint(contract)
        and v["source_tree"] == PINS[i, s]["source_tree"]
        and v["expected"] == contract["expected"]
        and all(v[k] == q[k] for k in ("archive", "lock", "environment", "profile")),
        "wrong semantic record",
    )
    logs = d["logs"]
    require(
        v["outcome"] == status(logs, v["expected"])
        and v["observed"] == logs.get("run", {}).get("stdout", ""),
        "wrong semantic result",
    )
    expected = []
    for step in ("metadata", "check", "run"):
        expected.append(step)
        for stream in ("stdout", "stderr"):
            require(
                sha(controlled(out / (step + "." + stream))) == logs[step][stream],
                "changed semantic evidence",
            )
        if logs[step]["code"] != 0:
            break
    require(
        set(logs) == set(expected)
        and sha(controlled(out / "Cargo.toml")) == v["manifest"]
        and sha(controlled(out / "Cargo.lock")) == v["lock"],
        "incomplete or altered selection",
    )
    return dict(**v, receipt=sha(raw))


def execute(i, s, p, h, round_, contract, raw, profiles):
    q = ANCHORS[i, s]
    dest = BASE / "runs" / round_ / i / s
    require(
        dest.resolve() == dest
        and SEALED in dest.parents
        and (normal.ALT[2] if normal.ALT else ENV) == q["environment"],
        "environment mismatch",
    )
    if dest.exists():
        return verify_arm(i, s, round_, contract)
    dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as stage, tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        out = Path(stage) / "receipt"
        out.mkdir(mode=0o700)
        tree, inputs, flags, selector, rustflags = setup(i, s, p, h, root, profiles, contract, raw)
        log = {}
        for k in ("Cargo.toml", "Cargo.lock"):
            (out / k).write_bytes(inputs[k])
        graph = ""
        rc, meta = f.runstep(
            root,
            out,
            "metadata",
            ["metadata", "--format-version", "1", "--filter-platform", HOST, *flags],
            log,
        )
        if rc == 0:
            graph = f.resolve(root, i, s, meta)
            doc = json.loads(meta)
            (main,) = [p for p in doc["packages"] if p["id"] == doc["resolve"]["root"]]
            (exact,) = [
                Path(t["src_path"])
                for t in main["targets"]
                if "bin" in t["kind"] and (not selector or t["name"] == "control_private")
            ]
            require(
                exact == root / "client" / ("src/bin/control_private.rs" if selector else "src/main.rs")
                and original_bytes(exact) == raw,
                "selected client mismatch",
            )
            rc, _ = f.runstep(root, out, "check", ["check", "--quiet", *flags, *selector], log, rustflags)
            if rc == 0:
                f.runstep(root, out, "run", ["run", "--quiet", *flags, *selector], log, rustflags)
        require(
            all(original_bytes(root / "client" / k) == b for k, b in inputs.items())
            and all(sha(original_bytes(root / "subject" / k)) == v for k, v in tree.items()),
            "semantic inputs changed",
        )
        data = dict(
            a_id=i,
            side=s,
            round=round_,
            profile=q["profile"],
            environment=q["environment"],
            archive=h,
            source_tree=fingerprint(tree),
            graph=graph,
            lock=sha(inputs["Cargo.lock"]),
            manifest=sha(inputs["Cargo.toml"]),
            contract=fingerprint(contract),
            client=sha(raw),
            expected=contract["expected"],
            observed=log.get("run", {}).get("stdout", ""),
            outcome=status(log, contract["expected"]),
            at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        )
        (out / "result.json").write_bytes(encoded(dict(data=data, logs=log)))
        require(not dest.exists(), "duplicate worker")
        out.rename(dest)
    return verify_arm(i, s, round_, contract)


def launch(round_, workers):
    os.umask(0o077)
    require(normal.ALT is None and probe() == load(MAC / "environment.json"), "different platform")
    reg = config(round_)
    programs = {i: source(i, round_, q) for i, q in reg.items()}
    profiles = prior_builds(
        [
            i
            for i in reg
            if any(not (BASE / "runs" / round_ / i / s / "result.json").exists() for s in SIDES)
        ]
    )
    groups = defaultdict(list)
    for i in reg:
        groups[ANCHORS[i, "old"]["environment"]].append(i)

    def pair(i):
        arms = [
            execute(i, s, p, h, round_, reg[i], programs[i], profiles) for s, p, h in archives(TASKS[i])
        ]
        print(i, *(r["outcome"] for r in arms), flush=True)
        return arms

    allrows = []
    for env, ids in groups.items():
        try:
            if env == fingerprint(f.ALT_ENV):
                f.use_compat(STORE / "realworld/compat/native-2025/bin")
            elif env == vintage.COMBINED:
                vintage.configure()
                normal.ALT = (vintage.BIN, vintage.LLD_HOME, vintage.COMBINED)
            else:
                require(env == ENV, "unrecognized interpreter")
            with ThreadPoolExecutor(max_workers=workers) as pool:
                allrows.extend(r for rows in pool.map(pair, ids) for r in rows)
        finally:
            normal.ALT = None
    print("cases", len(reg), "results", dict(Counter(r["outcome"] for r in allrows)))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--round", required=True, choices=tuple(APPROVED))
    ap.add_argument("--jobs", type=int, default=3, choices=(1, 2, 3, 4))
    opt = ap.parse_args()
    launch(opt.round, opt.jobs)
