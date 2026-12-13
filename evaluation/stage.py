"""Assemble a checksum-checked staging area. Does not run any sample."""
import argparse
import hashlib
import json
import re
import shutil
import tempfile
from pathlib import Path
try:
    import tomllib
except ImportError:
    import tomli as tomllib

HERE = Path(__file__).resolve().parent
PKG = HERE.parent / "Miragent-A120"
DATA = HERE / "data"
BIND = "../../subject"


def require(value, message):
    if not value:
        raise ValueError(str(message))


def rows(name):
    return [json.loads(x) for x in (DATA / name).read_text(encoding="utf8").splitlines()]


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def sums():
    entries = {}
    for s in (PKG / "SHA256SUMS").read_text(encoding="utf8").splitlines():
        key = s[66:]
        require(s[64:66] == "  " and key not in entries and not Path(key).is_absolute()
                and ".." not in Path(key).parts, key)
        entries[key] = s[:64]
    return entries


def verified(path, index):
    p = PKG / path
    require(not p.is_symlink() and PKG.resolve() in p.resolve().parents, path)
    raw = p.read_bytes()
    require(sha(raw) == index[path], "checksum mismatch: " + path)
    return raw


def put(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as out:
        out.write(raw)


def dep_dict(spec):
    return {"version": spec} if isinstance(spec, str) else spec


def redirect(text, target):
    """Only change the subject's source. Compare the entire parsed manifest afterward."""
    before = tomllib.loads(text)
    dep = dep_dict(before["dependencies"][target])
    before["dependencies"][target] = dep
    old = dep.get("path")
    dep["path"] = BIND
    if old:
        text, changes = re.subn(r'(\bpath\s*=\s*)"' + re.escape(old) + '"',
                                r'\1"' + BIND + '"', text)
    elif "[dependencies." + target + "]" in text:
        key = "[dependencies." + target + "]"
        changes = text.count(key)
        text = text.replace(key, key + '\npath = "' + BIND + '"')
    else:
        pattern = r'(?m)^' + re.escape(target) + r'\s*=\s*"([^"]+)"[ \t]*$'
        text, changes = re.subn(pattern, lambda m: target + ' = { version = "' +
                                m.group(1) + '", path = "' + BIND + '" }', text)
    require(changes == 1 and tomllib.loads(text) == before, "unexpected Cargo manifest edit")
    return text.encode()


def lock_copy(raw, case, project):
    """Keep all unrelated package pins and checksums."""
    text = raw.decode()
    crates = tomllib.loads(text)["package"]
    target = [p for p in crates if p["name"] == case["crate"] and p["version"] == case["version"]]
    require(len(target) == 1, "subject package missing or ambiguous")
    if "registry_target" in project["flags"]:
        require(target[0].get("checksum") == case["source_sha256"], "registry pin differs from archive")
        del target[0]["checksum"], target[0]["source"]
        chunks = text.split("[[package]]")
        for i, p in enumerate(crates, 1):
            if p is target[0]:
                chunks[i] = re.sub(r'(?m)^(?:source|checksum) = "[^"]+"\n', "", chunks[i])
        text = "[[package]]".join(chunks)
    if "lock_name" in project["flags"]:
        require(case["a_id"] == "A-059", "unreviewed lock discrepancy")
        old = [p for p in crates if p["name"] == "b226-harness" and "source" not in p]
        require(len(old) == 1 and old[0].get("dependencies") == ["dashmap"], "unexpected old lock")
        old[0]["name"] = project["original_package"]
        text = text.replace('name = "b226-harness"', 'name = "' + old[0]["name"] + '"')
    require(tomllib.loads(text)["package"] == crates and "source" not in target[0], "lock drift")
    return text.encode()


def stage(case, projects, dest, index):
    """Create one new directory or leave no partial output."""
    cid = case["a_id"]
    require(projects and len(projects) == case["harness_projects"], "missing original harness")
    require(all(p["a_id"] == cid for p in projects), "cross-case harness")
    require("adapter_review" not in case["flags"], "unreviewed test instrumentation")
    require("external_paths" not in case["flags"], "missing historical local dependencies")
    require(not dest.exists() and not dest.is_symlink(), "refusing to overwrite " + str(dest))
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(dir=str(dest.parent), prefix=".staging-"))
    receipts = []
    try:
        tree = case["source_tree"] + "/"
        require(index[case["source_archive"]] == case["source_sha256"], "source identity")
        require(tree.startswith("cases/" + cid + "/source/"), "unexpected source path")
        for path in sorted(index):
            if path.startswith(tree):
                put(tmp / "subject" / path[len(tree):], verified(path, index))
        pkg = tomllib.loads((tmp / "subject/Cargo.toml").read_text(encoding="utf8"))["package"]
        require((pkg["name"],pkg["version"]) == (case["crate"],case["version"]), "Cargo identity")
        for p in projects:
            name = p["project"]
            require(re.fullmatch(r"project-\d{2}", name), name)
            prefix = "cases/" + cid + "/harness-original/" + name + "/"
            local = tmp / "checks" / name
            raw = verified(prefix + "Cargo.toml", index)
            require(sha(raw) == p["original_manifest_sha256"], "harness drift")
            updated = redirect(raw.decode(), case["crate"])
            put(local / "Cargo.toml", updated)
            src = sorted(x[len(prefix):] for x in index if x.startswith(prefix+"src/"))
            require([x for x in src if x.endswith(".rs")] == p["src_files"], "harness inventory")
            for path in src:
                put(local / path, verified(prefix + path, index))
            if p["config_sha256"]:
                cfg = verified(prefix + ".cargo/config.toml", index)
                require(sha(cfg) == p["config_sha256"], "config drift")
                if "source_override" not in p["flags"]:
                    put(local / ".cargo/config.toml", cfg)
                elif tomllib.loads(cfg.decode()).get("net",{}).get("offline") is True:
                    put(local / ".cargo/config.toml", b"[net]\noffline = true\n")
            lock = None
            if p["lock_sha256"]:
                raw = verified(prefix + "Cargo.lock", index)
                require(sha(raw) == p["lock_sha256"], "lock drift")
                lock = lock_copy(raw, case, p)
            else:
                fresh = HERE / "locks" / cid / name / "Cargo.lock"
                if fresh.exists():
                    lock = fresh.read_bytes()
                    packages = tomllib.loads(lock.decode())["package"]
                    require(len(packages) == 2 and not any("source" in x for x in packages)
                            and {x["name"] for x in packages} == {case["crate"],p["original_package"]},
                            "unexpected derived lock closure")
            if lock:
                put(local / "Cargo.lock", lock)
            dep = tomllib.loads(updated.decode())["dependencies"][case["crate"]]
            require((local / dep["path"]).resolve() == (tmp / "subject").resolve(), "wrong tree")
            receipts.append({"project":name, "manifest_sha256":sha(updated),
                "lock_sha256":sha(lock) if lock else None, "features":dep.get("features",[]),
                "default_features":dep.get("default-features",True), "historical_flags":p["flags"]})
        put(tmp / "staging.json", (json.dumps({"a_id":cid,"case_id":case["case_id"],
            "source_sha256":case["source_sha256"],"state":"staged_only","projects":receipts},
            ensure_ascii=False, indent=2)+"\n").encode())
        tmp.rename(dest)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return receipts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", help="A-005 or all")
    parser.add_argument("out", type=Path, help="new directory outside the repository")
    args = parser.parse_args()
    out = args.out.resolve()
    require(not out.exists() and HERE.parent not in out.parents, "use a new external directory")
    cases, projects, index = rows("cases.jsonl"), rows("projects.jsonl"), sums()
    if args.case != "all":
        cases = [c for c in cases if c["a_id"] == args.case]
        require(len(cases)==1, "unknown case")
    for c in cases:
        cid = c["a_id"]
        if args.case == "all" and (not c["harness_projects"] or
                set(c["flags"]) & {"adapter_review","external_paths"}):
            print(cid, "held", c["queue"], c["flags"])
            continue
        receipt = stage(c, [p for p in projects if p["a_id"]==cid], out / cid, index)
        print(cid, "staged_only", len(receipt))


if __name__ == "__main__":
    main()
