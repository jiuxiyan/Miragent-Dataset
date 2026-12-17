"""Read-only checks for the P5.118 tables: calibration of eight concurrency compile-differential candidates.

The stage changes nothing about a question: the formal, pending, candidate, link, control,
requirement, conflict and ledger tables must equal their P5.117 predecessors byte for byte. What it
adds is the calibration registry of A-073, A-074, A-076, A-079, A-080, A-081, A-083 and A-086 as
compile-differential candidates, following repair/COMPILE.md and the method of P5.117:

  targets.jsonl            per original target, the three arms in this environment: the original
                           release, the upstream reference release and the r0 maintainer tree, all
                           type-checked with cargo check and never run, with codes, primary
                           positions and an agreement verdict;
  original-ub.jsonl        the recorded Miri UB reports of the original release on that target;
  reference-history.jsonl  the recorded reference-arm results on that target;
  behaviour.jsonl          legal use and the registered holdout on the reference release and on r0;
  calibration.jsonl/.csv   the six registered items and the verdict per question;
  runtime-standard.zh.csv  why no repair that keeps the original test compiling was identified.

The receipt index is the P5.117 index plus this stage's build and holdout receipts and the
reference-arm ordinary receipts the registry relies on. The public part checks the tables against
each other and against the frozen inputs; --controlled reads the receipts, the historical logs and
the objects back; --self-test applies faults to an isolated copy and each must be rejected.
No test program is built or run here.

    python3 -I -B evaluation/execution/regression_review/P5.118/verify.py
    python3 -I -B evaluation/execution/regression_review/P5.118/verify.py --controlled ../Miragent-A120-private
    python3 -I -B evaluation/execution/regression_review/P5.118/verify.py --self-test
"""
import argparse
import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGE = HERE.name
DIGEST = re.compile(r"[a-f0-9]{64}")
STANDARD = "11df0b3cf59f49c7fca20ab136bbd760a4e5ce257a9ec3d823bd7ec0cfa5edda"
UB = b"error: Undefined Behavior"
PREV = "P5.117"
IDS = ("A-073", "A-074", "A-076", "A-079", "A-080", "A-081", "A-083", "A-086")
IDENTICAL = ("formal.jsonl", "pending.jsonl", "candidates.jsonl", "links.jsonl", "controls.jsonl", "requirements.csv", "conflicts.jsonl", "conflicts.zh.json", "ledger.zh.csv")
OWN = ("README.md", "behaviour.jsonl", "calibration.jsonl", "calibration.zh.csv", "candidates.jsonl", "changes.jsonl", "changes.zh.csv", "conflicts.jsonl", "conflicts.zh.json",
       "controls.jsonl", "formal.jsonl", "ledger.zh.csv", "links.jsonl", "original-ub.jsonl", "pending.jsonl", "receipts.jsonl", "reference-history.jsonl", "requirements.csv",
       "runtime-standard.zh.csv", "summary.json", "targets.jsonl", "verify.py")
# Earlier public tables the registry is tied to.
FROZEN = tuple("regression_review/%s/%s" % (PREV, n) for n in IDENTICAL + ("receipts.jsonl", "summary.json", "calibration.jsonl", "targets.jsonl", "behaviour.jsonl")) + (
    "regression_review/P5.116/supplementary.jsonl", "regression_review/P5.116/edit-scope.jsonl",
    "regression_review/P5.108/cases.jsonl", "regression_review/P5.108/requirements.csv", "reference_fixes/P5.101/checks.jsonl", "feasibility/P5.95/cases.jsonl",
    "regression_review/P5.105/configurations.csv", "regression_review/P5.107/revisions.jsonl", "regression_review/P5.110/candidates.jsonl") + tuple("regression_review/P5.108/maintainer/%s-r0.patch" % q for q in IDS)
# Historical records of the original controlled cases, named by the first digits of their object digests.  'ub' are the
# Miri UB reports of the original release, 'reference' the records of the reference release on the same target, 'residual'
# reference-arm UB reports on other harnesses of the same case, which show what a reference rejection left unfixed.
HISTORY = {
    "A-073": {"3748d53b": dict(ub=["4a06781a", "67eb545d"], reference=["45cdd08c", "ca5c8ad3"])},
    "A-074": {"ba0b0c5b": dict(ub=["07b49116", "1bbc7d03", "78c3c60b", "2a8ef841"], reference=["c78bd0cc", "2ab088fe", "65c6c642", "caf0e7e8"]),
              "cc2112ad": dict(ub=["a8862b47", "093dbf2a", "6c1c2ca4", "7bfdd342"], reference=["38458afa", "de35d596", "0f18e042", "33421425"]),
              "residual": ["cedf78bc", "d2cd70ea", "5c79aded", "87679b76"]},
    "A-076": {"030326e6": dict(ub=["9945d4f5", "e2967513", "7a384690"], reference=["206b406e"]),
              "055404c2": dict(ub=["ce129011", "9fab4899"], reference=["1f82b43c"]),
              "d0b1290f": dict(ub=["784d2380", "b55df207"], reference=["b92c8a30"])},
    "A-079": {"3143fd5e": dict(ub=["0366f606", "53c6982f"], reference=[]),
              "66ab4667": dict(ub=["5c2d1a93"], reference=[]),
              "upstream": ["db19c5f7"]},
    "A-080": {"53a987ac": dict(ub=["2e766dcb", "e68d4197", "dbd19d3e", "96cffad9"], reference=["1b5f609c", "2a313ef1", "2180e0c1", "e1b7105e"]),
              "62068b01": dict(ub=["e9ef1c80", "8fc7cbc0", "ff7bb3f5", "f22faefd"], reference=["95037fc2", "3d813f94", "1d673b86", "59d40962"]),
              "838bc8c0": dict(ub=["9ade0461", "4ae566e8", "21d9c770", "1c77bffb"], reference=["ca82dc0e", "816814b0", "7c26d8c8", "c8bd0d56"])},
    "A-081": {"1d2da821": dict(ub=["a1bcb8f1", "787fd765", "ddb3328b"], reference=["fe0c7907", "80da29d5"])},
    "A-083": {"687cbca2": dict(ub=["60d5f538", "8f698756", "7f863455", "831c57be"], reference=["f3fdc3d5", "39cf1e34", "70899d18", "93321708"]),
              "7537b24b": dict(ub=["ea025ba4", "b0015e56", "68334bd4", "5221e162"], reference=["46ee2649", "c5e5dd9f", "507aa620", "74609498"]),
              "9236edf3": dict(ub=["2d49bffd", "e415c7b0", "4be5074d", "babb65d1"], reference=["39ed9ab9", "5d1f11c9", "816396f1", "a90091ba"]),
              "residual": ["dbc95feb", "892e2a09", "24c857d1", "f20269c4"]},
    "A-086": {"1ab7ddeb": dict(ub=["9d374abc", "9d3ff207"], reference=["886d86e8", "506e1d7d"]),
              "c59a37c8": dict(ub=["52affc47", "a0f7272c"], reference=["df513ff8", "eed0379c"])},
}
# Reference records that were measured on a harness adapted to the reference release, not on the original target.
ADAPTED = {}
HOLDOUT = {"A-083": ("P5_118", "P5_118r")}  # the registered holdout rerun on r0 in this stage; the other seven reuse the P5.101 runs
EARLIER = {"A-063": ("P5_117", "P5_117r")}  # the P5.117 reruns stay in the receipt index with their own series
NEW_KINDS = ("build", "holdout", "positive", "registered")
RUN_KEYS = ("object", "member", "profile", "outcome", "kind", "frame", "codes", "positions", "toolchain")


