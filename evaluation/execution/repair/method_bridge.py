"""Consume real FixHistory objects or their JSON form without executing candidate code."""

from population import *
from source_records import PINS
from catalog import archives
from difflib import SequenceMatcher
from dataclasses import asdict, is_dataclass
import fr_core as fr
import tarfile, importlib.util
from functools import lru_cache
from pathlib import PurePosixPath

INPUT = SEALED / "inputs"
COMPILE_INPUT = SEALED / "compile-inputs"


def select(history):
    record = asdict(history) if is_dataclass(history) else history
    require(
        type(record) is dict
        and type(record.get("attempts")) is list
        and type(record.get("original_code")) is str
        and type(record.get("source_file")) is str
        and type(record.get("original_report")) is dict
        and type(record["original_report"].get("passed")) is bool,
        "incomplete method history",
    )
    require(not record["original_report"]["passed"], "original evaluation did not fail")
    choices = []
    for n, x in enumerate(record["attempts"], 1):
        require(
            type(x) is dict
            and type(x.get("fixed_code")) is str
            and isinstance(x.get("status"), str)
            and x["status"],
            "incomplete attempt",
        )
        if x["status"] == "miri_passed":
            choices.append((n, x))
    final = None
    position = None
    if choices:
        position, x = choices[-1]
        require(
            type(x.get("miri_report")) is dict and x["miri_report"].get("passed") is True,
            "inconsistent candidate selection",
        )
        final = x["fixed_code"]
    if is_dataclass(history):
        require(final == history.final_code, "method drift")
    return record, position, final


def package(i, names):
    side, p, h = archives(TASKS[i])[0]
    require(
        side == "old" and h == PINS[i, side]["archive_sha256"] == sha(original_bytes(p)),
        "source release changed",
    )
    content = {}
    tree = {}
    with tarfile.open(p, mode="r:gz") as z:
        for item in z:
            if item.isdir():
                continue
            prefix, sep, name = item.name.partition("/")
            require(
                item.isfile()
                and prefix == p.stem
                and sep
                and name not in tree
                and not set(name.split("/")) & {"", ".", ".."}
                and "\\" not in name,
                "noncanonical package",
            )
            b = z.extractfile(item).read()
            tree[name] = sha(b)
            if name in names:
                content[name] = b
    require(
        fingerprint(tree) == PINS[i, "old"]["source_tree"] and set(content) == set(names),
        "base tree mismatch",
    )
    return tree, content


def boundary(t):
    fr.validate(t)
    i = t["a_id"]
    d = json.loads(controlled(INPUT / i / "boundary.json"))
    require(
        d["a_id"] == i
        and d["scope"] == SCOPE
        and d["source"] == TASKS[i]["source_sha256"]
        and fingerprint(d) == t["input"]
        and d["source_tree"] == t["old"],
        "mixed edit boundary",
    )
    return d["files"]


def bind_file(i, files, record):
    h = sha(record["original_code"].encode())
    label = record["source_file"]
    matches = [n for n, v in files.items() if v["visible"] == h and v["editable"]]
    if label not in ("<inline>", ""):
        matches = [
            n for n in matches if n == label or label.endswith("/" + n) or PurePosixPath(n).name == label
        ]
    require(len(matches) == 1, "unknown or ambiguous source")
    n = matches[0]
    require(
        controlled((COMPILE_INPUT if i in SCORES else INPUT) / i / n) == record["original_code"].encode(),
        "altered base",
    )
    return n


class InvalidEdit(ValueError):
    pass


def restore_edit(record, base, projected, b):
    """Restore protected bytes for a validated file in evaluator memory. Never execute it."""
    require(sha(base) == record["original"] and sha(projected) == record["visible"], "mismatched source")
    if not b.strip() or b"\0" in b or len(b) > max(len(base) * 3, 262144):
        raise InvalidEdit("invalid source")
    before = projected.split(b"\n")
    original = base.split(b"\n")
    after = b.split(b"\n")
    require(len(before) == len(original) == record["lines"], "inconsistent line count")
    writable = {j - 1 for x, y in record["editable"] for j in range(x, y + 1)}
    # Trim identical boundaries so common single-line edits do not require a whole-file diff.
    start = 0
    limit = min(len(before), len(after))
    while start < limit and before[start] == after[start]:
        start += 1
    if start == len(after) == len(before):
        return base
    end = 0
    while end < limit - start and before[-1 - end] == after[-1 - end]:
        end += 1
    left = before[start : len(before) - end]
    right = after[start : len(after) - end]
    result = original[:start]
    diff = SequenceMatcher(None, left, right, autojunk=len(left) * len(right) > 10_000_000)
    for op, a, z, x, y in diff.get_opcodes():
        a += start
        z += start
        if op == "equal":
            result.extend(original[a:z])
            continue
        if op == "insert":
            if a - 1 not in writable and a not in writable:
                raise InvalidEdit("locked insertion")
        elif any(
            j not in writable and not (before[j] == original[j] and not before[j].strip())
            for j in range(a, z)
        ):
            raise InvalidEdit("locked replacement")
        result.extend(right[x:y])
    result.extend(original[len(original) - end :])
    return b"\n".join(result)


