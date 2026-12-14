"""P3 standalone clients for legal calls only. The default verifies saved receipts."""
import argparse
from collections import Counter
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import zipfile

BASE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(BASE.parents[2]))
from reference_controls import ENDPOINTS, ENDPOINT_SHA, unpack
from stage import PKG, put, require, sha, sums, verified, tomllib
from verify import SOURCE_SUMS, readcsv

TARGET = "aarch64-apple-darwin"
BYTEMUCK = "37fa13df2292ecb479ec23aa06f4507928bef07839be9ef15281411076629431"
ART377 = "debeaa91713b3894972d3fb61936aabea930c38e1b0c1e19e5a517bd6309b8e7"
MATERIALS = PKG.parent / "Miragent-Recovered-All-Materials" / "materials"
REGISTRY = "index.crates.io-1949cf8c6b5b557f"
META = ["cargo", "metadata", "--format-version", "1", "--filter-platform", TARGET, "--locked", "--offline"]
ADAPTERS = {"A-005": "renamed", "A-036": "keyed"}
EXPECTED = {
    "A-005": "second=2 window=[2, 3] prefix=[1, 2, 3, 4] fourth=4",
    "A-007": "channels=1 samples=64 zeros=64 eof=true",
    "A-019": "permutations=4 mapped=24 normalized=24",
    "A-020": "length=6 bytes=[1, 2, 3, 240, 120, 60]",
    "A-036": "singleton=Some(7)",
    "A-065": "words=15 seed7=[16292765481176799425, 15778304849968482104, 7116806604310374488, "
             "4534063247754819287, 13915187322792768016] seed11=[5465023315925113795, "
             "12654441312904799436, 17715893968676123169, 11078359461192077670, 7182865008873551848]",
    "A-068": "slot=11,22 optional=Some(22),Some(11) retained=22",
    "A-073": "updates=4 retained=17 current=22",
    "A-117": "values=7 13 17 debug_assertions={debug}",
    "A-118": "first=[1, 86, 52] result=Ok(()) next=[4, 86, 52] after=12345605 position=5",
}
SNAPSHOT = '5e9101a8f8d852652e607038ebd0df09acb4e0133b22964c4a1852e4997d8dd3'
SAVED = BASE / "receipts.jsonl"
SAVED_SHA = "db9f2760c600f56568431d4cdf833966b59f8b20b668a40f53a16de51ea89f71"


def endpoints():
    require(sha(ENDPOINTS.read_bytes()) == ENDPOINT_SHA and sha((PKG / "SHA256SUMS").read_bytes())
            == SOURCE_SUMS, "source snapshot mismatch")
    index = sums()
    for row in readcsv(ENDPOINTS):
        cid, name = row["a_id"], row["crate"]
        if cid not in EXPECTED:
            continue
        code = (BASE / "public" / (cid + ".rs")).read_bytes()
        require(code.startswith(b"#![forbid(unsafe_code)]"), "unknown client")
        for side, version, digest in [("old", row["version"], row["source_sha256"]),
                                      ("reference", row["reference_endpoint"], row["reference_sha256"])]:
            archive = f"{name}-{version}.crate"
            if side == "old":
                rel = f"cases/{cid}/source/{archive}"
                verified(rel, index)
                require(index[rel] == digest, "source pin mismatch")
            default = cid not in ("A-036", "A-118")
            body = ('[package]\nname="paired-control"\nversion="0.0.0"\nedition="2021"\n'
                    'publish=false\n[workspace]\n[dependencies]\n'
                    f'{name} = {{ path = "../subject", default-features = {str(default).lower()} }}\n')
            adapter = ADAPTERS.get(cid)
            if cid == "A-020" and side == "reference":
                body += '[patch.crates-io]\nbytemuck = { path = "../bytemuck" }\n'
            if adapter:
                body += f"[features]\n{adapter} = []\n"
            yield dict(a_id=cid, case_id=row["case_id"], side=side, crate=name, version=version,
                       role="additional_public_control", archive_sha256=digest, control_sha256=sha(code),
                       manifest_sha256=sha(body.encode()), default_features=default,
                       client_feature=adapter if side == "reference" else None,
                       patched_dependency_sha256=BYTEMUCK if cid == "A-020" and side == "reference" else None), body.encode(), code


