"""Recompute combined scores from sealed selections and independently pinned runner stores."""

from collections import Counter, defaultdict
from fractions import Fraction

from .common import (
    VERSION,
    check,
    digest,
    directory,
    files,
    fresh,
    hashes,
    load,
    mark,
    packed,
    read,
    save,
    sha,
    write,
)
from .intake import EXPLICIT, implementation, reopen, trial, waves


def aggregate(data, ids, results):
    groups = defaultdict(Counter)
    counts = Counter()
    outcomes = Counter()
    for t in ids:
        row = results[t]
        state = row["status"]
        check(
            state in ("pass", "failed", "unresolved")
            and ((state == "pass") == (row["outcome"] == "pass")),
            "invalid outcome " + t,
        )
        counts[state] += 1
        outcomes[row["outcome"]] += 1
        groups[data.rows[t]["family_id"]][state] += 1
    n = len(ids)
    missing = counts["unresolved"]
    solved = counts["pass"]
    check(n and n == sum(counts.values()), "denominator mismatch")

    def macro(upper):
        return float(
            sum(
                Fraction(g["pass"] + (g["unresolved"] if upper else 0), sum(g.values()))
                for g in groups.values()
            )
            / len(groups)
        )

    return dict(
        denominator=n,
        fixed=solved,
        failed=counts["failed"],
        unresolved=missing,
        outcomes=dict(outcomes),
        rate=None if missing else solved / n,
        group_count=len(groups),
        group_macro_rate=None if missing else macro(False),
        rate_bounds=[solved / n, (solved + missing) / n],
        group_macro_bounds=[macro(False), macro(True)],
    )


def join(data, doc, measured):
    active = {t for t, row in doc["selected"].items() if row["state"] == "delivered"}
    check(
        measured.keys() == active and len({v["trial"] for v in measured.values()}) == len(active),
        "missing, extra or reused trial",
    )
    results = {}
    for t in data.ids:
        state = doc["selected"].get(t, {}).get("state", "not_submitted")
        if t in measured:
            item = measured[t]
            check(item["trial"] and state == "delivered", "invalid trial")
        else:
            check(
                state in (*EXPLICIT, "unchanged", "reverted_to_parent", "not_submitted")
                or (data.ds == "realworld" and state == "invalid_edit"),
                "missing evidence",
            )
            item = dict(
                status="unresolved" if state == "not_submitted" else "failed",
                outcome=state,
                trial=None,
            )
        results[t] = dict(
            task_id=t,
            parent_id=data.rows[t]["parent_id"],
            family_id=data.rows[t]["family_id"],
            key=data.config[t]["key"],
            selection=state,
            **item,
        )
    strata = {}
    for kind in ("original", "mutation"):
        ids = [t for t in results if data.rows[t]["origin"] == kind]
        if ids:
            strata[kind] = aggregate(data, ids, results)
    return dict(
        schema=VERSION + "/score/1",
        dataset=data.ds,
        release=data.release,
        original_only=data.original_only,
        taskset=data.taskset,
        method=doc["method"],
        selection=mark(doc),
        selected=len(doc["selected"]),
        measured=len(active),
        strata=strata,
        results=list(results.values()),
        **aggregate(data, data.ids, results),
    )


def target_stores(folder, pin, plan_pin, schedule):
    check(
        (folder is None) == (pin is None), "supply both the target folder and its independent pin"
    )
    if folder is None:
        return {}
    folder = directory(folder)
    check(digest(pin) and sha(read(folder / "targets.json")) == pin, "external inventory pin")
    doc = load(folder / "targets.json")
    check(
        set(doc) == {"plan_pin", "waves"}
        and doc["plan_pin"] == plan_pin
        and type(doc["waves"]) is dict
        and doc["waves"]
        and doc["waves"].keys() <= schedule.keys(),
        "unbound external target wave",
    )
    stores = {}
    for k, h in doc["waves"].items():
        path = folder / k
        check(
            digest(h) and directory(path) == path and sha(read(path / "manifest.json")) == h,
            "wrong target store",
        )
        stores[k] = (path, h)
    return stores


