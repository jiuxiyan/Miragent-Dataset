"""Bind combined task IDs to existing, byte-preserved test protocols."""

from collections import Counter, defaultdict
import re

from .common import (
    DATA,
    ROOT,
    NAMES,
    LICENSES,
    VERSION,
    by,
    check,
    csvrows,
    digest,
    files,
    hashes,
    jsonl,
    mark,
    read,
    records,
    safe,
    sha,
    table,
)

FIELDS = (
    "task_id",
    "parent_id",
    "origin",
    "family_id",
    "split_unit",
    "isolation_group",
    "fold",
    "category",
    "operator",
    "targets",
    "semantic_checks",
    "input_group",
    "entry",
)
OPERATORS = {"VR", "FR", "SS", "SM", "CF", "XF", "IC", "COMB"}


def catalogs(ds):
    """Recompute each target and semantic binding from its public parent protocol."""
    if ds == "miri":
        d = ROOT / "evaluation/miri"
        cases = by(csvrows(ROOT / NAMES[ds] / "index.csv"), "id")
        held = by(records(d / "heldout.jsonl"), "id")
        tasks = by(records(d / "tasks.jsonl"), "id")
        cfg = by(records(ROOT / NAMES[ds] / "configurations.jsonl"), "slot")
        check(tasks.keys() == cases.keys() == held.keys(), "Miri parents")
        for i, r in tasks.items():
            h = held[i]
            targets = []
            for q in r["requirements"]:
                if q["kind"] == "semantic":
                    check(q["binding"] == h["binding"], "Miri semantic binding")
                    continue
                slot = q["slot"]
                check(
                    q["kind"] == "target"
                    and cfg[slot]["id"] == i
                    and cfg[slot]["input_sha256"] == r["input"],
                    "Miri target binding",
                )
                targets.append(dict(slot=slot, binding=q["binding"], available=True))
            check(
                {p["slot"] for p in h["plans"] if p["kind"] == "target"}
                == {q["slot"] for q in targets}
                and len(targets) == int(cases[i]["ui_count"]),
                "Miri schedule",
            )
            count = sum(p["repeat"] for p in h["plans"] if p["kind"] != "target")
            yield (
                i,
                dict(
                    family_id=r["group"],
                    split_unit=r["group"],
                    category=cases[i]["category"],
                    entry=r["editable"][0],
                    contract=r["contract"],
                    targets=targets,
                    semantic=h["binding"],
                    semantic_checks=count,
                ),
            )
    else:
        d = ROOT / "evaluation/realworld/P5.145"
        held = by(records(d / "heldout.jsonl"), "a_id")
        tasks = by(records(d / "tasks.jsonl"), "a_id")
        units = by(csvrows(d / "units.csv"), "a_id")
        cfg = by(csvrows(d / "requirements.csv"), "binding")
        check(tasks.keys() == units.keys() == held.keys(), "Real-world parents")
        for i, r in tasks.items():
            h = held[i]
            targets = []
            for b in r["bindings"]:
                q = cfg[b]
                check(q["a_id"] == i and q["contract"] == r["contract"], "fr-8 target binding")
                targets.append(dict(slot=q["slot"], binding=b, available=(i == "R-105")))
            count = len(h["inherited"]["parts"]) + len(h["supplements"])
            check(
                len(targets) == r["configurations"]
                and count == r["subchecks"]
                and h["binding"] == r["heldout"],
                "fr-8 schedule",
            )
            yield (
                i,
                dict(
                    family_id=r["group"],
                    split_unit=units[i]["crate_unit"],
                    category="A" if i <= "R-090" else "L",
                    entry="",
                    contract=r["contract"],
                    targets=targets,
                    semantic=h["binding"],
                    semantic_checks=count,
                ),
            )


def configuration(ds, row, contract, tree):
    keys = ("contract", "targets", "semantic", "semantic_checks")
    registration = dict(
        version=VERSION,
        dataset=ds,
        task_id=row["task_id"],
        parent_id=row["parent_id"],
        inputs=mark(tree),
        **{k: contract[k] for k in keys},
    )
    return dict(registration, key=mark(registration))


