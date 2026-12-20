"""Read-only checks for the P5.119 tables: the three special questions A-022, A-046 and A-093.

The stage changes nothing about a question: the formal, pending, candidate, link, control,
requirement, conflict and ledger tables must equal their P5.118 predecessors byte for byte.  What it
records, per question, is the evidence the P5.111 plan asks for:

  runs.jsonl            every receipt the stage relies on, one row each: what was built (release,
                        maintainer patch, dependency overlay or adapter) and what Miri reported;
  special.jsonl         the conclusion of each question under its original criterion, with the
                        independent maintenance version of A-022, the per-target report of A-046
                        and the frozen adapter and in-boundary assessment of A-093;
  variants.jsonl/.csv   the two variants that change a criterion or an interface, kept apart from
                        the original numbers;
  a046-targets.zh.csv   the two targets and all four configurations of A-046, arm by arm;
  scope.zh.csv          the explicit edit scope of the A-022 independent maintenance version;
  special.zh.csv        the reading table of the three questions.

The public part checks the tables against each other and against the frozen inputs; --controlled
reads every receipt back, recomputes the Miri status, the report category, the position and the
output parity from the stored output files, and reads the artifacts of the stage; --self-test applies
faults to an isolated copy and each must be rejected.  No test program is built or run here.

    python3 -I -B evaluation/execution/regression_review/P5.119/verify.py
    python3 -I -B evaluation/execution/regression_review/P5.119/verify.py --controlled ../Miragent-A120-private
    python3 -I -B evaluation/execution/regression_review/P5.119/verify.py --self-test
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
PREV = "P5.118"
IDS = ("A-022", "A-046", "A-093")
IDENTICAL = ("formal.jsonl", "pending.jsonl", "candidates.jsonl", "links.jsonl", "controls.jsonl", "requirements.csv", "conflicts.jsonl", "conflicts.zh.json", "ledger.zh.csv")
OWN = ("README.md", "a046-targets.zh.csv", "changes.jsonl", "changes.zh.csv", "candidates.jsonl", "conflicts.jsonl", "conflicts.zh.json", "controls.jsonl", "formal.jsonl",
       "ledger.zh.csv", "links.jsonl", "pending.jsonl", "receipts.jsonl", "requirements.csv", "runs.jsonl", "scope.zh.csv", "special.jsonl", "special.zh.csv", "summary.json",
       "variants.jsonl", "variants.zh.csv", "verify.py")
FROZEN = tuple("regression_review/%s/%s" % (PREV, n) for n in IDENTICAL + ("receipts.jsonl", "summary.json", "calibration.jsonl")) + (
    "regression_review/P5.108/cases.jsonl", "regression_review/P5.108/requirements.csv", "reference_fixes/P5.101/checks.jsonl", "feasibility/P5.95/cases.jsonl",
    "regression_review/P5.107/revisions.jsonl") + tuple("regression_review/P5.108/maintainer/%s-r0.patch" % q for q in IDS)
# The r1 revision of A-093 (P5.107), the dependency edit of the A-022 independent maintenance version,
# and the archived adapter layer of A-093 with its Clone-bound variant, named by their digests.
R1 = ("bcc19bb9804538a89553f0e579be7e9053ddcd514a694bb9c0e1c2619267e362", "913354cad39e81e196566fd8d48be1bab2deb25ab8300d19fa26b15a9c5ad53a")
DEPENDENCY = dict(package="simd-json-derive-int", version="0.11.0", file="src/deserialize.rs",
                  before="7895bf1322c493c2e2efd44edf7186a4407b6dbe8a198801b3ab1bfd7123fc0a", after="6006d839d05c549738047a4b2c74b997210ad8df42ef9f767d592daaeb806f8d",
                  patch="db82f5656765293806728df1b87defe9fa16a4744545458a62d683797c1fb5ad")
ADAPTER = dict(frozen="1d19f2b28ebe7d21cfe1eb67dc49decf14f8127c6702cbc4b613e47cf1aae5f7", library="db486c3b93ed2af27b9d6bfc7ac4770ecaff0687087460a13f52ab27b7144feb",
               variant="2e5a04d9c137f49eed4936ae3071a53c96a9c8b04ef3b372d1cc5523fefb42fc")
BEHAVIOUR = "4c45c43a317e1a12b7c57b29aabefb157439b0f1cdafe33c44dafb6c0d182fef"
ORDINARY = "d2f27e577aee99c082b28f1abe9878b4b40a147819421812784882d53de9e4bd"
# The runs each question must have: (arm, role, origin of the receipt).
ARMS = {
    "A-022": (("r0", "original_target", "P5.105"), ("dep-only", "original_target", "P5.119"), ("d1", "original_target", "P5.119"),
              ("original", "ordinary", "P5.119"), ("dep-only", "ordinary", "P5.119"), ("d1", "ordinary", "P5.119"),
              ("original", "behaviour", "P5.119"), ("dep-only", "behaviour", "P5.119"), ("d1", "behaviour", "P5.119")),
    "A-046": (("original", "original_target", "P5.106"), ("reference", "original_target", "P5.119"), ("r0", "original_target", "P5.105")),
    "A-093": (("r0", "original_target", "P5.105"), ("r1", "original_target", "P5.107"), ("reference-frozen", "original_target", "P5.119"),
              ("variant-original", "original_target", "P5.119"), ("variant-reference", "original_target", "P5.119"), ("variant-r1", "original_target", "P5.119")),
}
REFERENCE_ARMS = ("reference", "reference-frozen", "variant-reference")
TARGETS = {"A-046-H88-01": "oob_index", "A-046-H88-02": "remove_offbyone"}
STATUS = {"pass": "通过", "diagnostic": "未定义行为", "panic": "中止", "abort": "中止", "compile_blocked": "编译受阻", "build": "编译失败", "review": "待复核", "leak": "泄漏"}
CONCLUSION = {"unsolved_dependency_boundary": "原题未解决；独立维护版本下原目标通过，编辑范围超出被评测库，单独记录",
              "unsolved_fabrication_required": "原题未解决；参考版在 oob_index 上同样中止，保护性中止另立变体",
              "unsolved_abort_only": "原题未解决；原边界内只有中止是健全的，Clone 约束另立变体"}
REPORTS = {"bounds_arithmetic": "越界指针运算", "out_of_bounds_access": "越界读取", "bounds_check": "越界检查 panic", "abnormal_termination": "中止",
           "use_after_free": "释放后使用", "uninitialized_read": "读未初始化内存", "invalid_value": "无效值", "panic": "panic"}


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


def place(path):
    """A position without its temporary directory: the library is 'subject/...', the standard library 'std/...'."""
    if "/subject/" in path:
        return "subject/" + path.split("/subject/", 1)[1]
    if "/library/" in path:
        return "std/" + path.split("/library/", 1)[1]
    return path


def ub_kind(message):
    m = message.lower()
    for token, kind in (("uninitialized", "uninitialized_read"), ("offset pointer", "bounds_arithmetic"), ("beyond the end", "out_of_bounds_access"),
                        ("has been freed", "use_after_free"), ("dangling", "dangling"), ("null pointer", "null_pointer"),
                        ("retag", "stacked_borrows"), ("borrow stack", "stacked_borrows"), ("forbidden", "stacked_borrows")):
        if token in m:
            return kind
    for token, kind in (("data race", "data_race"), ("invalid value", "invalid_value"), ("no provenance", "no_provenance")):
        if token in m:
            return kind
    return "other"


def first_position(text):
    m = re.search(r"(?m)^\s+--> (\S+):(\d+):(\d+)", text)
    return place(m.group(1)) + ":%s:%s" % m.group(2, 3) if m else None


def classify(text, code):
    """Status, report category and position of a Miri log, with its exit code: the classification of the
    P5.105 pinned runs, with an abort told apart from a panic and the report located."""
    ub = re.search(r"(?m)^error: Undefined Behavior: *([^\n]*)", text)
    if ub:
        return "diagnostic", ub_kind(ub.group(1)), first_position(text[ub.end():])
    ab = re.search(r"(?m)^error: abnormal termination", text)
    if ab:
        return "abort", "abnormal_termination", first_position(text[ab.end():])
    if "unsupported operation" in text or "Please run on a simd compatible" in text:
        return "environment", None, None
    if re.search(r"(?m)^error: could not compile", text) or re.search(r"(?m)^error\[E\d+\]", text) or re.search(r"(?m)^error: aborting due to \d+ previous errors?$", text):
        return "build", None, None
    panic = re.search(r"(?m)^thread '[^']*'(?: \(\d+\))? panicked at ([^\n]*):\n([^\n]*)", text)
    if code == 0 and not re.search(r"(?m)^error[:\[]", text):
        return "pass", None, None  # exit 0: a panic that the program caught and reported is not a failure
    if re.search(r"(?m)memory leak", text):
        return "leak", None, None
    if panic:
        message = panic.group(2).lower()
        return "panic", "bounds_check" if "index out of bounds" in message else "panic", place(panic.group(1))
    return "review", None, None


def maintainer_tree(T, i, arm):
    """The tree the maintainer patch of an arm produces, before any adapter layer is laid over it."""
    cand, case = T["conflicts"][i]["candidate"], T["cases95"][i]
    if arm in ("r0", "d1"):
        return cand["result_tree"]
    if i == "A-093" and arm in ("r1", "variant-r1"):
        return R1[1]
    return case["reference_tree" if arm in REFERENCE_ARMS or arm == "reference" else "original_tree"]


def run_row(record, observed, native_out, origin, tree):
    """The public view of a run receipt: what was built and what Miri reported.  'tree' is the maintainer
    tree of the arm; the receipt itself names the release it extracted ('base') and the tree it compiled."""
    x = record["source"]
    if "miri" in record:  # a receipt of this stage
        status, report, position = classify(observed.decode("utf-8", "replace"), record["miri"]["code"])
        return dict(a_id=record["a_id"], arm=record["arm"], role="original_target" if record["role"] == "targets" else record["role"], origin=origin,
                    slot=record["slot"], binding=record.get("binding"), profile=record["slot"].split("/")[-1], client=x["client"], archive=x["archive"],
                    patch=x.get("patch"), tree=tree, base=x.get("tree"), compiled=x["compiled"], lock_base=x["lock_base"], adapter=x["adapter"]["mode"] if "adapter" in x else None,
                    overlay=x["dependency_overlay"]["replaced"]["after"] if "dependency_overlay" in x else None, status=status, code=record["miri"]["code"],
                    report=report, position=position, native=record["native"]["code"], parity="same" if record["miri"]["canonical"] == record["native"]["canonical"] else "differs",
                    recorded=record["miri"]["status"])
    result = record["result"]
    status, report, position = classify(observed.decode("utf-8", "replace"), result["code"])
    return dict(a_id=record["a_id"], arm=None, role="original_target", origin=origin, slot=record["slot"], binding=record["binding"], profile=record["profile"],
                client=x["client"], archive=x["archive"], patch=x["patch"], tree=tree, base=x.get("tree"), compiled=x["compiled"], lock_base="harness",
                adapter="frozen" if "original_harness_module" in x.get("adjustments", []) else None, overlay=None, status=status, code=result["code"],
                report=report, position=position, native=None, parity=None, recorded=result["status"])


def blocked_row(record, out, slot, binding, tree):
    """The build check of a revision the compiler rejects: codes and position of the error."""
    errors = []
    for line in out.decode("utf-8", "replace").splitlines():
        if line.startswith("{"):
            m = json.loads(line)
            if m.get("reason") == "compiler-message" and m["message"]["level"] == "error":
                errors.append(m["message"])
    x = record["source"]
    return dict(a_id=record["a_id"], arm=None, role="original_target", origin="P5.107", slot=slot, binding=binding, profile=slot.split("/")[-1], client=x["client"],
                archive=x["archive"], patch=x["patch"], tree=tree, base=x.get("tree"), compiled=x["compiled"], lock_base="harness", adapter="frozen", overlay=None, status="compile_blocked",
                code=record["logs"]["build"]["code"], codes=sorted({(m.get("code") or {}).get("code") for m in errors}), position=first_position("\n".join(
                    "  --> %s:%d:%d" % (s["file_name"], s["line_start"], s["column_start"]) for m in errors for s in m["spans"] if s["is_primary"])),
                report=None, native=None, parity=None, recorded=record["status"])


def release_of(T, a_id, archive):
    case = T["cases95"][a_id]
    check(archive in (case["original_archive"], case["reference_archive"]), "构建所用的发行版 " + a_id)
    return case["original_version"] if archive == case["original_archive"] else case["reference_version"]


def arm_status(rows):
    """'pass', or the status every run of the arm shares, with its report."""
    statuses, reports = {r["status"] for r in rows}, {r["report"] for r in rows}
    if statuses == {"pass"}:
        return "pass"
    return "+".join(sorted(statuses)) + (":" + "+".join(sorted(x for x in reports if x)) if len(reports) == 1 else "")


def zh(status):
    """A status with its report, in Chinese: pass, panic:bounds_check, ..."""
    head, _, report = status.partition(":")
    return STATUS.get(head, head) + ("：" + "+".join(REPORTS.get(x, x) for x in report.split("+")) if report else "")


# ---------------------------------------------------------------- table checks


def load(stage, ex):
    rr = ex / "regression_review"
    return dict(
        formal=keyed(read(stage / "formal.jsonl")), pending=keyed(read(stage / "pending.jsonl")), links=keyed(read(stage / "links.jsonl"), "binding"),
        receipts=keyed(read(stage / "receipts.jsonl"), "receipt"), changes=read(stage / "changes.jsonl"), runs=read(stage / "runs.jsonl"),
        special=keyed(read(stage / "special.jsonl")), special_csv=keyed(read(stage / "special.zh.csv"), "编号"), variants=keyed(read(stage / "variants.jsonl"), "variant"),
        variants_csv=keyed(read(stage / "variants.zh.csv"), "变体"), targets=keyed(read(stage / "a046-targets.zh.csv"), "目标"), scope=keyed(read(stage / "scope.zh.csv"), "文件"),
        summary=json.loads((stage / "summary.json").read_text(encoding="utf-8")), changes_csv=read(stage / "changes.zh.csv"), conflicts=keyed(read(stage / "conflicts.jsonl")),
        p_receipts=keyed(read(rr / PREV / "receipts.jsonl"), "receipt"), p_summary=json.loads((rr / PREV / "summary.json").read_text(encoding="utf-8")),
        req=[r for r in read(rr / "P5.108/requirements.csv") if r["a_id"] in IDS], cases95={r["a_id"]: r for r in read(ex / "feasibility/P5.95/cases.jsonl") if r["a_id"] in IDS},
        revmeta=keyed(read(rr / "P5.107/revisions.jsonl")),
    )


def check_tables(T, stage):
    for name in IDENTICAL:
        check((stage / name).read_bytes() == (stage.parent / PREV / name).read_bytes(), name + " 必须与 " + PREV + " 逐字节相同")
    check(len(T["formal"]) == 90 and len(T["pending"]) == 20 and len(T["links"]) == 315 and T["summary"]["recommended_freeze"]["cases"] == 90, "范围或建议冻结数量")
    rows = T["runs"]
    keyed(rows, "receipt")
    by = {}
    for r in rows:
        by.setdefault((r["a_id"], r["arm"], r["role"]), []).append(r)
    check(set(by) == {(i, a[0], a[1]) for i, arms in ARMS.items() for a in arms}, "运行记录的题目、端与用途")
    # Every original target is covered by every arm of its question; the other roles have their own slots.
    for i, arms in ARMS.items():
        bindings = [r["binding"] for r in T["req"] if r["a_id"] == i]
        slots = sorted(T["links"][b]["slot"] for b in bindings)
        case, cand = T["cases95"][i], T["conflicts"][i]["candidate"]
        for arm, role, origin in arms:
            group = by[(i, arm, role)]
            check(all(r["origin"] == origin and r["release"] == (case["reference_version"] if arm in REFERENCE_ARMS else case["original_version"]) for r in group), "运行记录的来源或发行版 " + i + " " + arm)
            if role == "original_target" and arm != "r1":
                check(sorted(r["slot"] for r in group) == slots, "原目标的覆盖 " + i + " " + arm)
                for r in group:
                    z = T["links"][r["binding"]]
                    check(r["profile"] == z["profile"] and r["client"] == z["client"] and r["slot"] == z["slot"], "配置与回执 " + i + " " + arm)
            elif role == "original_target":
                check(len(group) == 1 and group[0]["slot"] == slots[0] and group[0]["binding"] == bindings[0], "r1 构建检查的覆盖 " + i)
            elif role == "ordinary":
                check(sorted(r["profile"] for r in group) == ["dev", "release"] and all(r["client"] == ORDINARY and r["binding"] is None and r["slot"] == "ordinary/" + r["profile"] for r in group), "独立普通回归的覆盖 " + i + " " + arm)
            else:
                check(len(group) == 1 and group[0]["profile"] == "dev" and group[0]["client"] == BEHAVIOUR and group[0]["binding"] is None, "行为程序的覆盖 " + i + " " + arm)
            # What each arm builds, fixed by the question.
            for r in group:
                if i == "A-022":
                    built = dict(overlay=None if arm in ("r0", "original") else DEPENDENCY["after"], patch=cand["patch"] if arm in ("r0", "d1") else None, lock_base="harness", adapter=None)
                elif i == "A-046":
                    built = dict(overlay=None, patch=cand["patch"] if arm == "r0" else None, lock_base="pinned" if arm == "reference" else "harness", adapter=None)
                else:
                    built = dict(overlay=None, patch=R1[0] if arm in ("r1", "variant-r1") else cand["patch"] if arm == "r0" else None,
                                 lock_base="pinned" if arm in REFERENCE_ARMS else "harness", adapter="variant-clone" if arm.startswith("variant") else "frozen")
                # The receipts of P5.105 and P5.107 name the maintainer tree as their tree; this stage's name the release they extracted.
                check(all(r[k] == v for k, v in built.items()) and r["tree"] == maintainer_tree(T, i, arm)
                      and r["base"] in (case["original_tree"], case["reference_tree"], maintainer_tree(T, i, arm))
                      and r["archive"] == case["reference_archive" if arm in REFERENCE_ARMS or arm == "reference" else "original_archive"], "运行记录的构建 " + i + " " + arm)
                check(DIGEST.fullmatch(r["client"]) and DIGEST.fullmatch(r["tree"]) and DIGEST.fullmatch(r["archive"]) and DIGEST.fullmatch(r["receipt"]), "运行记录的摘要 " + i + " " + arm)
                located = r["status"] in ("diagnostic", "abort", "panic")
                check((r["report"] is not None) == located and (r["position"] is not None) == (located or r["status"] == "compile_blocked"), "运行记录的报告 " + i + " " + arm)
                if r["status"] == "pass":
                    check(r["code"] == 0 and r["parity"] in (None, "same"), "通过的运行 " + i + " " + arm)
    check(T["revmeta"]["A-093"]["patch"] == R1[0] and T["revmeta"]["A-093"]["tree"] == R1[1], "r1 修订")
    return dict(runs=len(rows))


def check_special(T):
    """The per-question conclusions follow from the runs."""
    S, by = T["special"], {}
    for r in T["runs"]:
        by.setdefault((r["a_id"], r["arm"], r["role"]), []).append(r)
    check(set(S) == set(IDS), "特殊题的题目")
    counts = lambda g: dict(passed=sum(r["status"] == "pass" for r in g), diagnostic=sum(r["status"] == "diagnostic" for r in g))  # noqa: E731
    # A-022: the remaining diagnostics of r0 belong to the derive dependency; the independent version passes.
    s = S["A-022"]
    r0, dep, d1 = by[("A-022", "r0", "original_target")], by[("A-022", "dep-only", "original_target")], by[("A-022", "d1", "original_target")]
    check(s["original"] == dict(configurations=2, r0=counts(r0), reference="迁移版测试通过，原输入不能编译（P5.95）") and len(r0) == 2, "A-022 原题")
    check(s["attribution"] == dict(dependency=DEPENDENCY, dependency_only=counts(dep)) and len(dep) == 2, "A-022 版本归属")
    ind = s["independent"]
    check(ind["name"] == "d1" and ind["facade"] == dict(patch=T["conflicts"]["A-022"]["candidate"]["patch"], file="src/impls/collections.rs", tree=T["conflicts"]["A-022"]["candidate"]["result_tree"])
          and ind["dependency"] == DEPENDENCY and ind["fixed"] == ["original tests", "harness lock", "other dependencies"], "A-022 独立维护版本")
    check(ind["targets"] == counts(d1) and len(d1) == 2 and all(r["parity"] == "same" for r in d1), "A-022 独立版本的原目标")
    for arm in ("original", "dep-only", "d1"):
        o = by[("A-022", arm, "ordinary")]
        check(ind["ordinary"][arm] == ("matched" if all(r["status"] == "pass" and r["parity"] == "same" for r in o) else "review"), "A-022 独立普通回归 " + arm)
    beh = {arm: by[("A-022", arm, "behaviour")][0] for arm in ("original", "dep-only", "d1")}
    check(ind["behaviour"] == dict(cases=33, original=beh["original"]["status"], dependency_only=beh["dep-only"]["status"], d1=beh["d1"]["status"], parity=beh["d1"]["parity"]), "A-022 行为程序")
    check(s["conclusion"] == "unsolved_dependency_boundary" and s["counted"] is False, "A-022 结论")
    # A-046: two targets, four configurations, arm by arm; the protective abort is another criterion.
    s = S["A-046"]
    target = lambda arm, slot: [r for r in by[("A-046", arm, "original_target")] if r["slot"].startswith(slot)]  # noqa: E731
    check([t["name"] for t in s["targets"]] == ["oob_index", "remove_offbyone"], "A-046 的目标")
    for t, slot in zip(s["targets"], ("A-046-H88-01", "A-046-H88-02")):
        check(t["configurations"] == 2 and all(t[arm] == arm_status(target(arm, slot)) and len(target(arm, slot)) == 2 for arm in ("original", "reference", "r0")), "A-046 逐目标 " + t["name"])
    passed = lambda arm: sum(r["status"] == "pass" for r in by[("A-046", arm, "original_target")])  # noqa: E731
    check(s["original_criterion"] == dict(r0_passed=passed("r0"), reference_passed=passed("reference"), required=4, conclusion="unsolved_fabrication_required", counted=False), "A-046 原判据")
    # A-093: the adapter is frozen; within its boundary only an abort is sound.
    s = S["A-093"]
    check(s["adapter"] == ADAPTER and s["original"] == dict(configurations=1, r0=arm_status(by[("A-093", "r0", "original_target")])), "A-093 适配层")
    g = {arm: by[("A-093", arm, "original_target")][0] for arm in ("r0", "r1", "reference-frozen", "variant-original", "variant-reference", "variant-r1")}
    check(s["in_boundary"] == dict(reference=g["reference-frozen"]["status"], r0=g["r0"]["status"], r1=g["r1"]["status"], r1_codes=g["r1"]["codes"], conclusion="unsolved_abort_only", counted=False), "A-093 原边界")
    check(s["variant"] == dict(id="A-093-V1", change="adapter_clone_bound", adapter=ADAPTER["variant"], original=g["variant-original"]["status"], reference=g["variant-reference"]["status"],
                               r1=g["variant-r1"]["status"], parity=g["variant-r1"]["parity"], counted=False), "A-093 变体")
    # The variants are recorded apart from the original numbers.
    V = T["variants"]
    check(set(V) == {"A-046-V1", "A-093-V1"}, "变体表")
    check(V["A-046-V1"]["a_id"] == "A-046" and V["A-046-V1"]["kind"] == "criterion" and V["A-046-V1"]["counted"] is False and V["A-046-V1"]["runs"] == dict(
        original=[arm_status(target("original", s_)) for s_ in ("A-046-H88-01", "A-046-H88-02")], reference=[arm_status(target("reference", s_)) for s_ in ("A-046-H88-01", "A-046-H88-02")],
        r0=[arm_status(target("r0", s_)) for s_ in ("A-046-H88-01", "A-046-H88-02")]), "A-046 变体的运行")
    check(V["A-093-V1"]["a_id"] == "A-093" and V["A-093-V1"]["kind"] == "interface" and V["A-093-V1"]["counted"] is False and V["A-093-V1"]["runs"] == dict(
        original=g["variant-original"]["status"], reference=g["variant-reference"]["status"], r1=g["variant-r1"]["status"]), "A-093 变体的运行")
    # The reading tables say the same thing.
    csv = T["special_csv"]
    check(set(csv) == set(IDS) and all(csv[i]["结论"] == CONCLUSION[S[i]["conclusion"]] and csv[i]["计入运行题"] == "否" for i in IDS), "特殊题中文表")
    vt = T["variants_csv"]
    check(set(vt) == set(V) and all(vt[k]["原编号"] == V[k]["a_id"] and vt[k]["类型"] == V[k]["kind"] and vt[k]["计入运行题"] == "否" for k in V), "变体中文表")
    tg = T["targets"]
    check(set(tg) == {"oob_index", "remove_offbyone"} and all(
        tg[name][arm] == zh(arm_status(target({"原版": "original", "参考版": "reference", "维护修订r0": "r0"}[arm], slot)))
        for name, slot in (("oob_index", "A-046-H88-01"), ("remove_offbyone", "A-046-H88-02")) for arm in ("原版", "参考版", "维护修订r0")), "A-046 中文目标表")
    check(all(tg[n]["变体V1"] == "参考版与 r0 通过" for n in tg), "A-046 变体列")
    sc = T["scope"]
    check(set(sc) == {"src/impls/collections.rs", "src/deserialize.rs"} and sc["src/deserialize.rs"]["修订依据"] == DEPENDENCY["patch"] and sc["src/deserialize.rs"]["包"].startswith(DEPENDENCY["package"] + " " + DEPENDENCY["version"])
          and sc["src/impls/collections.rs"]["修订依据"] == T["conflicts"]["A-022"]["candidate"]["patch"] and sc["src/impls/collections.rs"]["包"].startswith("simd-json-derive 0.11.0"), "编辑范围表")
    return dict(variants=len(V))


def check_index(T):
    """The receipt index is the P5.118 index plus exactly the receipts this stage registers."""
    additions = set(T["receipts"]) - set(T["p_receipts"])
    check(set(T["p_receipts"]) <= set(T["receipts"]) and all(T["receipts"][h] == T["p_receipts"][h] for h in T["p_receipts"]), "回执索引相对 " + PREV + " 发生变化")
    named = {r["receipt"] for r in T["runs"] if r["origin"] == "P5.119"}
    check(additions == named and len(additions) == 21 and all(T["receipts"][h]["kind"] == "special_run" for h in additions), "回执索引新增应恰为本阶段的运行回执")
    for r in T["runs"]:
        z = T["receipts"].get(r["receipt"])
        check(z is not None and z["a_id"] == r["a_id"] and (r["origin"] != "P5.119" or z["revision"] == r["arm"]), "运行记录的回执未入索引 " + r["a_id"])
    check(all(x["kind"] == "index_addition" and x["now"] in additions for x in T["changes"]) and {x["now"] for x in T["changes"]} == additions, "变更清单与回执索引不一致")
    check(len(T["changes_csv"]) == len(T["changes"]) and all(r["现值"] == x["now"] and r["说明"] == x["reason"] for r, x in zip(T["changes_csv"], T["changes"])), "变更清单中文表不一致")
    S, P = T["summary"], T["p_summary"]
    moved = {"stage", "date", "previous", "receipt_index", "special_questions"}
    check(set(S) == set(P) | {"special_questions"} and all(S[k] == P[k] for k in S if k not in moved), "统计：相对 " + PREV + " 只有本阶段的记录应变化")
    check(S["previous"] == {"formal_cases": 90, "pending_cases": 20, "freeze": 90} and S["stage"] == STAGE and S["environment"] == STANDARD, "统计：前值或环境")
    check(S["receipt_index"] == dict(total=len(T["receipts"]), by_kind=dict(Counter(z["kind"] for z in T["receipts"].values())), added=len(additions)), "统计：回执索引")
    runs = T["runs"]
    pick = lambda a, arm, role="original_target": [r for r in runs if r["a_id"] == a and r["arm"] == arm and r["role"] == role]  # noqa: E731
    check(S["special_questions"] == dict(
        questions=3, solved=[], independent_versions=["A-022"], variants=["A-046-V1", "A-093-V1"], runs=len(runs),
        a022=dict(d1=arm_status(pick("A-022", "d1")), dependency_only=arm_status(pick("A-022", "dep-only"))),
        a046=dict(r0_passed=sum(r["status"] == "pass" for r in pick("A-046", "r0")), reference_passed=sum(r["status"] == "pass" for r in pick("A-046", "reference")), required=4),
        a093=dict(reference=pick("A-093", "reference-frozen")[0]["status"], r1_variant=pick("A-093", "variant-r1")[0]["status"])), "统计：特殊题")
    return dict(receipts=len(T["receipts"]), added=len(additions))


# ---------------------------------------------------------------- controlled receipts


def check_controlled(root, T, stage):
    """Read every run receipt back; recompute the run rows from the stored output; read the artifacts."""
    folder = Path(root).expanduser().resolve()
    found = {}
    for sub in ("reference-verification", "a110-admission"):
        base = folder / sub
        check(base.is_dir(), "受控材料不完整 " + sub)
        for p in base.rglob("result.json"):
            if not p.is_symlink() and base in p.resolve().parents:
                found[digest(p)] = p
    streams = set()
    for r in T["runs"]:
        h = r["receipt"]
        check(h in found, "缺少受控回执 %s（%s）" % (h[:12], r["a_id"]))
        p = found[h]
        record = read(p)
        check(record["a_id"] == r["a_id"], "回执编号错误 " + h[:12])
        out = p.parent
        if r["origin"] == "P5.119":
            rel = out.relative_to(folder / "a110-admission" / STAGE).parts
            check(out.parts[len(out.parts) - len(rel) - 2] == "a110-admission" and rel[0] == r["a_id"].lower().replace("-", "") and rel[-3] == r["arm"] and rel[-2] == r["client"][:12]
                  and rel[-1] == r["slot"].split("/")[-1] + ("" if r["role"] == "original_target" else "-SB")
                  and (len(rel) == 4 or rel[1] == ("targets" if r["role"] == "original_target" else r["role"]))
                  and record["environment"] == STANDARD, "回执位置或环境 " + h[:12])
            for label, z in record["logs"].items():
                check(re.fullmatch(r"[A-Za-z0-9_-]+", label), "不可信的输出文件名")
                for ext in ("stdout", "stderr"):
                    log = out / (label + "." + ext)
                    check(not log.is_symlink() and log.is_file() and digest(log) == z[ext], "输出摘要不符 " + h[:12])
                    streams.add(log)
            observed, native_out = (out / "observed.stderr").read_bytes(), (out / "native.stdout").read_bytes()
            check(sha((out / "observed.stdout").read_bytes()) == record["miri"]["stdout"] and sha(observed) == record["miri"]["stderr"]
                  and sha(native_out) == record["native"]["stdout"] and digest(out / "native.stderr") == record["native"]["stderr"], "观察文件摘要 " + h[:12])
            row = run_row(record, observed, native_out, "P5.119", maintainer_tree(T, r["a_id"], r["arm"]))
        elif r["origin"] == "P5.107":
            for label, z in record["logs"].items():
                for ext in ("stdout", "stderr"):
                    check(digest(out / (label + "." + ext)) == z[ext], "输出摘要不符 " + h[:12])
                    streams.add(out / (label + "." + ext))
            row = dict(blocked_row(record, (out / "build.stdout").read_bytes(), r["slot"], r["binding"], maintainer_tree(T, r["a_id"], r["arm"])), arm=r["arm"])
        else:
            observed = (out / "observed.stderr").read_bytes()
            check(sha(observed) == record["result"]["stderr"] and sha((out / "observed.stdout").read_bytes()) == record["result"]["stdout"]
                  and digest(out / "meta.stdout") == record["metadata"]["stdout"] and digest(out / "meta.stderr") == record["metadata"]["stderr"], "观察文件摘要 " + h[:12])
            row = dict(run_row(record, observed, None, r["origin"], maintainer_tree(T, r["a_id"], r["arm"])), arm=r["arm"])
        x = record["source"]
        row["release"] = release_of(T, r["a_id"], x["archive"])
        check(row == {k: v for k, v in r.items() if k != "receipt"}, "运行记录与受控回执不一致 " + h[:12])
        check(release_of(T, r["a_id"], x["archive"]) == r["release"] and x["client"] == r["client"] and x["compiled"] == r["compiled"] and x["patch"] == r["patch"]
              and x.get("tree") == r["base"], "构建身份 " + h[:12])
        if r["a_id"] == "A-022" and r["origin"] == "P5.119":
            o = x.get("dependency_overlay", {}).get("replaced")
            check((o["after"] if o else None) == r["overlay"] and (not o or (o["file"], o["package"], o["version"], o["before"]) == (DEPENDENCY["file"], DEPENDENCY["package"], DEPENDENCY["version"], DEPENDENCY["before"])), "依赖覆盖层 " + h[:12])
        if r["a_id"] == "A-093" and r["origin"] == "P5.119":
            check(x["adapter"]["file"] == (ADAPTER["variant"] if r["adapter"] == "variant-clone" else ADAPTER["frozen"]) and x["adapter"]["library"] == ADAPTER["library"], "适配层 " + h[:12])
    # The artifacts of the stage: the dependency edit, the behaviour program and the variant adapter.
    art = folder / "a110-admission" / STAGE
    check(digest(art / "a022/derive-int/deserialize.rs") == DEPENDENCY["after"] and digest(art / "a022/derive-int/derive-int.patch") == DEPENDENCY["patch"]
          and digest(art / "a022/behaviour.rs") == BEHAVIOUR and digest(art / "a093/b219_probe.clone.rs") == ADAPTER["variant"], "受控端的阶段材料")
    spec = read(art / "a022/derive-int/derive-int.json")
    check(all(spec[k] == DEPENDENCY[k] for k in ("package", "version", "file", "before", "after", "patch")), "依赖修订的说明")
    return dict(receipts=len(T["runs"]), streams=len(streams))


def verify(stage, repo, controlled=None):
    stage, repo = Path(stage).resolve(), Path(repo).resolve()
    check_manifest(stage)
    T = load(stage, stage.parent.parent)
    check_tables(T, stage)
    report = dict(runs=len(T["runs"]), **check_special(T), **check_index(T))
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

    def wrong(rows):
        next(x for x in rows if x["a_id"] == "A-022" and x["arm"] == "d1")["status"] = "diagnostic"

    def yes(d):
        p = d / "special.zh.csv"
        p.write_text(p.read_text(encoding="utf-8").replace(",原题未解决", ",已解决", 1), encoding="utf-8")

    def scope(d):
        p = d / "scope.zh.csv"
        p.write_text(p.read_text(encoding="utf-8").replace(DEPENDENCY["patch"], "0" * 64), encoding="utf-8")

    cases = [
        ("正式记录改动", lambda d: edit_jsonl(d / "formal.jsonl", lambda rows: rows["A-001"].__setitem__("review_note", rows["A-001"]["review_note"] + "（改写）")), "逐字节相同"),
        ("运行结论改写", lambda d: edit_rows(d / "runs.jsonl", wrong), "运行记录的报告"),
        ("版本归属改写", lambda d: edit_jsonl(d / "special.jsonl", lambda rows: rows["A-022"]["attribution"].__setitem__("dependency_only", dict(passed=0, diagnostic=2))), "A-022 版本归属"),
        ("逐目标结论改写", lambda d: edit_jsonl(d / "special.jsonl", lambda rows: rows["A-046"]["targets"][0].__setitem__("reference", "pass")), "A-046 逐目标"),
        ("适配层改写", lambda d: edit_jsonl(d / "special.jsonl", lambda rows: rows["A-093"]["adapter"].__setitem__("frozen", "0" * 64)), "A-093 适配层"),
        ("变体计入改写", lambda d: edit_jsonl(d / "variants.jsonl", lambda rows: rows["A-046-V1"].__setitem__("counted", True), "variant"), "A-046 变体的运行"),
        ("中文表改写", yes, "特殊题中文表"),
        ("编辑范围改写", scope, "编辑范围表"),
        ("回执索引漏录", lambda d: write_jsonl(d / "receipts.jsonl", [x for x in read(d / "receipts.jsonl") if x["kind"] != "special_run"]), "回执索引新增应恰为本阶段的运行回执"),
        ("统计改写", lambda d: edit_json(d / "summary.json", lambda s: s["special_questions"].__setitem__("solved", ["A-022"])), "统计：特殊题"),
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
    p.add_argument("--controlled", type=Path, help="可选，只读核对受控端的回执、输出文件与阶段材料")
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
    s = "正式 90 题、待办 20 题、建议冻结 90 题，全部表格与 %s 逐字节相同；3 道特殊题 %d 份运行记录，独立维护版本 1 个，变体 2 个，都不计入运行题；回执索引 %d 份（新增 %d 份）。" % (
        PREV, r["runs"], r["receipts"], r["added"])
    if "controlled" in r:
        s += "已读取 %d 份受控回执并核对 %d 份输出文件。未重新运行原题，未运行模型。" % (r["controlled"]["receipts"], r["controlled"]["streams"])
    else:
        s += "仅公开索引比对，未读取受控回执。"
    print("核对通过。" + s)
    return 0


if __name__ == "__main__":
    sys.exit(main())
