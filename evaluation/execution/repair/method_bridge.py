"""Consume real FixHistory objects or their JSON form without executing candidate code."""

from population import *
from source_records import PINS
from catalog import archives
from dataclasses import asdict
from edit_core import InvalidEdit, overlay, resolve, restore_edit, select
import fr_core as fr
import tarfile, importlib.util
from functools import lru_cache
from pathlib import PurePosixPath

INPUT = SEALED / "inputs"
COMPILE_INPUT = SEALED / "compile-inputs"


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


def resolve_submission(t, run, histories):
    return resolve(t, run, histories, boundary(t), bind_file, package)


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
