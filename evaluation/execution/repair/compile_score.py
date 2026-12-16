"""Independent offline scoring of compile-only repairs. No contribution to runtime Fix Rate."""

from population import *
import fr_core as fr
import score as io_score
import method_bridge as mb
from static_contracts import STATIC, ROLES, REGISTRY, diagnostics, verdict
from functools import lru_cache

SUITE = "a16137e1ce9ff0f2c5ea19cfeed0ff824d950ccafa6446e9e9084a5a269c144e"
INDEX = "3a68c2391c30817ec24146f0b5d3dc8b26e58742de0a9a32fbe72ec35e9f339a"


def suite():
    data = get(87, "compile.json")
    tasks = keyed(data["tasks"], ids=SCORES)
    require(
        data["schema"] == STATIC
        and data["suite"] == SUITE == fr.mark(sorted(t["id"] for t in tasks.values())),
        "different static suite",
    )
    for t in tasks.values():
        fr.sealed(t)
        require(
            t["schema"] == STATIC and {q["role"] for q in t["requirements"]} == ROLES, "incorrect roles"
        )
    return data


@lru_cache(maxsize=1)
def registry():
    data = controlled(REGISTRY)
    require(sha(data) == INDEX, "static check registry changed")
    rules = keyed(io_score.read_json(data), "binding")
    for binding, rule in rules.items():
        require(binding == fr.mark({k: v for k, v in rule.items() if k != "binding"}), "bad rule")
    return rules


def submit(t, row):
    i = t["a_id"]
    require(row["a_id"] == i and fr.valid(row["method_receipt"]), "unscoped submission")
    if "state" in row:
        fr.fields(row, "a_id state method_receipt")
        require(row["state"] in ("no_patch", "method_timeout"), "incorrect failure type")
        return row["state"], None, {}
    fr.fields(row, "a_id edits method_receipt")
    require(type(row["edits"]) is list and row["edits"], "missing returned edits")
    obj = io_score.read_json(controlled(mb.COMPILE_INPUT / i / "boundary.json"))
    require(
        fingerprint(obj) == t["input"] and obj["a_id"] == i and obj["source_tree"] == t["old"],
        "unverified input",
    )
    files = obj["files"]
    edits = {}
    for change in row["edits"]:
        fr.fields(change, "source_file original_code fixed_code")
        require(all(type(v) is str for v in change.values()), "invalid edit")
        name = mb.bind_file(i, files, change)
        require(name not in edits, "duplicate edit")
        edits[name] = change
    tree, raw = mb.package(i, edits)
    updated = {}
    for name, change in edits.items():
        try:
            digest = mb.overlay(
                files[name], raw[name], change["original_code"].encode(), change["fixed_code"].encode()
            )
        except mb.InvalidEdit:
            return "invalid_edit", None, {}
        if digest != tree[name]:
            tree[name] = digest
            updated[name] = digest
    if not updated:
        return "unchanged", None, {}
    return "delivered", tree, updated


def prepare(envelope):
    fr.fields(envelope, "schema suite run submissions")
    require(
        envelope["schema"] == STATIC
        and envelope["suite"] == SUITE
        and fr.valid(envelope["run"])
        and type(envelope["submissions"]) is list,
        "invalid method run",
    )
    tasks = keyed(suite()["tasks"])
    rows = keyed(envelope["submissions"])
    require(rows.keys() <= tasks.keys(), "outside compile track")
    states = {}
    requests = []
    for i, row in sorted(rows.items()):
        t = tasks[i]
        status, tree, changed = submit(t, row)
        trial = fr.mark([STATIC, SUITE, t["id"], envelope["run"], status, fr.mark(row)])
        states[i] = (status, tree, changed, trial)
        if status == "delivered":
            requests.append(
                dict(
                    a_id=i,
                    task=t["id"],
                    source=fr.mark(tree),
                    trial=trial,
                    requirements=t["requirements"],
                )
            )
    return (
        dict(
            schema=STATIC,
            suite=SUITE,
            run=envelope["run"],
            requests=requests,
            method_failures=sorted(i for i, s in states.items() if s[0] != "delivered"),
            pending=sorted(tasks.keys() - states.keys()),
        ),
        states,
    )