def replay(root, data, doc, active, manifest):
    measured = {}
    ds = data.ds
    schedule = dict(waves(data, doc))
    check(
        manifest["waves"].keys() == schedule.keys()
        and len({v["run"] for v in schedule.values()}) == len(schedule),
        "wave coverage",
    )
    check({p.name for p in (root / "measurements").iterdir()} == set(schedule), "unexpected wave")
    for name, wave in schedule.items():
        folder = root / "measurements" / name
        rec = manifest["waves"][name]
        check(
            rec["wave"] == mark(wave)
            and digest(rec["pin"])
            and mark(hashes(folder)) == rec["tree"],
            "changed receipt " + name,
        )
        prepared = trial(data, doc, wave, active)
        if ds == "realworld":
            from .real import rescore
        else:
            from .miri import rescore
        per_parent = rescore(prepared, folder, rec["pin"])
        check(
            per_parent.keys() == wave["submitted"].keys(), "wrong application of a parent contract"
        )
        for i, t in wave["submitted"].items():
            check(t not in measured and data.rows[t]["parent_id"] == i, "duplicate result")
            measured[t] = per_parent[i]
    return join(data, doc, measured)


def measure(args):
    plan = directory(args.plan)
    data, doc, active = reopen(plan, args.pin)
    check(
        data.ds == "realworld" or not (args.targets or args.targets_pin or args.strict),
        "external targets and strict host checks are Real-world options",
    )
    schedule = dict(waves(data, doc))
    external = target_stores(args.targets, args.targets_pin, args.pin, schedule)
    check(args.runtime or not schedule, "live measurement needs a runtime")
    runtime = directory(args.runtime) if args.runtime else None
    env = None
    if schedule and data.ds == "realworld":
        from . import real

        env = real.doctor(runtime)
    root = fresh(args.out, plan, runtime, directory(args.targets) if args.targets else None)
    for k in files(plan):
        save(root / "plan" / k, read(plan / k))
    data, doc, active = reopen(root / "plan", args.pin)
    (root / "measurements").mkdir()
    manifest = dict(
        schema=VERSION + "/receipt/1",
        plan_pin=args.pin,
        implementation=implementation(),
        targets_pin=args.targets_pin,
        strict=args.strict,
        waves={},
    )
    for name, wave in schedule.items():
        dest = root / "measurements" / name
        prepared = trial(data, doc, wave, active)
        if data.ds == "miri":
            from . import miri

            dest.mkdir()
            pin = miri.measure(prepared, dest, runtime, args.jobs)
        else:
            pin = real.measure(
                prepared,
                dest,
                runtime,
                env,
                args.jobs,
                external.get(name, (None, None)),
                args.strict,
            )
        manifest["waves"][name] = dict(wave=mark(wave), pin=pin, tree=mark(hashes(dest)))
    if env is not None:
        check(env == real.doctor(runtime), "runtime changed during execution")
    check(
        manifest["implementation"] == implementation() == doc["implementation"], "evaluator changed"
    )
    result = replay(root, data, doc, active, manifest)
    manifest["score"] = write(root / "score.json", result)
    check(reopen(root / "plan", args.pin)[1] == doc, "selection changed during evaluation")
    receipt = write(root / "receipt.json", manifest)
    return dict(result, receipt_pin=receipt)


def score(path, pin):
    root = directory(path)
    check(
        digest(pin) and sha(read(root / "receipt.json")) == pin, "independent receipt pin mismatch"
    )
    check(
        {p.name for p in root.iterdir()} == {"receipt.json", "plan", "measurements", "score.json"}
        and directory(root / "plan") == root / "plan"
        and directory(root / "measurements") == root / "measurements",
        "run inventory",
    )
    manifest = load(root / "receipt.json")
    check(
        manifest["schema"] == VERSION + "/receipt/1"
        and manifest["implementation"] == implementation(),
        "wrong implementation",
    )
    data, doc, active = reopen(root / "plan", manifest["plan_pin"])
    report = replay(root, data, doc, active, manifest)
    check(
        read(root / "score.json") == packed(report) and sha(packed(report)) == manifest["score"],
        "reconstructed score differs",
    )
    return dict(report, receipt_pin=pin)