def catalogs_bytes(ds, rows, trees):
    parents = dict(catalogs(ds))
    entries, config, inventory = [], [], []
    groups = {}
    for t in sorted(rows):
        row = rows[t]
        i = row["parent_id"]
        base = parents[i]
        tree = trees[t]
        entry = base["entry"]
        view = tree[entry] if entry else mark(tree)
        key = (base["split_unit"], view)
        record = dict(
            task_id=t,
            parent_id=i,
            origin="original" if t == i else "mutation",
            family_id=base["family_id"],
            split_unit=base["split_unit"],
            isolation_group=row["isolation_group"],
            fold=int(row["fold"]),
            category=base["category"],
            operator=row["operator"],
            targets=len(base["targets"]),
            semantic_checks=base["semantic_checks"],
            input_group=groups.setdefault(key, t),
            entry=entry,
        )
        entries.append(record)
        config.append(configuration(ds, record, base, tree))
        inventory.append(dict(task_id=t, files=tree))
    return {
        "index.csv": table(entries, FIELDS),
        "configurations.jsonl": jsonl(config),
        "files.jsonl": jsonl(inventory),
    }


def totals(rows, config, trees, ds):
    n = len(rows)
    variants = [r for r in rows.values() if r["origin"] == "mutation"]
    all_checks = [q for r in config.values() for q in r["targets"]]
    return dict(
        tasks=n,
        originals=n - len(variants),
        variants=len(variants),
        covered_parents=len({r["parent_id"] for r in variants}),
        families=len({r["family_id"] for r in rows.values()}),
        split_units=len({r["split_unit"] for r in rows.values()}),
        isolation_groups=len({r["isolation_group"] for r in rows.values()}),
        input_groups=len({r["input_group"] for r in rows.values()}),
        inputs=sum(len(trees[t]) for t in rows) + (3 if ds == "miri" else 0),
        targets=len(all_checks),
        public_targets=sum(q["available"] for q in all_checks),
        semantic_checks=sum(r["semantic_checks"] for r in config.values()),
        operators=dict(Counter(r["operator"] for r in variants)),
        folds=dict(Counter(str(r["fold"]) for r in rows.values())),
    )


def assert_groups(ds, rows, trees):
    parents = dict(catalogs(ds))
    check({t for t, r in rows.items() if t == r["parent_id"]} == set(parents), "parent coverage")
    owner = {}
    selections = defaultdict(list)
    for t, row in rows.items():
        i = row["parent_id"]
        f = row["fold"]
        check(
            i in parents and (t == i or re.fullmatch(re.escape(i) + r"-v[0-9]{2,}", t)),
            "invalid task " + t,
        )
        check(
            f in "12345"
            and len(f) == 1
            and row["isolation_group"] in rows
            and row["isolation_group"] == rows[i]["isolation_group"],
            "split of " + i,
        )
        check(row["operator"] == "" if t == i else row["operator"] in OPERATORS, "operator " + t)
        for k in ("parent_id", "family_id", "split_unit", "isolation_group", "input_group"):
            check(owner.setdefault((k, row[k]), f) == f, "fold separation " + k)
        check(trees[t] and all(safe(p) and digest(h) for p, h in trees[t].items()), "input record")
        check(trees[i].keys() == trees[t].keys(), "file layout differs " + t)
        changed = {p for p, h in trees[t].items() if trees[i][p] != h}
        check(
            len(changed) == int(t != i) and all(p.endswith(".rs") for p in changed),
            "visible delta " + t,
        )
        if ds == "miri":
            check(changed <= {row["entry"]}, "read-only file " + t)
        ident = trees[t][row["entry"]] if row["entry"] else mark(trees[t])
        check(owner.setdefault(("visible", ident), f) == f, "duplicate across folds")
        selections[row["input_group"]].append(t)
    return {k: sorted(v) for k, v in selections.items()}