def bytemuck(materials):
    # Read a fixed member only. Never unpack the evidence directory or run its scripts.
    with zipfile.ZipFile(materials / "Miragent-Recovered-Evaluator-Evidence-part15.zip") as z:
        artifact = z.read("originals/B248/ART-0377/retained-batch-20261125-248-evidence.zip")
    require(sha(artifact) == ART377, "unexpected archive")
    with zipfile.ZipFile(io.BytesIO(artifact)) as z:
        dep = z.read("evidence/acquisition-r13/builddeps/crates/bytemuck-1.2.0.crate")
    require(sha(dep) == BYTEMUCK, "unreviewed bytemuck")
    return dep


def workspace(root, row, body, code, reference, materials=MATERIALS):
    fn = row["crate"] + "-" + row["version"] + ".crate"
    source = PKG / "cases" / row["a_id"] / "source" if row["side"] == "old" else reference
    unpack(source / fn, row["archive_sha256"], root / "subject")
    if row["patched_dependency_sha256"]:
        vendor = root / "bytemuck-1.2.0.crate"
        put(vendor, bytemuck(materials))
        unpack(vendor, BYTEMUCK, root / "bytemuck")
    client = root / "client"
    put(client / "Cargo.toml", body)
    put(client / "src/main.rs", code)
    return client


def key(row):
    return row["a_id"] + "-" + row["side"]


def inventory():
    raw = (BASE / "locks.json").read_bytes()
    locks = json.loads(raw)
    clients = list(endpoints())
    pins = {key(r): r["control_sha256"] for r, _, _ in clients}
    require(len(clients) == len(pins) == len(locks) == 20 and set(pins) == set(locks), "client set")
    require(sha(raw + json.dumps(pins, sort_keys=True).encode()) == SNAPSHOT, "client/lock snapshot")
    for item, body, code in clients:
        lock = locks[key(item)].encode()
        item.update(lock_sha256=sha(lock), lock_origin="new_offline_resolution")
        yield item, body, code, lock


def cache(tmp, registry):
    """Copy local sparse index entries only. Never fetch inactive dependency archives."""
    cache_root = tmp / "cargo/registry"
    entries = set()
    for _, _, _, lock in inventory():
        for dep in tomllib.loads(lock.decode())["package"]:
            if "source" in dep:
                entries.add((dep["name"], dep["version"], dep["checksum"]))
    for name, version, digest in sorted(entries):
        prefix = str(len(name)) if len(name) < 3 else ("3/" + name[0] if len(name) == 3
                                                       else name[:2] + "/" + name[2:4])
        rel = Path("index") / REGISTRY / ".cache" / prefix / name
        if not (registry / rel).is_file():
            continue  # Cargo reports missing offline records in the metadata phase.
        source = (registry / rel).read_bytes()
        rows = [json.loads(x) for x in source.split(b"\x00") if x.startswith(b"{")]
        require(any(x["vers"] == version and x["cksum"] == digest for x in rows), "index mismatch")
        if not (cache_root / rel).exists():
            put(cache_root / rel, source)
    config = Path("index") / REGISTRY / "config.json"
    if (registry / config).is_file():
        put(cache_root / config, (registry / config).read_bytes())


def scenario(item, profile):
    row = dict(item, profile=profile, target=TARGET, miriflags="", rustflags="", seed="default",
               repetitions=1, expected_stdout=EXPECTED[item["a_id"]].format(
                   debug=str(profile == "dev").lower()) + "\n")
    flags = ["--quiet", "--locked", "--offline", "--bin", "paired-control", "--target", TARGET]
    if profile == "release":
        flags.append("--release")
    opts = ["--features", row["client_feature"]] if row["client_feature"] else []
    return row, [META + opts, ["cargo", "check"] + flags + opts, ["cargo", "miri", "run"] + flags + opts]


