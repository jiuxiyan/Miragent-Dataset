"""Freeze a user's single selection before any evaluation. Never accept outcome labels."""

from collections import Counter, defaultdict
from pathlib import Path
import re
import secrets

from .common import (
    ROOT,
    VERSION,
    check,
    digest,
    directory,
    files,
    fresh,
    load,
    mark,
    read,
    safe,
    save,
    sha,
    write,
    packed,
)
from .catalog import Dataset

EXPLICIT = ("no_patch", "method_timeout")


def implementation():
    paths = [ROOT / "dataset.py"] + list(Path(__file__).resolve().parent.glob("*.py"))
    return mark(
        {
            p.relative_to(ROOT).as_posix(): sha(read(p))
            for p in paths
            if not p.name.startswith("test_")
        }
    )


def collect(data, root):
    result = {}
    for k in files(root):
        if data.ds == "miri" and "/" not in k:
            result[k] = read(root / k)
            continue
        t, _, name = k.partition("/")
        check(t in data.rows and name in data.trees[t], "path outside task " + k)
        result[k] = read(root / k)
    tasks = sorted({k.split("/")[0] for k in result if "/" in k})
    meta = {k for k in result if "/" not in k}
    check({p.name for p in root.iterdir()} == set(tasks) | meta, "unknown or empty task directory")
    if meta:
        check(tasks, "metadata without submitted files")
        expected = data.metadata(tasks)
        for k in meta:
            check(k in expected and result.pop(k) == expected[k], "metadata must be unchanged")
    return result


def resolve(data, t, proposed):
    row = data.rows[t]
    i = row["parent_id"]
    check(proposed and proposed.keys() <= data.trees[t].keys(), "not a visible file")
    for k, b in proposed.items():
        if sha(b) != data.trees[t][k]:
            check(k.endswith(".rs") and b"\0" not in b, "non-source edit")
            b.decode("utf-8", errors="strict")
    if data.ds == "realworld":
        from .real import restore

        return restore(data, t, proposed)
    entry = row["entry"]
    check(
        entry in proposed
        and all(k == entry or sha(b) == data.trees[t][k] for k, b in proposed.items()),
        "Miri requires only the editable entry",
    )
    code = proposed[entry]
    check(code.strip() and not re.search(rb"[\x00-\x08\x0b-\x1f\x7f]", code), "invalid Miri source")
    h = sha(code)
    state = (
        "unchanged"
        if data.trees[t][entry] == h
        else "reverted_to_parent"
        if data.trees[i][entry] == h
        else "delivered"
    )
    return state, h, {entry: code}


def select(data, method, nonce, payload, states):
    check(
        type(method) is str
        and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,72}", method)
        and digest(nonce),
        "expected a method ID and a fresh run nonce",
    )
    check(
        type(states) is dict
        and states.keys() <= data.rows.keys()
        and all(state in EXPLICIT for state in states.values()),
        "unknown task or state",
    )
    proposed = defaultdict(dict)
    for k, b in payload.items():
        t, _, p = k.partition("/")
        check(safe(k) and t in data.rows and p in data.trees[t], "unknown task file")
        proposed[t][p] = b
    check(
        (proposed or states) and not proposed.keys() & states.keys(),
        "provide source files or one explicit state per selected task",
    )
    selected, active, shared = {}, {}, {}
    for t in sorted(proposed.keys() | states.keys()):
        row = data.rows[t]
        if t in states:
            state, source, changes = states[t], None, {}
        else:
            state, source, changes = resolve(data, t, proposed[t])
        if data.ds == "miri":
            group = row["input_group"]
            check(
                set(data.groups[group]) <= (proposed.keys() | states.keys())
                and shared.setdefault(group, (state, source)) == (state, source),
                "shared Miri entries require identical selections for " + str(data.groups[group]),
            )
        if state == "delivered":
            active[t] = changes
        selected[t] = dict(
            parent_id=row["parent_id"],
            key=data.config[t]["key"],
            state=state,
            source=source,
            received={k: sha(b) for k, b in proposed.get(t, {}).items()},
            restored={k: sha(b) for k, b in changes.items()},
        )
    doc = dict(
        schema=VERSION + "/plan/1",
        dataset=data.ds,
        original_only=data.original_only,
        release=data.release,
        implementation=implementation(),
        taskset=data.taskset,
        method=method,
        nonce=nonce,
        states=states,
        selected=selected,
    )
    return doc, active


def waves(data, doc):
    """Never place two tasks using the same inherited contract in one runner call."""
    counts = Counter()
    groups = defaultdict(dict)
    for t, row in sorted(doc["selected"].items()):
        if row["state"] == "delivered":
            i = row["parent_id"]
            counts[i] += 1
            groups["wave-%03d" % counts[i]][i] = t
    selection = mark(doc)
    for name, group in sorted(groups.items()):
        if data.ds == "miri":
            for t in group.values():
                check(
                    all(q in group.values() for q in data.groups[data.rows[t]["input_group"]]),
                    "shared Miri pair split between waves",
                )
        yield name, dict(submitted=group, run=mark([selection, name, group]))


def trial(data, doc, wave, active):
    group = wave["submitted"]
    if data.ds == "miri":
        from .miri import history

        return history(data, doc, wave, group, active)
    from .real import Round

    choices = {
        i: (doc["selected"][t]["source"], mark([wave["run"], t, doc["selected"][t]]), active[t])
        for i, t in group.items()
    }
    return Round(wave["run"], choices)


def requests(data, doc, active):
    for name, wave in waves(data, doc):
        yield "waves/" + name + "/mapping.json", wave
        if data.ds == "realworld":
            yield "waves/" + name + "/request.json", trial(data, doc, wave, active).request


def prepare(data, method, submission, states_path, out):
    folder = directory(submission)
    payload = collect(data, folder)
    states = {} if states_path is None else load(states_path)
    doc, active = select(data, method, secrets.token_hex(32), payload, states)
    target = fresh(out, folder)
    for k, b in payload.items():
        save(target / "files" / k, b)
    for path, record in requests(data, doc, active):
        write(target / path, record)
    pin = write(target / "plan.json", doc)
    return dict(
        plan_pin=pin,
        dataset=data.ds,
        release=data.release,
        method=method,
        denominator=len(data.ids),
        selected=len(doc["selected"]),
        deliverable=len(active),
        states=dict(Counter(r["state"] for r in doc["selected"].values())),
        waves=sum(1 for _ in waves(data, doc)),
    )


def reopen(path, pin):
    plan = directory(path)
    check(digest(pin) and sha(read(plan / "plan.json")) == pin, "plan digest mismatch")
    stored = load(plan / "plan.json")
    check(type(stored["original_only"]) is bool, "taskset mode")
    data = Dataset(stored["dataset"], stored["original_only"])
    names = set(files(plan))
    payload = {k[6:]: read(plan / k) for k in names if k.startswith("files/")}
    doc, active = select(data, stored["method"], stored["nonce"], payload, stored["states"])
    check(doc == stored and sha(packed(doc)) == pin, "selection or evaluator changed")
    expected = {"plan.json", *("files/" + k for k in payload)}
    for k, record in requests(data, doc, active):
        check(read(plan / k) == packed(record), "changed wave " + k)
        expected.add(k)
    check(names == expected, "extra or missing plan file")
    return data, doc, active