class Dataset:
    def __init__(self, ds, original_only=False):
        from .pin import RELEASE

        self.ds, self.original_only = ds, original_only
        self.root = DATA / NAMES[ds]
        self.inputs = self.root / "inputs"
        self.base = ROOT / NAMES[ds] / "inputs"
        check(
            self.inputs.resolve() == self.inputs and self.base.resolve() == self.base,
            "redirected dataset",
        )
        raw = read(DATA / "manifest.json")
        check(sha(raw) == RELEASE, "wrong dataset manifest")
        self.release = RELEASE
        from .common import parse

        memo = parse(raw)
        check(memo["version"] == VERSION and set(memo["datasets"]) == set(NAMES), "version")
        self.manifest = memo["datasets"][ds]
        for k, h in self.manifest["catalogs"].items():
            check(sha(read(self.root / k)) == h, "catalog digest " + k)
        full = by(csvrows(self.root / "index.csv"), "task_id")
        all_cfg = by(records(self.root / "configurations.jsonl"), "task_id")
        all_files = {v["task_id"]: v["files"] for v in records(self.root / "files.jsonl")}
        check(full.keys() == all_cfg.keys() == all_files.keys(), "incomplete catalog")
        self.groups = assert_groups(ds, full, all_files)
        rebuilt = catalogs_bytes(ds, full, all_files)
        check(all(read(self.root / k) == b for k, b in rebuilt.items()), "changed protocol")
        check(len({v["key"] for v in all_cfg.values()}) == len(full), "duplicate test identity")
        self.rows = {t: r for t, r in full.items() if not original_only or r["parent_id"] == t}
        self.config = {t: all_cfg[t] for t in self.rows}
        self.trees = {t: all_files[t] for t in self.rows}
        self.ids = sorted(self.rows)
        self.taskset = mark([RELEASE, ds, original_only, self.ids])
        self.summary = totals(self.rows, self.config, self.trees, ds)
        if not original_only:
            check(self.manifest["counts"] == self.summary, "incorrect manifest counts")
        if ds == "miri":
            self.meta = by(records(self.base / "inputs.jsonl"), "id")
            all_meta = []
            for t, row in full.items():
                meta = self.meta[row["parent_id"]]
                entry = row["entry"]
                check(
                    meta["editable"] == [entry]
                    and meta["constraints"] == all_files[t]["REQUIREMENTS.md"],
                    "task constraints",
                )
                all_meta.append(dict(meta, id=t, entry=t + "/" + entry, sha256=all_files[t][entry]))
            check(
                sha(jsonl(all_meta)) == self.manifest["metadata"]["inputs.jsonl"], "Miri metadata"
            )

    def choose(self, ids=None, fold=None):
        check(ids is None or fold is None, "choose IDs or a fold")
        if fold is not None:
            ids = [t for t in self.ids if self.rows[t]["fold"] == str(fold)]
        items = self.ids if ids is None else ids
        check(
            items and len(items) == len(set(items)) and set(items) <= self.rows.keys(),
            "unknown, empty or repeated selection",
        )
        return sorted(items)

    def metadata(self, ids):
        if self.ds != "miri":
            return {}
        rows = []
        for t in ids:
            r = self.rows[t]
            meta = self.meta[r["parent_id"]]
            entry = r["entry"]
            rows.append(dict(meta, id=t, entry=t + "/" + entry, sha256=self.trees[t][entry]))
        return {**{k: read(self.base / k) for k in LICENSES}, "inputs.jsonl": jsonl(rows)}

    def inputs_for(self, t):
        root = self.inputs / t
        check(
            root.resolve() == root and set(files(root)) == self.trees[t].keys(),
            "task file layout " + t,
        )
        result = {k: read(root / k) for k in self.trees[t]}
        check({k: sha(b) for k, b in result.items()} == self.trees[t], "changed input " + t)
        return result

    def enumerate(self, ids):
        for t in ids:
            for k, b in self.inputs_for(t).items():
                yield t + "/" + k, b
        for k, b in self.metadata(ids).items():
            check(
                k == "inputs.jsonl" or sha(b) == self.manifest["metadata"][k],
                "metadata mismatch " + k,
            )
            yield k, b

    def verify(self, deep=False):
        check(not self.original_only, "verify the complete release")
        parents = [t for t in self.ids if self.rows[t]["parent_id"] == t]
        prev = {k: sha(b) for k, b in self.enumerate(parents)}
        check(prev == hashes(self.base), "original byte mismatch")
        all_inputs = {k: sha(b) for k, b in self.enumerate(self.ids)}
        check(set(files(self.inputs)) == set(all_inputs), "missing or unlisted input file")
        check(
            {k: sha(read(self.inputs / k)) for k in self.metadata(self.ids)}
            == self.manifest["metadata"]
            == {k: all_inputs[k] for k in self.metadata(self.ids)},
            "changed metadata",
        )
        check(mark(all_inputs) == self.manifest["tree"], "input tree")
        check(
            set(files(self.root))
            == {"inputs/" + k for k in all_inputs} | set(self.manifest["catalogs"]) | {"README.md"},
            "unlisted data file",
        )
        if deep and self.ds == "realworld":
            from .real import verify_masks

            verify_masks(self)
        return dict(verified=True, original_files=len(prev), tree=mark(all_inputs), **self.summary)
