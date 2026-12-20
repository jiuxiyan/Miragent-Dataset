"""Recalculate release identities and validate the catalog without extracting files."""

from baseline import *
import population  # Initialize paths shared with the release checks.
from source_records import PINS, TASKS, archives, original_bytes, fingerprint
from projects import tomllib
import tarfile
from collections import Counter
from pathlib import PurePosixPath


def tree(p, h, name, version):
    b = original_bytes(p)
    check(hashlib.sha256(b).hexdigest() == h and p.stem == name + "-" + version, "package identity")
    files = {}
    with tarfile.open(fileobj=io.BytesIO(b), mode="r:gz") as z:
        for item in z:
            if item.isdir():
                continue
            prefix, sep, k = item.name.partition("/")
            check(
                prefix == p.stem
                and sep
                and item.isfile()
                and k not in files
                and not set(k.split("/")) & {"", ".", ".."}
                and "\\" not in k
                and item.size <= 256 * 1024**2,
                "indirect file",
            )
            raw = z.extractfile(item).read()
            files[k] = hashlib.sha256(raw).hexdigest()
            if k == "Cargo.toml":
                meta = tomllib.loads(raw.decode())["package"]
                check((meta["name"], meta["version"]) == (name, version), "wrong package metadata")
    check("Cargo.toml" in files and any(k.endswith(".rs") for k in files), "invalid release")
    return files


def build():
    cases = frozen(88)
    index = indexed(read_csv(EX.parent / "data/endpoints.csv"))
    result = []
    for i, t in cases.items():
        meta = TASKS[i]
        check(
            all(
                index[i][k] == meta[k]
                for k in (
                    "case_id",
                    "crate",
                    "version",
                    "source_sha256",
                    "reference_endpoint",
                    "reference_sha256",
                )
            ),
            "catalog mismatch",
        )
        ends = {}
        for s, p, h in archives(meta):
            v = meta["version" if s == "old" else "reference_endpoint"]
            check(h == PINS[i, s]["archive_sha256"], "archive mismatch")
            files = tree(p, h, meta["crate"], v)
            check(fingerprint(files) == PINS[i, s]["source_tree"] == t[s], "different tree")
            ends[s] = files
        old, ref = ends["old"], ends["reference"]
        check(old != ref and t["old"] != t["reference"], "same release")
        rs = {n for n in set(old) | set(ref) if n.endswith(".rs") and old.get(n) != ref.get(n)}
        check(rs, "no Rust file changes")
        result.append(
            dict(
                a_id=i,
                group=t["group"],
                package=meta["crate"],
                original_version=meta["version"],
                reference_version=meta["reference_endpoint"],
                old_archive=meta["source_sha256"],
                reference_archive=meta["reference_sha256"],
                old_tree=t["old"],
                reference_tree=t["reference"],
                original_files=len(old),
                reference_files=len(ref),
                different_rust_paths=len(rs),
                contract=t["id"],
            )
        )
    return result


if __name__ == "__main__":
    a = settings()
    rows = build()
    stats = dict(
        ids=len(rows),
        original_files=sum(r["original_files"] for r in rows),
        reference_files=sum(r["reference_files"] for r in rows),
        packages=len({r["package"] for r in rows}),
        distinct_pairs=len({(r["old_tree"], r["reference_tree"]) for r in rows}),
        distinct_groups=len({r["group"] for r in rows}),
    )
    publish({"P5.94/pairs.csv": rows, "P5.94/packages.json": stats}, a.create)
    print(stats)
