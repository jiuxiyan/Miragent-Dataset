"""Resolve ambiguous historical records without executing any client or exposing test contents."""

from baseline import *
from pair_support import archive, original, blob, sha, read, binding_checks, log_class, TASKS, endpoint
from checkpoints import records, by_hash, Delivery, leak_check
from individual import near
from embedded_cases import entry_roots
from input_views import PARSER
from source_records import STORE
from collections import Counter, defaultdict
from pathlib import PurePosixPath
from difflib import SequenceMatcher

PROJS = {"A-001": 184, "A-022": 182, "A-061": 171, "A-063": 176, "A-070": 181, "A-072": 177}
ABORTS = {"A-025": 81, "A-033": 83, "A-052": 83, "A-093": 83, "A-094": 81}
BUILD = {"A-061": 6, "A-070": 3, "A-072": 3}


def token_tree(b):
    root = PARSER.parse(b).root_node
    check(not root.has_error, "unparseable archived client")

    def walk(t):
        if t.type in ("line_comment", "block_comment"):
            return
        if not t.children:
            yield (t.type, t.text)
        else:
            for c in t.children:
                yield from walk(c)

    return tuple(walk(root))


def body(z, loc, h):
    b = read(z, loc[h])
    check(sha(b) == h, "content changed")
    return b


def result_primary(z, loc, i):
    out = []
    for root in entry_roots(i, z):
        s, code, _, pin, m = binding_checks().project(z, root, TASKS[i])
        if s != "reference":
            continue
        labels = {PurePosixPath(k).stem: v for k, v in code.items()}
        check(
            pin and len(code) == len(labels) and not binding_checks().toml(m).get("bin"), "primary identity"
        )
        for r in records(z, {"log_sha256", "bin", "repetition", "exit_matches"}):
            if endpoint(i, r) != "reference":
                continue
            raw = body(z, loc, r["log_sha256"])
            c = log_class(raw)
            check(
                c["miri"]
                and not c["ub"]
                and not c["error"]
                and r["exit_matches"]
                and not r["miriflags"]
                and r["exit_status"] == 0
                and r["bin"] in labels
                and not r["has_undefined_behavior"],
                "different primary result",
            )
            out.append((labels[r["bin"]], "clean", mark([r, sha(pin), sha(m)])))
    check(sorted(Counter(h for h, _, _ in out).values()) == [3, 3], "primary counts")
    return out


def result_split(z, loc, i):
    out = []
    for r in records(z, {"stderr_sha256", "returncode"}):
        h = r["stderr_sha256"]
        p = r.get("project") or r.get("cwd") or r.get("project_path")
        if not p or h not in loc or len(near(z, p)) != 1:
            continue
        (root,) = near(z, p)
        arm, files, _, pin, m = binding_checks().project(z, root, TASKS[i])
        if arm != "reference":
            continue
        b = body(z, loc, h)
        c = log_class(b)
        if not c["miri"] and not r["returncode"]:
            continue
        check(
            pin
            and len(files) == 1
            and not r.get("native_candidate_execution")
            and not r.get("weakening_flags_used")
            and not r.get("timed_out"),
            "unbound stream",
        )
        (client,) = files.values()
        if c["miri"] and r["returncode"] == 0 and not c["error"] and not c["ub"]:
            kind = "clean"
        elif not c["miri"] and r["returncode"] == 101 and re.search(rb"error\[E|could not compile", b):
            kind = "build"
        elif c["ub"] and r["returncode"] != 0:
            kind = "diagnostic"
        else:
            raise ValueError("unreconciled stream " + i)
        out.append((client, kind, mark([r, sha(pin), sha(m), files])))
    return out


