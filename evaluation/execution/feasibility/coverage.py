"""Validate that each targeted test in the private index exists by byte identity.
No code or archive paths are written. Project witnesses provide scope only, never a passing result.
"""

from baseline import *
from corpus import objects, Counter, defaultdict, PurePosixPath, sha
import score as sc
from projects import tomllib
from source_records import TASKS


def contracted():
    index = dict(sc.goal_map())
    for n in sorted(sc.EXPANSIONS):
        part = sc.expanded_map(n)
        check(not set(index) & set(part), "duplicate evidence identity")
        index.update(part)
    by_input = defaultdict(set)
    for i, t in frozen(88).items():
        for q in t["requirements"]:
            if q["kind"] != "target":
                continue
            x = index.pop(q["binding"])
            check(
                x["a_id"] == i
                and x["task"] == t["id"]
                and x["slot"] == q["slot"]
                and valid(x["client"])
                and valid(x["selector"]),
                "wrong check identity",
            )
            by_input[x["client"]].add((i, q["slot"].rsplit("/", 1)[0]))
    check(not index and len(by_input) == 163, "unaccounted input")
    return by_input


def coverage():
    pins = contracted()
    stats = Counter()
    items = defaultdict(list)
    manifests = {}
    locks = {}
    seen = defaultdict(set)

    def remember(parent, n, b):
        if not parent:
            return
        path = PurePosixPath(n)
        if path.name in ("Cargo.toml", "Cargo.lock"):
            store = manifests if path.name == "Cargo.toml" else locks
            tag = (parent, path.parent)
            check(tag not in store or store[tag][0] == sha(b), "conflicting manifest")
            store[tag] = (sha(b), b)
        elif path.suffix == ".rs":
            stats["rust_source_positions"] += 1
            h = sha(b)
            if h in pins:
                items[h].append((parent, path))

    for _ in objects(stats, remember):
        pass
    for h, cases in pins.items():
        for i, g in cases:
            t = TASKS[i]
            for parent, path in items[h]:
                basis = next(((parent, p) for p in path.parents if (parent, p) in manifests), None)
                role = "no_direct_binding"
                proof = [h, parent]
                if basis:
                    p, m = manifests[basis]
                    proof.append(p)
                    if basis in locks:
                        lock, b = locks[basis]
                        proof.append(lock)
                        try:
                            deps = tomllib.loads(m.decode())["dependencies"]
                            versions = {
                                r["version"]
                                for r in tomllib.loads(b.decode())["package"]
                                if r["name"] == t["crate"]
                            }
                            if any(
                                (v.get("package", k) if isinstance(v, dict) else k) == t["crate"]
                                for k, v in deps.items()
                            ):
                                if versions == {t["version"]}:
                                    role = "old"
                                elif versions == {t["reference_endpoint"]}:
                                    role = "reference"
                                elif versions:
                                    role = "other_or_multiple"
                        except (UnicodeDecodeError, ValueError, KeyError):
                            pass
                seen[i].add((g, role, mark(proof)))
    rows = []
    base = indexed(read_csv(HERE / "P5.90/baseline.csv"))
    for i in sorted(base):
        goals = {g for h, pairs in pins.items() for a, g in pairs if a == i}
        check(len(goals) == int(base[i]["goals"]), "target count")
        records = sorted(seen[i])
        fields = {
            k: len({g for g, r, h in records if r == k})
            for k in ["old", "reference", "other_or_multiple", "no_direct_binding"]
        }
        rows.append(
            dict(
                a_id=i,
                goals=len(goals),
                exact_source_found=len({g for g, _, _ in records}),
                **fields,
                investigation_digest=mark(records)
            )
        )
    group = Counter()
    for r in rows:
        for k in [
            "goals",
            "exact_source_found",
            "old",
            "reference",
            "other_or_multiple",
            "no_direct_binding",
        ]:
            group[k] += r[k]
    return rows, dict(
        scan=dict(stats),
        unique_inputs=len(pins),
        unique_matched_inputs=sum(bool(items[h]) for h in pins),
        counts=dict(group),
    )


if __name__ == "__main__":
    a = settings()
    rows, s = coverage()
    print(s, flush=True)
    print("unmatched", [r["a_id"] for r in rows if r["exact_source_found"] != r["goals"]])
    publish({"P5.95/coverage.csv": rows, "P5.95/coverage.json": s}, a.create)