def frozen_files(ex):
    return [ex / f for f in FROZEN]


def check(ok, what):
    if not ok:
        raise ValueError(what)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for piece in iter(lambda: f.read(1024 * 1024), b""):
            h.update(piece)
    return h.hexdigest()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read(p):
    p = Path(p)
    if p.suffix == ".jsonl":
        return [json.loads(v) for v in p.read_text(encoding="utf-8").splitlines() if v.strip()]
    if p.suffix == ".csv":
        with p.open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    return json.loads(p.read_text(encoding="utf-8"))


def keyed(items, key="a_id"):
    d = {x[key]: x for x in items}
    check(len(d) == len(items), "重复键 " + key)
    return d


def write_jsonl(p, items):
    p.write_text("".join(json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n" for x in items), encoding="utf-8")


def check_manifest(stage):
    entries = {}
    for line in (stage / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        h, relative = line.split("  ", 1)
        path = (stage / relative).resolve()
        check(relative not in entries and DIGEST.fullmatch(h) and path.is_file() and digest(path) == h, "文件摘要不符 " + relative)
        entries[relative] = path
    present = {p.resolve() for p in stage.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt"}
    check(present == {p for rel, p in entries.items() if not rel.startswith("..")}, "版本目录的文件与摘要清单不一致")
    check(all(stage / n in entries.values() for n in OWN), "缺少版本文件")
    check(all(f.resolve() in entries.values() for f in frozen_files(stage.parent.parent)), "摘要清单未覆盖全部冻结输入")


# ---------------------------------------------------------------- pure parsing helpers, shared with the generator


def span_name(file_name):
    """A diagnostic position without the temporary directory: client files stay relative, the library is 'subject/...'."""
    return "subject/" + file_name.split("/subject/", 1)[1] if "/subject/" in file_name else file_name


def compiler_errors(out, meta, selector):
    """Error-level compiler messages of a `cargo check --message-format=json` log, without their text."""
    root = json.loads(meta)["resolve"]["root"] if meta.strip() else None
    errors = []
    for line in out.splitlines():
        if not line.strip().startswith("{"):
            continue
        m = json.loads(line)
        if m.get("reason") != "compiler-message" or m["message"]["level"] != "error":
            continue
        d = m["message"]
        primary = [span_name(s["file_name"]) + ":%d:%d" % (s["line_start"], s["column_start"]) for s in d["spans"] if s["is_primary"]]
        unit = "client" if m["package_id"] == root and m["target"]["name"] == selector[1] else "harness" if m["package_id"] == root else "library"
        errors.append(dict(code=(d.get("code") or {}).get("code") or "rustc", positions=sorted(primary), message=sha(d["message"].encode("utf-8")), unit=unit))
    return errors


def arm_record(result, out, meta, selector):
    """The public view of one build receipt: status, codes and errors."""
    errors = compiler_errors(out, meta, selector)
    res = json.loads(result)
    status = res["status"]
    codes = sorted({e["code"] for e in errors})
    check(status in ("pass", "reject", "compiler") and codes == res["codes"] and (status == "pass") == (not errors), "构建回执的诊断不一致")
    if status == "reject":
        check(all(e["unit"] == "client" for e in errors), "被拒绝的错误应位于原目标")
    blocked = None
    if status == "compiler":
        blocked = "library" if any(e["unit"] == "library" for e in errors) else "harness"
    return dict(status=status, codes=codes, errors=errors, blocked=blocked)


def diagnostic(arm):
    """What the compile-track rule compares: the sorted codes and the sorted primary positions."""
    return tuple(arm["codes"]), tuple(sorted(p for e in arm["errors"] for p in e["positions"]))


def agreement(reference, maintenance):
    """Whether the reference release and the r0 tree reject the same target in the same way."""
    if reference["status"] == "compiler":
        return "reference_blocked" if reference["blocked"] == "harness" else "reference_unbuildable"
    if reference["status"] != "reject":
        return "reference_not_rejected"
    if maintenance["status"] != "reject":
        return "maintenance_not_rejected"
    if diagnostic(reference) == diagnostic(maintenance):
        return "exact"
    r, m = diagnostic(reference), diagnostic(maintenance)
    if r[0] == m[0] and set(r[1]) == set(m[1]) and len(maintenance["errors"]) > len(reference["errors"]):
        # The same codes at the same positions, and more of them: the maintainer's bound is stricter.
        return "superset"
    # The same error reported at a macro definition inside the library: the line depends on the release tree.
    inside = all(p.startswith("subject/") for e in reference["errors"] + maintenance["errors"] for p in e["positions"])
    if reference["codes"] == maintenance["codes"] and inside and sorted(e["message"] for e in reference["errors"]) == sorted(e["message"] for e in maintenance["errors"]):
        return "same_error_library_line"
    return "different"


def ub_kind(message):
    """A category for a Miri report; the report text itself is not published."""
    m = message.lower()
    for token, kind in (("uninitialized", "uninitialized_read"), ("free", "use_after_free"), ("dangling", "dangling"), ("null pointer", "null_pointer"),
                        ("retag", "stacked_borrows"), ("borrow stack", "stacked_borrows"), ("forbidden", "stacked_borrows")):
        if token in m:
            return kind
    for token, kind in (("data race", "data_race"), ("invalid value", "invalid_value"), ("no provenance", "no_provenance")):
        if token in m:
            return kind
    return "other"


def log_class(text):
    """Classify a historical run log: UB report, compile rejection or a run that reached the interpreter."""
    tool = re.search(r"toolchains/([-\w]+)/", text)
    toolchain = tool.group(1) if tool and tool.group(1) else None
    # A `cargo --message-format=json` log carries its diagnostics as JSON lines.
    try:
        rows = [json.loads(line) for line in text.splitlines() if line.startswith('{"reason":"compiler-message"')]
    except ValueError:
        rows = []
    if rows:
        errors = [m["message"] for m in rows if m["message"]["level"] == "error"]
        codes = sorted({(d.get("code") or {}).get("code") or "rustc" for d in errors})
        positions = sorted({"%s:%d:%d" % (s["file_name"], s["line_start"], s["column_start"]) for d in errors for s in d["spans"] if s["is_primary"] and not s["file_name"].startswith("/")})
        return dict(outcome="reject" if errors else "run", kind=None, frame=None, codes=codes, positions=positions, toolchain=toolchain)
    ub = re.search(r"(?m)^error: (Undefined Behavior|Unsupported operation): *([^\n]*)", text)
    if ub:
        frame = re.search(r"(?m)^\s+--> ((?!/)[^:\s]+):(\d+):(\d+)", text[ub.end():])
        return dict(outcome="ub" if ub.group(1) == "Undefined Behavior" else "unsupported", kind=ub_kind(ub.group(2)), frame="%s:%s:%s" % frame.group(1, 2, 3) if frame else None,
                    codes=[], positions=[], toolchain=toolchain)
    # A compile rejection: every error block, up to the next error or the closing line, with the positions it names in the client.
    blocks = re.split(r"(?m)^(?=error(?:\[E\d+\])?: )", text)[1:]
    errors = [b for b in blocks if re.match(r"error(?:\[E\d+\])?: (?!Undefined Behavior|Unsupported operation|could not compile|aborting due to|For more information)", b)]
    if errors and (re.search(r"(?m)^error: (?:could not compile|aborting due to)", text) or all(re.match(r"error\[E\d+\]: ", b) for b in errors)):
        codes = sorted({m.group(1) for b in errors for m in [re.match(r"error\[(E\d+)\]", b)] if m})
        # Every position in the client the error names, primary spans and notes alike.
        positions = sorted({"%s:%s:%s" % m.group(1, 2, 3) for b in errors for m in re.finditer(r"(?m)^\s+--> ((?!/)[^:\s]+):(\d+):(\d+)", b)})
        return dict(outcome="reject", kind=None, frame=None, codes=codes or ["rustc"], positions=positions, toolchain=toolchain)
    return dict(outcome="run", kind=None, frame=None, codes=[], positions=[], toolchain=toolchain)


def profile_of(member, text):
    m = re.search(r"__(debug|release)\b|-(debug|release)\.log", member)
    if m:
        return m.group(1) or m.group(2)
    m = re.search(r"Finished `(dev|release)` profile", text)
    return {"dev": "debug", "release": "release"}[m.group(1)] if m else None


def history(root, a_id, client):
    """The registered historical objects of one target, read back from the original controlled case.

    Returns the UB reports of the original release, the reference-arm records on the same target, run summaries that
    stand in for logs, and the case-wide records (reference-arm UB on other harnesses, upstream compile-fail tests)."""
    spec = HISTORY[a_id][client[:8]]
    index = json.loads((root / "cases" / a_id / "index.json").read_bytes())

    def member(prefix):
        hits = {}
        for m in index["members"]:
            if m["sha256"].startswith(prefix):
                hits[m["sha256"]] = min(hits.get(m["sha256"], m["member"]), m["member"])
        check(len(hits) == 1, "历史对象不唯一 %s %s" % (a_id, prefix))
        return hits.popitem()

    def text(h):
        p = root / "objects" / h[:2] / h
        check(p.is_file() and not p.is_symlink() and digest(p) == h, "历史对象缺失或摘要不符 " + h[:12])
        return p.read_bytes().decode("utf-8", "replace")

    def records(prefixes):
        rows = []
        for prefix in prefixes:
            h, name = member(prefix)
            t = text(h)
            rows.append(dict(object=h, member=name, profile=profile_of(name, t), **log_class(t)))
        return rows
    summaries = []
    for prefix in spec.get("summary", []):
        h, name = member(prefix)
        d = json.loads(text(h))
        summaries.append(dict(object=h, member=name, status=d["status"], fixed_compile_rejection_count=d.get("fixed_compile_rejection_count"), vuln_miri_rc1_count=d.get("vuln_miri_rc1_count")))
    # Residual reference-arm reports and upstream compile-fail tests belong to the case, not to one target.
    extra = {k: records(v) for k, v in ((k, HISTORY[a_id][k]) for k in ("residual", "upstream") if k in HISTORY[a_id])}
    return records(spec["ub"]), records(spec["reference"]), summaries, extra


def miri_status(record, expected, logs):
    """match, diagnostic (a Miri report) or nonzero, per profile, for a run of the registered holdout client."""
    out = {}
    for name in ("dev", "release"):
        if name not in logs:
            continue
        log = logs[name]
        if log["code"] == 0 and log["stdout"] == expected:
            out[name] = "match"
        else:
            err = record.with_name(name + ".stderr").read_bytes()
            out[name] = "diagnostic" if UB in err or b"Unsupported operation" in err else "nonzero"
    return out


def rejection(arms):
    """Codes and positions of a rejection that every arm gives, or None."""
    if not all(a["status"] == "reject" for a in arms):
        return None
    return dict(codes=sorted({c for a in arms for c in a["codes"]}), positions=sorted({p for a in arms for e in a["errors"] for p in e["positions"]}))


def verdict(rows, behaviour):
    """The calibration verdict of one question from its targets and its behaviour row."""
    diffs = {t["agreement"] for t in rows}
    if "different" in diffs:
        differential = "different"
    elif "reference_blocked" in diffs:
        differential = "reference_blocked"
    elif "reference_unbuildable" in diffs:
        differential = "reference_unbuildable"
    elif diffs <= {"exact", "same_error_library_line"}:
        differential = "same_error_library_line" if "same_error_library_line" in diffs else "exact"
    elif diffs <= {"exact", "same_error_library_line", "superset"}:
        differential = "superset"
    else:
        differential = "incomplete"
    old = "accepted" if all(t["arms"]["old"]["status"] == "pass" for t in rows) else "not_accepted"
    reference_miri = "match" if set(behaviour["reference"]["positive"]["status"].values()) == {"match"} else "diagnostic"
    hold = behaviour["maintenance"]["holdout"]
    if differential in ("exact", "same_error_library_line") and old == "accepted":
        # The differential holds: the holdout decides between calibrated and a diagnostic that neither arm removed.
        return ("calibrated" if reference_miri == hold["miri"] == "match" else "holdout_diagnostic"), differential, old
    if differential == "superset" and old == "accepted" and not (reference_miri == hold["miri"] == "match"):
        # The maintainer's bound is stricter than the reference release and the holdout still has a diagnostic.
        return "holdout_diagnostic", differential, old
    return {"different": "differential_mismatch", "superset": "maintenance_stricter", "reference_blocked": "reference_blocked", "reference_unbuildable": "reference_unbuildable"}.get(differential, "incomplete"), differential, old


# ---------------------------------------------------------------- table checks


def load(stage, ex):
    rr = ex / "regression_review"
    return dict(
        formal=keyed(read(stage / "formal.jsonl")), pending=keyed(read(stage / "pending.jsonl")), links=keyed(read(stage / "links.jsonl"), "binding"), receipts=keyed(read(stage / "receipts.jsonl"), "receipt"),
        changes=read(stage / "changes.jsonl"), targets=read(stage / "targets.jsonl"), ub=read(stage / "original-ub.jsonl"), history_rows=read(stage / "reference-history.jsonl"),
        behaviour=keyed(read(stage / "behaviour.jsonl")), calibration=keyed(read(stage / "calibration.jsonl")), calibration_csv=keyed(read(stage / "calibration.zh.csv"), "编号"), standard=keyed(read(stage / "runtime-standard.zh.csv"), "编号"),
        summary=json.loads((stage / "summary.json").read_text(encoding="utf-8")), changes_csv=read(stage / "changes.zh.csv"), conflicts=keyed(read(stage / "conflicts.jsonl")),
        p_receipts=keyed(read(rr / PREV / "receipts.jsonl"), "receipt"), p_summary=json.loads((rr / PREV / "summary.json").read_text(encoding="utf-8")),
        req=[r for r in read(rr / "P5.108/requirements.csv") if r["a_id"] in IDS], cases95={r["a_id"]: r for r in read(ex / "feasibility/P5.95/cases.jsonl") if r["a_id"] in IDS},
        checks=keyed(read(ex / "reference_fixes/P5.101/checks.jsonl")), configurations=keyed(read(rr / "P5.105/configurations.csv"), "binding"),
        # Earlier public tables that name the revision of every maintainer patch digest a receipt can carry.
        cases108=keyed(read(rr / "P5.108/cases.jsonl")), revmeta=keyed(read(rr / "P5.107/revisions.jsonl")), cand110=read(rr / "P5.110/candidates.jsonl"),
        prev_calibration=read(rr / "P5.117/calibration.jsonl"), prev_targets=read(rr / "P5.117/targets.jsonl"),
        prev_supp=keyed(read(rr / "P5.116/supplementary.jsonl"), "receipt"), prev_scope=read(rr / "P5.116/edit-scope.jsonl"),
    )


def by_target(rows):
    d = {(x["a_id"], x["client"]): x for x in rows}
    check(len(d) == len(rows), "目标重复")
    return d


def check_tables(T, stage):
    for name in IDENTICAL:
        check((stage / name).read_bytes() == (stage.parent / PREV / name).read_bytes(), name + " 必须与 " + PREV + " 逐字节相同")
    check(len(T["formal"]) == 90 and len(T["pending"]) == 20 and len(T["links"]) == 315 and T["summary"]["recommended_freeze"]["cases"] == 90, "范围或建议冻结数量")
    targets, ub, hist = by_target(T["targets"]), by_target(T["ub"]), by_target(T["history_rows"])
    check(set(targets) == set(ub) == set(hist) and all(i in IDS for i, _ in targets), "目标表、原版依据表与参考版记录表的题目或目标")
    # Every rejected binding of the nine questions belongs to exactly one target.
    bindings = {}
    for r in T["req"]:
        check(r["candidate_result"] == "build" and r["revision"] == "r0", "候选配置应为 r0 的构建拒绝 " + r["binding"][:10])
        t = targets.get((r["a_id"], r["client"]))
        check(t is not None and r["binding"] in t["bindings"] and r["profile"] in t["profiles"], "配置未归入目标 " + r["binding"][:10])
        bindings[r["binding"]] = t
    check(len(bindings) == 34 and len(targets) == 17 and all(b in bindings for t in targets.values() for b in t["bindings"]), "配置与目标的对应")
    for (i, c), t in targets.items():
        case = T["cases95"][i]
        check(t["entry"].endswith(".rs") and len(t["selector"]) == 2 and t["selector"][0] in ("--bin", "--test"), "目标入口 " + i)
        check(t["releases"]["original"] == dict(version=case["original_version"], archive=case["original_archive"], tree=case["original_tree"])
              and t["releases"]["reference"] == dict(version=case["reference_version"], archive=case["reference_archive"], tree=case["reference_tree"]), "目标的两个发行版 " + i)
        cand = T["conflicts"][i]["candidate"]
        check(t["maintenance"] == dict(revision="r0", patch=cand["patch"], tree=cand["result_tree"]), "目标的维护修订 " + i)
        arms = t["arms"]
        check(set(arms) == {"old", "reference", "maintenance"}, "目标的三端 " + i)
        for side, arm in arms.items():
            check(arm["status"] in ("pass", "reject", "compiler") and arm["codes"] == sorted({e["code"] for e in arm["errors"]}) and (arm["status"] == "pass") == (not arm["errors"])
                  and all(DIGEST.fullmatch(e["message"]) and e["positions"] and e["unit"] in ("client", "harness", "library") for e in arm["errors"]) and (arm["status"] == "compiler") == (arm["blocked"] is not None), "诊断记录 %s %s" % (i, side))
        m = arms["maintenance"]
        check(m["status"] == "reject" and all(e["unit"] == "client" for e in m["errors"]), "维护修订应拒绝原目标 " + i)
        for b in t["bindings"]:
            z = T["links"][b]
            check(z["build_codes"] == m["codes"] and z["build_receipt"] == m["receipt"] and T["configurations"][b]["compiler"] in m["codes"], "链接表的构建结论 " + b[:10])
        check(t["agreement"] == agreement(arms["reference"], m), "差分结论 " + i)
        check(len(arms["old"]["lock"]) == len(arms["reference"]["lock"]) == 2 and all(DIGEST.fullmatch(h) for a in (arms["old"], arms["reference"]) for h in a["lock"]), "锁摘要 " + i)
        # Historical records: the UB reports of the original release and the reference-arm results.
        u = ub[(i, c)]
        check(u["evidence"] == case["evidence"] and (u["logs"] or u["summaries"]) and all(x["outcome"] == "ub" and x["frame"] for x in u["logs"]), "原版依据 " + i)
        spec = HISTORY[i][c[:8]]
        check([x["object"][:8] for x in u["logs"]] == [q[:8] for q in spec["ub"]] and [x["object"][:8] for x in u["summaries"]] == [q[:8] for q in spec.get("summary", [])], "原版依据的历史对象与登记不符 " + i)
        check(all(DIGEST.fullmatch(x["object"]) for x in u["logs"] + u["summaries"]), "历史对象摘要 " + i)
        h = hist[(i, c)]
        check(all(x["outcome"] in ("reject", "ub", "run") for k in ("records", "residual", "upstream") for x in h.get(k, [])) and (h["records"] or h.get("note")), "参考版记录 " + i)
        check(all(x["outcome"] == "ub" for x in h.get("residual", [])) and all(x["outcome"] == "reject" for x in h.get("upstream", [])), "残留与上游记录 " + i)
        check([x["object"][:8] for x in h.get("residual", [])] == [q[:8] for q in HISTORY[i].get("residual", [])]
              and [x["object"][:8] for x in h.get("upstream", [])] == [q[:8] for q in HISTORY[i].get("upstream", [])], "残留与上游记录与登记不符 " + i)
        check([x["object"][:8] for x in h["records"]] == [q[:8] for q in spec["reference"]] and all(x["adapted"] == ADAPTED.get(x["object"][:8]) for x in h["records"]), "参考版的历史对象与登记不符 " + i)
    # Behaviour: legal use and the registered holdout on the reference release and on r0.
    check(set(T["behaviour"]) == set(IDS) == set(T["calibration"]), "行为表与校准表的题目")
    for i, b in T["behaviour"].items():
        c, case = T["checks"][i], T["cases95"][i]
        pos = b["reference"]["positive"]
        check(pos["status"] == ({"dev": "match", "release": "match"} if case["reference_ordinary"] == "matched" else {"dev": "diagnostic"}), "参考版留出的结论 " + i)
        check((pos["diagnostic"] is None) == (set(pos["status"].values()) == {"match"}), "参考版留出的诊断类别 " + i)
        reg = b["reference"]["registered"]
        check(reg["outcome"] == {"old": "match", "reference": "match"} and reg["round"] == pos["round"] == b["holdout_round"], "参考版的登记留出 " + i)
        m = b["maintenance"]
        check(m["patch"] == T["conflicts"][i]["candidate"]["patch"] and m["origin"] == c["origin"] and m["ordinary"] == c["ordinary"] and m["ordinary_client"] == c["client"]
              and m["receipts"] == {"dev": c["dev"], "release": c["release"]} and m["extra"] == c["extra"] and m["additional"] == c["additional"]
              and m["types"] == dict(allowed=c["types_allowed"], rejected=c["types_rejected"]), "维护修订的普通回归 " + i)
        hold = m["holdout"]
        check(hold["client"] == b["holdout_client"], "留出的输入 " + i)
        if i in HOLDOUT:
            # The registered holdout and the independent input P5.101 ran instead of it are two clients, recorded apart.
            check(m["ordinary"] == "independent" and m["ordinary_client"] != hold["client"] and hold["receipts"] == T["summary"]["holdout_rerun"][i] and hold["frozen"] is True
                  and hold["native"] == "match" and hold["miri"] == "diagnostic" and hold["diagnostic"], "维护修订的留出补跑 " + i)
        else:
            check(m["ordinary"] == "frozen" and hold["receipts"] == m["receipts"] and hold["frozen"] is True and hold["native"] == hold["miri"] == "match" and hold["diagnostic"] is None, "维护修订的留出 " + i)
        rows = [t for (q, _), t in targets.items() if q == i]
        v, differential, old = verdict(rows, b)
        z = T["calibration"][i]
        check(z["verdict"] == v and z["differential"] == differential and z["old_compile"] == old and z["targets"] == len(rows) and z["bindings"] == sum(len(t["bindings"]) for t in rows), "校准结论 " + i)
        check(z["expected_rejection"] == rejection([t["arms"]["reference"] for t in rows]) and z["maintenance_rejection"] == rejection([t["arms"]["maintenance"] for t in rows]), "校准表的预期拒绝 " + i)
        check(z["package"] == case["package"] and z["holdout"] == dict(reference=reg["outcome"]["reference"], reference_miri=sorted(pos["status"].values()), maintenance=hold["native"], maintenance_miri=hold["miri"]), "校准表的留出 " + i)
    csv = T["calibration_csv"]
    check(set(csv) == set(IDS) and all(csv[i]["校准结论"] == T["calibration"][i]["verdict"] and csv[i]["差分"] == T["calibration"][i]["differential"] for i in IDS), "校准中文表与记录不一致")
    std = T["standard"]
    check(set(std) == set(IDS) and all(std[i]["原测试用法"] == T["conflicts"][i]["test_usage"] and std[i]["无健全修复的原因"] == T["conflicts"][i]["why_no_sound_fix_passes"] and std[i]["仍可按原运行标准解决"] == "否" for i in IDS), "运行标准表与冲突表不一致")
    # Receipt index: the previous one plus exactly the receipts this stage registers.
    additions = set(T["receipts"]) - set(T["p_receipts"])
    check(set(T["p_receipts"]) <= set(T["receipts"]) and all(T["receipts"][h] == T["p_receipts"][h] for h in T["p_receipts"]), "回执索引相对 " + PREV + " 发生变化")
    named = set()
    for t in targets.values():
        named |= {t["arms"]["old"]["receipt"], t["arms"]["reference"]["receipt"]}
    for b in T["behaviour"].values():
        named |= {b["reference"]["positive"]["record"], b["reference"]["registered"]["old"], b["reference"]["registered"]["reference"]}
        named |= set(b["maintenance"]["holdout"]["receipts"].values()) - set(b["maintenance"]["receipts"].values())
    check(additions == named and all(T["receipts"][h]["kind"] in NEW_KINDS for h in additions), "回执索引新增应恰为本阶段登记的回执")
    for (i, c), t in targets.items():
        z = T["receipts"]
        check(z[t["arms"]["old"]["receipt"]]["kind"] == "build" and z[t["arms"]["old"]["receipt"]]["revision"] == "original" and z[t["arms"]["reference"]["receipt"]]["kind"] == "build"
              and z[t["arms"]["reference"]["receipt"]]["revision"] == "reference" and t["arms"]["maintenance"]["receipt"] in T["p_receipts"], "三端回执的类别 " + i)
    for i, b in T["behaviour"].items():
        z = T["receipts"]
        check(z[b["reference"]["positive"]["record"]]["kind"] == "positive" and z[b["reference"]["registered"]["old"]]["kind"] == "registered"
              and z[b["reference"]["registered"]["reference"]]["kind"] == "registered", "留出回执的类别 " + i)
        if i in HOLDOUT:
            check(all(z[h]["kind"] == "holdout" and z[h]["revision"] == "r0" for h in b["maintenance"]["holdout"]["receipts"].values()), "补跑回执的类别 " + i)
    check(all(x["kind"] == "index_addition" and x["now"] in additions for x in T["changes"]) and {x["now"] for x in T["changes"]} == additions, "变更清单与回执索引不一致")
    check(len(T["changes_csv"]) == len(T["changes"]) and all(r["现值"] == x["now"] and r["说明"] == x["reason"] for r, x in zip(T["changes_csv"], T["changes"])), "变更清单中文表不一致")
    # Statistics: nothing moved; the stage records its own calibration.
    S, P = T["summary"], T["p_summary"]
    moved = {"stage", "date", "previous", "receipt_index", "scope_check", "compile_calibration", "holdout_rerun"}
    check(set(S) == set(P) and all(S[k] == P[k] for k in S if k not in moved), "统计：相对 " + PREV + " 只有本阶段的校准应变化")
    check(S["previous"] == {"formal_cases": 90, "pending_cases": 20, "freeze": 90} and S["stage"] == STAGE and S["environment"] == STANDARD, "统计：前值或环境")
    check(S["receipt_index"] == dict(total=len(T["receipts"]), by_kind=dict(Counter(z["kind"] for z in T["receipts"].values())), added=len(additions)), "统计：回执索引")
    verdicts = dict(Counter(z["verdict"] for z in T["calibration"].values()))
    earlier = T["prev_calibration"]
    cumulative = dict(Counter(z["verdict"] for z in earlier) + Counter(z["verdict"] for z in T["calibration"].values()))
    check(S["compile_calibration"] == dict(questions=len(IDS), targets=len(targets), bindings=len(bindings), verdicts=verdicts, cumulative=cumulative,
                                        exact=sorted(i for i, z in T["calibration"].items() if z["differential"] == "exact"),
                                        library_line=sorted(i for i, z in T["calibration"].items() if z["differential"] == "same_error_library_line"),
                                        superset=sorted(i for i, z in T["calibration"].items() if z["differential"] == "superset"), runtime_standard_solved=[]), "统计：编译差分校准")
    return dict(receipts=len(T["receipts"]), added=len(additions), targets=len(targets), verdicts=verdicts, cumulative=cumulative)


def shape(r):
    """Kind and patch of an indexed receipt, from its own structure."""
    if "binding" in r and "result" in r:
        return "original" if r["source"].get("patch") is None else "run", r["source"].get("patch")
    if "side" in r and "codes" in r:
        return "build", None
    if "status" in r and "codes" in r:
        return "build", r["source"].get("patch")
    if "client" in r and "stage" in r:
        return "supplementary", r["source"].get("patch")
    if "client" in r and "ordinary" in r and r.get("series") in [s for v in list(HOLDOUT.values()) + list(EARLIER.values()) for s in v]:
        return "holdout", r["patch"]
    if "arm" in r and r.get("kind") == "independent_positive_only":
        return "positive", None
    if "data" in r and "side" in r.get("data", {}):
        return "registered", None
    if "patch" in r and "source_tree" in r:
        return "ordinary", r["patch"]
    raise ValueError("未知回执结构 " + r["a_id"])


def check_controlled(root, T, stage):
    """Read every indexed receipt back; recompute the three arms, the historical records and the behaviour rows."""
    folder = Path(root).expanduser().resolve()
    found = {}
    for sub in ("reference-verification", "reference-fixes/receipts", "reference-fixes/superseded", "a110-admission", "feasibility/positive", "repair-evaluation/semantic/runs"):
        base = folder / sub
        check(base.is_dir(), "受控材料不完整 " + sub)
        for name in ("result.json", "outcome.json", "record.json"):
            for p in base.rglob(name):
                if not p.is_symlink() and base in p.resolve().parents:
                    found[digest(p)] = p
    loaded, streams = {}, set()

    def load(h, a_id):
        check(h in found, "缺少受控回执 %s（%s）" % (h[:12], a_id))
        if h not in loaded:
            p = found[h]
            r = read(p)
            check(r.get("a_id", r.get("data", {}).get("a_id")) == a_id, "回执编号错误 " + h[:12])
            logs = r["logs"] if "logs" in r else {"meta": r["metadata"], "observed": r["result"]} if "metadata" in r else {"observed": r["result"]}
            for label, z in logs.items():
                check(re.fullmatch(r"[A-Za-z0-9_-]+", label), "不可信的输出文件名")
                for ext in ("stdout", "stderr"):
                    log = p.with_name(label + "." + ext)
                    check(not log.is_symlink() and log.is_file() and digest(log) == z[ext], a_id + " 输出摘要不符 " + h[:12])
                    streams.add(log)
            loaded[h] = (r, p)
        return loaded[h]

    # Revision of every maintainer patch digest that an indexed receipt can carry.
    rev = {(i, T["checks"][i]["patch"]): "r0" for i in T["checks"]}
    rev.update({(i, c["candidate"]["patch"]): c["candidate"]["revision"] for i, c in T["cases108"].items() if c["candidate"]})
    rev.update({(i, v["patch"]): v["revision"] for i, v in T["revmeta"].items()})
    rev.update({(v["a_id"], v["patch"]): v["revision"] for v in T["cand110"]})
    rev.update({(i, v["candidate"]["patch"]): v["candidate"]["revision"] for i, v in T["formal"].items() if v["stage"] != "P5.95"})
    rev.update({(x["a_id"], x["maintenance"]["patch"]): "r0" for x in T["targets"]})
    rev.update({(x["a_id"], x["maintenance"]["patch"]): "r0" for x in T["prev_targets"]})
    rev.update({(x["a_id"], x["patch"]): x["revision"] for x in T["prev_supp"].values() if x["patch"]})
    rev.update({(x["a_id"], x["patch"]): x["revision"] for x in T["prev_scope"]})
    for h, z in T["receipts"].items():
        r, p = load(h, z["a_id"])
        kind, patch = shape(r)
        if kind == "build" and patch is None:
            revision = "original" if r["side"] == "old" else "reference"
        elif kind == "build":
            revision = rev[(z["a_id"], patch)]
        elif kind == "holdout":
            revision = "r0"
        elif kind == "positive":
            revision = "reference"
        elif kind == "registered":
            revision = "reference" if r["data"]["side"] == "reference" else "original"
        else:
            revision = "original" if patch is None else rev[(z["a_id"], patch)]
        check(z["kind"] == kind and z["revision"] == revision, "回执索引的类别或修订与受控回执不一致 " + h[:12])
    targets, ub_rows, hist_rows = by_target(T["targets"]), by_target(T["ub"]), by_target(T["history_rows"])
    for (i, c), t in targets.items():
        m = t["arms"]["maintenance"]
        r, p = load(m["receipt"], i)
        out, meta = p.with_name("build.stdout").read_bytes().decode("utf-8", "replace"), p.with_name("meta.stdout").read_bytes().decode("utf-8", "replace")
        check(r["source"]["patch"] == t["maintenance"]["patch"] and r["source"]["compiled"] == t["maintenance"]["tree"] and r["source"]["client"] == c
              and arm_record(p.with_name("result.json").read_bytes(), out, meta, t["selector"]) == {k: m[k] for k in ("status", "codes", "errors", "blocked")}, i + " 维护修订的构建诊断")
        harness = r["source"]["adjustments"]  # the adjustments every arm of the same harness shares
        for side, arm in (("old", t["arms"]["old"]), ("reference", t["arms"]["reference"])):
            r, p = load(arm["receipt"], i)
            out, meta = p.with_name("build.stdout").read_bytes().decode("utf-8", "replace"), p.with_name("meta.stdout").read_bytes().decode("utf-8", "replace")
            rel = t["releases"]["original" if side == "old" else "reference"]
            check(p.parent.parent.parent == folder / "a110-admission" / STAGE / "build" / i and r["side"] == side and r["environment"] == STANDARD and r["selector"] == t["selector"]
                  and r["source"]["client"] == c and r["source"]["entry"] == t["entry"] and r["source"]["patch"] is None, i + " 构建回执身份 " + side)
            check(r["source"]["archive"] == rel["archive"] and r["source"]["tree"] == r["source"]["compiled"] == rel["tree"], i + " 构建所用的发行版 " + side)
            check(arm_record(p.with_name("result.json").read_bytes(), out, meta, t["selector"]) == {k: arm[k] for k in ("status", "codes", "errors", "blocked")}, i + " 构建诊断 " + side)
            pin = ["reference_version_requirement"] if "reference_version_requirement" in r["source"]["adjustments"] else []
            check(r["source"]["adjustments"] == harness + pin, i + " 工程调整 " + side)
            if side == "reference":
                # The lock starts from the selection registered for the reference arm or, when that selection lacks a
                # dependency of the harness, from the harness's own lock; a pinned exact version may be rewritten.
                base = r["source"]["pinned_lock"] if r["source"]["lock_base"] == "pinned" else r["source"]["harness_lock"]
                check(r["logs"]["relock"]["code"] == 0 and arm["lock"] == [base, r["source"]["lock"]], i + " 参考版的依赖锁")
            else:
                check(arm["lock"] == [r["source"]["lock"]] * 2 and r["source"]["lock_base"] == "harness" and r["source"]["lock"] == r["source"]["harness_lock"], i + " 原版的依赖锁")
        # Historical objects of the original controlled case.
        logs, records, summaries, extra = history(folder, i, c)
        h = hist_rows[(i, c)]
        check([{k: x[k] for k in RUN_KEYS} for x in logs] == ub_rows[(i, c)]["logs"] and summaries == ub_rows[(i, c)]["summaries"], i + " 原版依据的历史对象")
        check([{**{k: x[k] for k in RUN_KEYS}, "adapted": ADAPTED.get(x["object"][:8])} for x in records] == h["records"], i + " 参考版的历史记录")
        check(all([{k: x[k] for k in RUN_KEYS} for x in rows] == h.get(key, []) for key, rows in extra.items()) and set(extra) <= {"residual", "upstream"}, i + " 残留与上游的历史记录")
    for i, b in T["behaviour"].items():
        case, m = T["cases95"][i], b["maintenance"]
        r, p = load(b["reference"]["positive"]["record"], i)
        status = miri_status(p, r["expected"], r["logs"])
        # The category of a Miri report on the reference release, read from the output of the first profile that has one.
        diagnostic = None
        if set(status.values()) != {"match"}:
            name = sorted(n for n, s in status.items() if s != "match")[0]
            diagnostic = log_class(p.with_name(name + ".stderr").read_bytes().decode("utf-8", "replace"))["kind"]
        check(r["arm"] == "reference" and r["archive"] == case["reference_archive"] and r["source_tree"] == case["reference_tree"] and r["environment"] == STANDARD and r["client"] == b["holdout_client"]
              and status == b["reference"]["positive"]["status"] and diagnostic == b["reference"]["positive"]["diagnostic"], i + " 参考版的留出记录")
        for side in ("old", "reference"):
            r, p = load(b["reference"]["registered"][side], i)
            d = r["data"]
            check(d["side"] == side and d["outcome"] == "match" and d["client"] == b["holdout_client"] and d["round"] == b["holdout_round"] and d["environment"] == STANDARD
                  and d["archive"] == case["original_archive" if side == "old" else "reference_archive"] and d["source_tree"] == case["original_tree" if side == "old" else "reference_tree"], i + " 登记留出 " + side)
        for name, h in m["receipts"].items():
            r, p = load(h, i)
            check(r["ordinary"] == m["ordinary"] and r["client"] == m["ordinary_client"] and r["patch"] == m["patch"] and r["native"] == r["miri"] == "match" and (name != "release" or r.get("profile") == "release"), i + " 普通回归回执")
        if i in HOLDOUT:
            for s, h in m["holdout"]["receipts"].items():
                r, p = load(h, i)
                report = (p.parent / "miri.stderr").read_bytes()
                check(r["series"] == s and r["ordinary"] == "frozen" and r["client"] == b["holdout_client"] and r["patch"] == m["patch"] and r["source_tree"] == T["conflicts"][i]["candidate"]["result_tree"]
                      and r["environment"] == STANDARD and r["native"] == "match" and r["miri"] == "review" and UB in report and log_class(report.decode("utf-8", "replace"))["kind"] == m["holdout"]["diagnostic"]
                      and all(x["ok"] for x in r["types"]) and (s != HOLDOUT[i][1] or r.get("profile") == "release"), i + " 留出补跑回执")
    return dict(receipts=len(loaded), streams=len(streams))


def verify(stage, repo, controlled=None):
    stage, repo = Path(stage).resolve(), Path(repo).resolve()
    check_manifest(stage)
    T = load(stage, stage.parent.parent)
    report = check_tables(T, stage)
    if controlled:
        report["controlled"] = check_controlled(controlled, T, stage)
    return report


def edit_jsonl(p, fn, key="a_id"):
    rows = keyed(read(p), key)
    fn(rows)
    write_jsonl(p, rows.values())


def edit_rows(p, fn):
    rows = read(p)
    fn(rows)
    write_jsonl(p, rows)


def edit_json(p, fn):
    d = json.loads(p.read_text(encoding="utf-8"))
    fn(d)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def reseal(stage):
    lines = []
    for line in (stage / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        h, relative = line.split("  ", 1)
        lines.append("%s  %s" % (h if relative.startswith("..") else digest(stage / relative), relative))
    (stage / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def run(stage, repo):
    out = subprocess.run([sys.executable, "-I", "-B", str(stage / "verify.py"), "--dir", str(stage), "--repo", str(repo)], capture_output=True, text=True)
    return out.stdout + out.stderr, out.returncode


def self_test():
    repo, ex = HERE.parents[3], HERE.parent.parent
    tmp = Path(tempfile.mkdtemp(prefix="miragent-" + STAGE.lower() + "-"))

    def flip(rows):
        next(x for x in rows if x["agreement"] == "exact")["agreement"] = "different"

    def wrongcode(rows):
        row = next(x for x in rows if x["arms"]["reference"]["codes"])
        row["arms"]["maintenance"]["codes"] = sorted(set(row["arms"]["maintenance"]["codes"]) ^ {"E0000"})

    def badobject(rows):
        next(x for x in rows if x["logs"])["logs"][0]["object"] = "0" * 64

    def yes(d):
        p = d / "runtime-standard.zh.csv"
        p.write_text(p.read_text(encoding="utf-8").replace(",否,", ",是,", 1), encoding="utf-8")

    cases = [
        ("正式记录改动", lambda d: edit_jsonl(d / "formal.jsonl", lambda rows: rows["A-001"].__setitem__("review_note", rows["A-001"]["review_note"] + "（改写）")), "逐字节相同"),
        ("差分结论翻转", lambda d: edit_rows(d / "targets.jsonl", flip), "差分结论"),
        ("维护修订代码改写", lambda d: edit_rows(d / "targets.jsonl", wrongcode), "诊断记录"),
        ("原版依据摘要不符", lambda d: edit_rows(d / "original-ub.jsonl", badobject), "历史对象与登记不符"),
        ("参考版留出改写", lambda d: edit_jsonl(d / "behaviour.jsonl", lambda rows: rows["A-083"]["reference"]["positive"]["status"].__setitem__("dev", "match")), "参考版留出的结论"),
        ("校准结论改写", lambda d: edit_jsonl(d / "calibration.jsonl", lambda rows: rows["A-086"].__setitem__("verdict", "calibrated")), "校准结论"),
        ("运行标准表改写", yes, "运行标准表"),
        ("回执索引漏录", lambda d: write_jsonl(d / "receipts.jsonl", [x for x in read(d / "receipts.jsonl") if not (x["kind"] == "holdout" and x["a_id"] == "A-083")]), "回执索引新增"),
        ("上游记录改写", lambda d: edit_rows(d / "reference-history.jsonl", lambda rows: next(x for x in rows if x.get("upstream"))["upstream"][0].__setitem__("object", "0" * 64)), "残留与上游记录与登记不符"),
        ("统计改写", lambda d: edit_json(d / "summary.json", lambda s: s["compile_calibration"].__setitem__("cumulative", {"calibrated": 17})), "统计：编译差分校准"),
        ("冻结数量错误", lambda d: edit_json(d / "summary.json", lambda s: s["recommended_freeze"].__setitem__("cases", 89)), "范围或建议冻结数量"),
        ("文件改动未重新封存", lambda d: (d / "README.md").open("ab").write(b" "), "文件摘要"),
    ]
    results, clean = [], None
    for n, case in enumerate([None] + cases):
        work = tmp / ("copy-%d" % n) / "regression_review" / STAGE
        work.parent.mkdir(parents=True)
        shutil.copytree(HERE, work, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
        for f in FROZEN:
            target = work.parent.parent / f
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ex / f, target)
        if case:
            name, fault, expect = case
            fault(work)
            if name != "文件改动未重新封存":
                reseal(work)
        out, code = run(work, repo)
        if case is None:
            clean = code == 0
            print("隔离副本原样核对：" + (out.strip().splitlines()[-1][:70] if out.strip() else "(无输出)"))
            continue
        ok = code != 0 and expect in out
        results.append(ok)
        print("%s　%s：%s" % ("已拒绝" if ok else "未拒绝", name, out.strip().splitlines()[-1][:100] if out.strip() else "(无输出)"))
    print("自检：%d/%d 项错误被拒绝，原样副本%s。" % (sum(results), len(results), "通过" if clean else "未通过"))
    shutil.rmtree(tmp, ignore_errors=True)
    return clean and all(results)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--controlled", type=Path, help="可选，只读核对受控端的回执、历史对象与输出文件")
    p.add_argument("--self-test", action="store_true", help="在隔离副本上模拟十二类错误并要求全部被拒绝")
    p.add_argument("--dir", type=Path, default=HERE, help=argparse.SUPPRESS)
    p.add_argument("--repo", type=Path, help=argparse.SUPPRESS)
    a = p.parse_args()
    if a.self_test:
        return 0 if self_test() else 1
    try:
        r = verify(a.dir, a.repo or HERE.parents[3], a.controlled)
    except (ValueError, KeyError, TypeError, OSError, StopIteration, csv.Error) as exc:
        print("核对未通过", exc, file=sys.stderr)
        return 1
    s = "正式 90 题、待办 20 题、建议冻结 90 题，全部表格与 %s 逐字节相同；回执索引 %d 份（新增 %d 份）；8 道并发候选 %d 个目标，校准入轨 %d 题；17 道候选累计校准入轨 %d 题。" % (
        PREV, r["receipts"], r["added"], r["targets"], r["verdicts"].get("calibrated", 0), r["cumulative"].get("calibrated", 0))
    if "controlled" in r:
        s += "已读取 %d 份受控回执并核对 %d 份输出文件。未重新运行原题，未运行模型。" % (r["controlled"]["receipts"], r["controlled"]["streams"])
    else:
        s += "仅公开索引比对，未读取受控回执。"
    print("核对通过。" + s)
    return 0


if __name__ == "__main__":
    sys.exit(main())