def project(i, n, goals):
    with archive(n) as z:
        loc = by_hash(z)
        out = result_primary(z, loc, i) if i == "A-001" else result_split(z, loc, i)
        original = {h: token_tree(body(z, loc, h)) for h in goals}
        reference = {h: token_tree(body(z, loc, h)) for h, _, _ in out}
        matches = [k for h, k, _ in out if h in goals]
        other = Counter(k for h, k, _ in out if h not in goals)
        check(
            not any(k == "clean" and reference[h] in original.values() for h, k, _ in out),
            "review an additional matching result",
        )
        forms = []
        if i == "A-022":
            # Compare syntax only. Never rewrite the old client or infer equal runtime behavior.
            for tokens in original.values():
                _, k = max((SequenceMatcher(None, tokens, v).ratio(), k) for k, v in reference.items())
                v = reference[k]
                diff = [
                    (op, [x[0] for x in tokens[l:r]], [x[0] for x in v[a:b]])
                    for op, l, r, a, b in SequenceMatcher(None, tokens, v).get_opcodes()
                    if op != "equal"
                ]
                check(
                    diff
                    == [
                        ("replace", ["("], ["{", "identifier", ":"]),
                        ("insert", [], ["identifier", ":"]),
                        ("replace", [")"], ["}"]),
                    ],
                    "unexpected migration",
                )
                forms.append(k)
            check(
                len(set(forms)) == 2
                and Counter(h for h, k, _ in out if k == "clean") == {h: 3 for h in forms},
                "paired migration result",
            )
        check(matches == ["build"] * BUILD.get(i, 0), "review matched target observation " + i)
        return dict(
            a_id=i,
            goals=len(goals),
            same_input_build_rejections=len(matches),
            same_input_passing=0,
            other_input_clean_rows=other["clean"],
            other_input_build_rows=other["build"],
            other_input_diagnostic_rows=other["diagnostic"],
            syntax_changes_compared=len(forms),
            finding="same_input_compile_rejection" if matches else "different_input",
            evidence=mark(sorted(out)),
        )


def audit():
    path = STORE / "repair-evaluation" / "checks" / "batch-84.json"
    obj = path.read_bytes()
    check(sha(obj) == data(84, "summary.json")["goal_map"], "input registry drift")
    goals = defaultdict(set)
    for r in json.loads(obj):
        goals[r["a_id"]].add(r["client"])
    evidence = [project(i, n, goals[i]) for i, n in PROJS.items()]
    details = {r["a_id"]: r["finding"] for r in evidence}
    proofs = {r["a_id"]: r["evidence"] for r in evidence}
    for i, n in ABORTS.items():
        s = data(n, "sources.json")[i]
        check(s["state"] == "defined_abort", "different termination")
        details[i] = "reference_abort"
        proofs[i] = mark(s)
    with archive(37) as z:
        a = leak_check(Delivery(z))
        check(a == data(82, "sources.json")["A-102"], "changed leak evidence")
        details["A-102"] = "unchanged_checks_fail"
        proofs["A-102"] = mark(a)
    with archive(369) as z:
        (summary,) = [
            r
            for r in records(z, {"compile_gate_cells", "interpreter_ub_cells", "rerun_logs_directory"})
            if r.get("defect_count") == 3
        ]
        check(
            summary["compile_gate_cells"] == summary["interpreter_ub_cells"] == 6
            and not summary["checks_failed"]
            and not summary["weakening_flags_used"],
            "wrong official matrix",
        )
        details["A-083"] = "reference_build_and_diagnostics"
        proofs["A-083"] = mark([summary, data(81, "sources.json")["A-083"]])
    prev = indexed(read_csv(HERE / "P5.92/rejections.csv"))
    pending = indexed(data(84, "controls.csv"))
    check(not set(prev) & set(details) and set(prev) | set(details) == set(pending), "coverage differs")
    report = [
        dict(
            a_id=i,
            conclusion=details[i],
            old_observations=int(pending[i]["old_observations"]),
            prior_contract=pending[i]["contract"],
            support=proofs[i],
        )
        for i in sorted(details)
    ]
    return evidence, report


if __name__ == "__main__":
    a = settings()
    evidence, report = audit()
    publish({"P5.93/input-comparison.csv": evidence, "P5.93/findings.csv": report}, a.create)
    print(Counter(r["conclusion"] for r in report))