def overlay(record, base, projected, b):
    return sha(restore_edit(record, base, projected, b))


def resolve_submission(t, run, histories):
    i = t["a_id"]
    require(fr.valid(run) and type(histories) is list and histories, "incomplete method result")
    files = boundary(t)
    docs = {}
    for history in histories:
        record, attempt, final = select(history)
        n = bind_file(i, files, record)
        require(n not in docs, "multiple results for one source file")
        docs[n] = (record, attempt, final)
    tree, src = package(i, docs)
    selection = fr.mark(
        [
            dict(
                unit=sha(n.encode()),
                base=files[n]["visible"],
                attempt=j,
                chosen=sha(b.encode()) if b is not None else None,
                history=fr.mark(r),
            )
            for n, (r, j, b) in sorted(docs.items())
        ]
    )
    updated = {}
    delivered = False
    try:
        for n, (record, attempt, b) in docs.items():
            if b is None:
                continue
            delivered = True
            data = restore_edit(files[n], src[n], record["original_code"].encode(), b.encode())
            if data != src[n]:
                updated[n] = data
                tree[n] = sha(data)
        state = (
            "no_patch" if not delivered else "unchanged" if fingerprint(tree) == t["old"] else "delivered"
        )
    except InvalidEdit:
        state = "invalid_edit"
    result = fr.trial(
        t, "method", run, fingerprint(tree) if state == "delivered" else None, selection, state
    )
    return result, updated if state == "delivered" else {}


def consume(t, run, histories):
    return resolve_submission(t, run, histories)[0]


def load_model(p, label, proof):
    require(sha(original_bytes(p)) == proof, "model digest mismatch")
    name = "_fr_method_check_" + label
    spec = importlib.util.spec_from_file_location(name, p)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(name, None)
    return module


def interface_test(root):
    cfg = methods(root)
    require(cfg == get(73, "method.json"), "different methods")
    paths = [
        root / "halurust/models.py",
        root / "Miragent-main/artifact/miragent/models.py",
        root / "Miragent-artifact-anonymous/miragent/models.py",
    ]
    t = get(76, "task.json")
    files = boundary(t)
    n = next(n for n, r in sorted(files.items()) if r["editable"] and r["visible"] != r["original"])
    b = controlled(INPUT / t["a_id"] / n).decode()
    row = files[n]["editable"][0][0] - 1
    code = b.split("\n")
    code[row] = code[row] + " "
    harmless = "\n".join(code)
    _, original = package(t["a_id"], [n])
    expect = original[n].split(b"\n")
    expect[row] = expect[row] + b" "
    require(
        overlay(files[n], original[n], b.encode(), harmless.encode()) == sha(b"\n".join(expect)),
        "projection cannot be restored",
    )
    locked = next(
        j for j, (x, y) in enumerate(zip(original[n].split(b"\n"), b.encode().split(b"\n"))) if x != y
    )
    code = b.split("\n")
    code[locked] = "// masked"
    invalid = "\n".join(code)
    out = []
    for path, m in zip(paths, cfg["methods"]):
        k = m["interface"]
        lib = load_model(path, k, m["model_digest"])
        h = lib.FixHistory(n, "", b, lib.MiriReport(passed=False))

        def add(value, ok):
            attempt = lib.FixAttempt(
                len(h.attempts) + 1,
                lib.FixPlan(),
                b,
                value,
                lib.MiriReport(passed=ok),
                lib.FixStatus.MIRI_PASSED if ok else lib.FixStatus.COMPILE_ERROR,
            )
            h.attempts.append(attempt)

        def test(state):
            run = fr.mark(["interface_test", k, state])
            x = consume(t, run, [h])
            require(
                x["state"] == state and x == consume(t, run, [json.loads(json.dumps(asdict(h)))]),
                "typed history and data record disagree",
            )
            require(
                fr.decide(t, x, [])["credit"] is (None if state == "delivered" else False),
                "selection treated as success",
            )
            return x

        test("no_patch")
        add(b, True)
        test("unchanged")
        add(harmless, True)
        add("", False)
        x = test("delivered")
        require(select(h)[1] == 2 and h.final_code == harmless, "last successful candidate")
        add(invalid, True)
        test("invalid_edit")
        out.append(
            dict(
                interface=k,
                model_digest=m["model_digest"],
                serialization_agrees=True,
                cases=4,
                last_success=2,
                preserves_masked_bytes=True,
                no_trials_counted=True,
            )
        )
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--methods", type=Path, required=True)
    p.add_argument("--create", action="store_true")
    a = p.parse_args()
    records = interface_test(a.methods.resolve())
    publish(76, {"interfaces.json": encoded(records)}, a.create)
    print(len(records), "interfaces passed")