def measure(spec, m, tree, edits, base):
    def raw(h):
        return io_score.raw_stream(base, h)

    if m.get("state") in fr.UNRESOLVED:
        fr.fields(m, "state report")
        require(fr.valid(m["report"]) and raw(m["report"]), "missing unresolved report")
        return "inconclusive"
    fr.fields(
        m,
        "state client environment configuration lock after_tree checks_intact readset graph "
        "compiler_out compiler_err code normal_exit stdout stderr",
    )
    require(
        m["state"] == "observed"
        and m["checks_intact"] is True
        and all(m[k] == spec[k] for k in ("environment", "configuration", "lock", "client"))
        and m["after_tree"] == fr.mark(tree),
        "wrong environment, client or source",
    )
    output = raw(m["compiler_out"])
    err = raw(m["compiler_err"])
    if re.search(
        rb"(?i)internal compiler error|timed out|could not execute process|no space left on device|"
        rb"failed to download|failed to get .+ as a dependency|could not find .+ in registry",
        err,
    ):
        return "inconclusive"
    reads = io_score.read_json(raw(m["readset"]))
    require(
        type(reads) is dict
        and reads
        and all(tree.get(n) == h for n, h in reads.items())
        and all(reads.get(n) == h for n, h in edits.items()),
        "unverified compiler read set",
    )
    diag = diagnostics(output, io_score.read_json(raw(m["graph"])))
    out, log = [None if m[q] is None else raw(m[q]) for q in ("stdout", "stderr")]
    return verdict(spec, m["code"], diag, m["normal_exit"], out, log)


def observations(req, states, base, pin):
    require(base.resolve() == base and base.is_dir() and fr.valid(pin), "invalid result directory")
    buf = io_score.input_bytes(base / "manifest.json")
    require(sha(buf) == pin, "wrong static evaluator pin")
    obj = io_score.read_json(buf)
    fr.fields(obj, "schema suite run request observations")
    require(
        (obj["schema"], obj["suite"], obj["run"], obj["request"])
        == (STATIC, SUITE, req["run"], fr.mark(req))
        and type(obj["observations"]) is list,
        "different run",
    )
    index = keyed(req["requests"])
    found = {}
    for row in obj["observations"]:
        fr.fields(row, "a_id task trial source slot binding measurement")
        i, slot = row["a_id"], row["slot"]
        require(i in index and (i, slot) not in found, "unexpected static observation")
        t = index[i]
        r = keyed(t["requirements"], "slot").get(slot)
        require(
            r
            and r["binding"] == row["binding"]
            and all(row[k] == t[k] for k in ("task", "trial", "source")),
            "different trial or check",
        )
        spec = registry()[r["binding"]]
        require(
            (spec["a_id"], spec["scenario"], spec["role"]) == (i, slot, r["role"]), "incorrect client"
        )
        _, tree, changed, _ = states[i]
        found[i, slot] = measure(spec, row["measurement"], tree, changed, base)
    return found


def score(envelope, base=None, pin=None):
    req, states = prepare(envelope)
    require((base is None) == (pin is None), "must pin static evaluator output")
    obs = observations(req, states, base, pin) if base is not None else {}
    results = []
    for t in suite()["tasks"]:
        i = t["a_id"]
        state, _, _, trial = states.get(i, ("missing", None, {}, None))
        tests = {}
        if state == "delivered":
            tests = {r["slot"]: obs.get((i, r["slot"]), "missing") for r in t["requirements"]}
            undecided = any(v in ("inconclusive", "missing") for v in tests.values())
            credit = None if undecided else all(v == "pass" for v in tests.values())
        else:
            credit = None if state == "missing" else False
        results.append(dict(a_id=i, state=state, credit=credit, trial=trial, checks=tests))
    pending = [r["a_id"] for r in results if r["credit"] is None]
    fixed = sum(r["credit"] is True for r in results)
    return dict(
        schema=STATIC,
        suite=SUITE,
        run=req["run"],
        denominator=len(results),
        fixed=fixed,
        failed=sum(r["credit"] is False for r in results),
        unresolved=pending,
        compile_rate=None if pending else fixed / len(results),
        runtime_FR_credit=0,
        results=results,
    )


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["suite", "prepare", "score"])
    p.add_argument("--submissions", type=Path)
    p.add_argument("--evaluator", type=Path)
    p.add_argument("--pin")
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    require(a.command == "score" or (not a.evaluator and not a.pin), "unexpected evaluator")
    if a.command == "suite":
        require(not a.submissions, "unexpected submission")
        return io_score.save(suite(), a.out)
    require(a.submissions, "missing method submissions")
    doc = io_score.read_json(io_score.input_bytes(a.submissions))
    io_score.save(prepare(doc)[0] if a.command == "prepare" else score(doc, a.evaluator, a.pin), a.out)


if __name__ == "__main__":
    main()