def guard(meta, cwd, row):
    packages = {p["name"]: p for p in meta["packages"]}
    client, subject = packages["paired-control"], packages[row["crate"]]
    names = {"paired-control", row["crate"]}
    external = row["a_id"] == "A-020" and row["side"] == "reference"
    if external:
        names.add("bytemuck")
        dep = packages["bytemuck"]
        require(dep["version"] == "1.2.0" and dep["source"] is None
                and Path(dep["manifest_path"]) == cwd.parent / "bytemuck/Cargo.toml",
                "unexpected external dependency")
    require(set(packages) == names and len(meta["packages"]) == len(names), "unreviewed package")
    require(Path(client["manifest_path"]) == cwd / "Cargo.toml"
            and Path(subject["manifest_path"]) == cwd.parent / "subject/Cargo.toml"
            and client["source"] is None and subject["source"] is None
            and subject["version"] == row["version"], "wrong binding")
    require(not any(set(t["kind"]) & {"custom-build", "proc-macro"}
                    for p in packages.values() for t in p["targets"]), "unreviewed build step")
    require([Path(t["src_path"]) for t in client["targets"] if "bin" in t["kind"]]
            == [cwd / "src/main.rs"], "wrong entry")
    nodes = {n["id"]: n for n in meta["resolve"]["nodes"]}
    require(meta["resolve"]["root"] == client["id"] and
            nodes[client["id"]]["dependencies"] == [subject["id"]] and
            nodes[subject["id"]]["dependencies"] == ([packages["bytemuck"]["id"]] if external else []),
            "unexpected active closure")
    return {n: dict(version=p["version"], features=sorted(nodes[p["id"]]["features"]))
            for n, p in sorted(packages.items())}


def check_features(row):
    features = [row["client_feature"]] if row["client_feature"] else []
    expected = {"paired-control": features, row["crate"]: []}
    if row["a_id"] == "A-065":
        expected["nanorand"] = ["chacha", "default", "pcg64", "std", "tls", "wyrand"]
    if key(row) == "A-020-reference":
        expected.update(rgb=["as-bytes", "bytemuck", "default"], bytemuck=[])
    require({n: p["features"] for n, p in row["active"].items()} == expected, "feature drift")


def status(row):
    phases = row["phases"]
    last = phases[-1]
    if last["exit_code"] != 0:
        return last["phase"] + "_failed"
    require(len(phases) == 3, "missing successful phase")
    return "matched" if last["stdout"] == row["expected_stdout"] else "output_mismatch"


def run(args):
    stderr = {}
    require(not args.run.with_suffix(".stderr.json").exists(), "use a new stderr file")
    with tempfile.TemporaryDirectory() as folder, args.run.open("x", encoding="utf8") as out:
        tmp = Path(folder).resolve()
        env = {k: os.environ[k] for k in ("PATH", "HOME", "RUSTUP_HOME", "RUSTUP_TOOLCHAIN") if k in os.environ}
        env.update(TMPDIR=str(tmp), CARGO_HOME=str(tmp/"cargo"), CARGO_NET_OFFLINE="true", MIRIFLAGS="", RUSTFLAGS="")
        def version(*cmd):
            return subprocess.check_output(cmd, cwd=tmp, env=env, text=True, timeout=60).strip()
        tools = dict(rustc=version("rustc", "-vV"), cargo=version("cargo", "-V"),
                     miri=version("cargo", "miri", "--version"))
        require("host: " + TARGET in tools["rustc"].splitlines(), "unsupported host")
        cache(tmp, args.registry)
        for item, body, code, lock in inventory():
            for profile in profiles(item):
                row, commands = scenario(item, profile)
                cwd = workspace(tmp / key(row) / profile, row, body, code, args.reference_dir, args.materials)
                put(cwd / "Cargo.lock", lock)
                row.update(tools=tools, phases=[], active=None)
                def clean(s):
                    return s.replace(str(tmp), "<TEMP>").replace(str(Path.home()), "<HOME>")
                for phase, cmd in zip(("metadata", "compile", "control"), commands):
                    t = time.monotonic()
                    result = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=180)
                    text = clean(result.stderr)
                    digest = sha(text.encode())
                    stderr[digest] = text
                    row["phases"].append(dict(phase=phase, command=cmd, exit_code=result.returncode,
                        duration_ms=round(1000 * (time.monotonic() - t)),
                        stdout=clean(result.stdout) if phase != "metadata" else None, stderr_sha256=digest))
                    if result.returncode:
                        break
                    if phase == "metadata":
                        row["active"] = guard(json.loads(result.stdout), cwd, row)
                        check_features(row)
                require((cwd/"Cargo.lock").read_bytes() == lock and (cwd/"src/main.rs").read_bytes() == code
                        and (cwd/"Cargo.toml").read_bytes() == body, "client drift")
                row["status"] = status(row)
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
                print(key(row), profile, row["status"], flush=True)
    put(args.run.with_suffix(".stderr.json"), (json.dumps(stderr, ensure_ascii=False, indent=2) + "\n").encode())


def profiles(item):
    return ("dev", "release") if item["a_id"] == "A-117" else ("dev",)


def verify(path=SAVED, reference=None):
    if path.resolve() == SAVED.resolve():
        require(sha(path.read_bytes()) == SAVED_SHA, "published snapshot changed")
    saved = [json.loads(s) for s in path.read_text(encoding="utf8").splitlines()]
    stderr = json.loads(path.with_suffix(".stderr.json").read_text(encoding="utf8"))
    require(all(sha(text.encode()) == digest for digest, text in stderr.items()), "stderr digest")
    require({p["stderr_sha256"] for r in saved for p in r["phases"]} == set(stderr), "stderr coverage")
    expected = [scenario(r, p) for r, _, _, _ in inventory() for p in profiles(r)]
    require(len(saved) == len(expected) == 22, "incomplete runs")
    for row, (record, commands) in zip(saved, expected):
        require(all(row[k] == val for k, val in record.items()), "mismatched identity")
        if row["side"] == "reference" and reference:
            archive = reference / (row["crate"] + "-" + row["version"] + ".crate")
            require(sha(archive.read_bytes()) == record["archive_sha256"], "archive drift")
        tools = row["tools"]
        require(tools == saved[0]["tools"] and tools["cargo"] and tools["miri"]
                and "host: " + TARGET in tools["rustc"].splitlines(), "toolchain mismatch")
        phases = row["phases"]
        require(0 < len(phases) <= 3 and not any(p["exit_code"] for p in phases[:-1]), "unexpected phase")
        for p, phase, cmd in zip(phases, ("metadata", "compile", "control"), commands):
            require(p["phase"] == phase and p["command"] == cmd and type(p["exit_code"]) is int
                    and p["stderr_sha256"] in stderr and p["duration_ms"] >= 0, "invalid phase")
        if phases[0]["exit_code"] == 0:
            deps = {"paired-control": "0.0.0", row["crate"]: row["version"]}
            if key(row) == "A-020-reference":
                deps["bytemuck"] = "1.2.0"
            require({n: p["version"] for n, p in row["active"].items()} == deps, "dependency drift")
            check_features(row)
        else:
            require(row["active"] is None, "invalid binding")
        require(row["status"] == status(row), "status drift")
    return saved


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, help="execute only these legal clients, writing a new JSONL file")
    parser.add_argument("--materials", type=Path, default=MATERIALS)
    parser.add_argument("--registry", type=Path, default=Path.home()/".cargo/registry")
    parser.add_argument("--reference-dir", type=Path)
    parser.add_argument("--verify", type=Path, help="validate another receipt file")
    args = parser.parse_args()
    if args.run:
        require(args.reference_dir and not args.verify, "specify --reference-dir with --run")
        run(args)
    if args.reference_dir:
        bytemuck(args.materials)
    records = verify(args.run or args.verify or SAVED, args.reference_dir)
    print(Counter(r["status"] for r in records))
    if any(r["status"] != "matched" for r in records):
        raise SystemExit(1)
