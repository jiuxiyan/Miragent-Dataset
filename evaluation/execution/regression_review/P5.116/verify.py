"""Read-only checks for the P5.116 tables: the scope of applicability of the accepted items.

The stage changes nothing about a question: the formal, pending, candidate, link, control,
requirement, conflict and ledger tables must equal their P5.115 predecessors byte for byte. The
receipt index is the P5.115 index plus the eleven supplementary receipts of this stage, which close
the gaps of the P5.111 review's 40 normal checks for A-019 and A-052. The edit-scope table records,
for six published maintainer patches, what the scoring interface's read-only edit check does with
them; the public part ties the table to the published patches, the controlled part reads the
receipts back. scope116.py --check (controlled tools) recomputes the edit-scope table itself.
With --self-test such faults are applied to an isolated copy and each must be rejected.
No test program is built or run here.

    python3 -I -B evaluation/execution/regression_review/P5.116/verify.py
    python3 -I -B evaluation/execution/regression_review/P5.116/verify.py --controlled ../Miragent-A120-private
    python3 -I -B evaluation/execution/regression_review/P5.116/verify.py --self-test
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
PREFIX = "evaluation/execution/regression_review/"  # patch paths in the edit-scope table are relative to the repository root
SHORT = "regression_review/"  # frozen inputs are named relative to evaluation/execution, as the earlier verifiers do
STANDARD = "11df0b3cf59f49c7fca20ab136bbd760a4e5ce257a9ec3d823bd7ec0cfa5edda"
UB = b"error: Undefined Behavior"
PREV = "P5.115"
SERIES = ("dev", "release")
IDENTICAL = ("formal.jsonl", "pending.jsonl", "candidates.jsonl", "links.jsonl", "controls.jsonl", "requirements.csv", "conflicts.jsonl", "conflicts.zh.json", "ledger.zh.csv")
CLIENT_FILES = {"reorder_checks": "evaluation/execution/regression_review/P5.116/supplementary/reorder_checks.rs",
                "transpose_checks": "evaluation/execution/regression_review/P5.116/supplementary/transpose_checks.rs"}
# Supplementary runs: (question, library, binary, profile, series) -> status.
SUPP = {
    ("A-019", "r2", "reorder_checks", "SB", "debug"): "pass",
    ("A-019", "r2", "reorder_checks", "SB", "release"): "pass",
    ("A-019", "r2", "reorder_checks", "TB", "debug"): "pass",
    ("A-019", "r2", "reorder_checks", "TB", "release"): "pass",
    ("A-019", "r2", "reorder_checks", "native", "debug"): "pass",
    ("A-052", "r1", "transpose_checks", "SB", "debug"): "pass",
    ("A-052", "r1", "transpose_checks", "SB", "release"): "pass",
    ("A-052", "r1", "transpose_checks", "TB", "debug"): "pass",
    ("A-052", "r1", "transpose_checks", "TB", "release"): "pass",
    ("A-052", "r1", "transpose_checks", "native", "debug"): "pass",
    ("A-019", "original", "reorder_checks", "SB", "debug"): "diagnostic",
}
CHECKS = {"reorder_checks": 14, "transpose_checks": 20}
# Maintainer patches checked against the edit range: revision -> published patch and question.
PATCHES = {
    "A-016-r0": ("A-016", "r0", "P5.108/maintainer/A-016-r0.patch"),
    "A-052-r0": ("A-052", "r0", "P5.108/maintainer/A-052-r0.patch"),
    "A-052-r1": ("A-052", "r1", "P5.110/maintainer/A-052-r1.patch"),
    "A-060-r0": ("A-060", "r0", "P5.108/maintainer/A-060-r0.patch"),
    "A-093-r0": ("A-093", "r0", "P5.108/maintainer/A-093-r0.patch"),
    "A-093-r1": ("A-093", "r1", "P5.108/maintainer/A-093-r1.patch"),
}
OWN = ("README.md", "candidates.jsonl", "changes.jsonl", "changes.zh.csv", "conflicts.jsonl", "conflicts.zh.json", "controls.jsonl", "conventions.zh.csv", "edit-scope.jsonl",
       "edit-scope.zh.csv", "formal.jsonl", "ledger.zh.csv", "links.jsonl", "pending.jsonl", "receipts.jsonl", "requirements.csv", "summary.json", "supplementary.jsonl", "verify.py") + tuple(
    "supplementary/%s.rs" % n for n in CLIENT_FILES)
# Earlier public tables that name the revision of every maintainer patch digest a receipt can carry.
PATCH_TABLES = ("regression_review/P5.108/cases.jsonl", "reference_fixes/P5.101/checks.jsonl", "regression_review/P5.107/revisions.jsonl", "regression_review/P5.110/candidates.jsonl")
FROZEN = tuple("regression_review/%s/%s" % (PREV, n) for n in IDENTICAL + ("receipts.jsonl", "summary.json")) + tuple(SHORT + p for _, _, p in PATCHES.values()) + PATCH_TABLES + (
    "regression_review/P5.111-review/evidence/patches-43.csv",)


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


def load(stage, ex):
    rr = ex / "regression_review"
    return dict(
        formal=keyed(read(stage / "formal.jsonl")), pending=keyed(read(stage / "pending.jsonl")), links=keyed(read(stage / "links.jsonl"), "binding"), receipts=keyed(read(stage / "receipts.jsonl"), "receipt"),
        changes=read(stage / "changes.jsonl"), supp=keyed(read(stage / "supplementary.jsonl"), "receipt"), scope=read(stage / "edit-scope.jsonl"), summary=json.loads((stage / "summary.json").read_text(encoding="utf-8")),
        conventions=read(stage / "conventions.zh.csv"), scope_csv=read(stage / "edit-scope.zh.csv"), changes_csv=read(stage / "changes.zh.csv"),
        p_formal=keyed(read(rr / PREV / "formal.jsonl")), p_receipts=keyed(read(rr / PREV / "receipts.jsonl"), "receipt"), p_summary=json.loads((rr / PREV / "summary.json").read_text(encoding="utf-8")),
        review={r["revision"]: r for r in read(rr / "P5.111-review/evidence/patches-43.csv")}, cases108=keyed(read(rr / "P5.108/cases.jsonl")), checks=keyed(read(ex / "reference_fixes/P5.101/checks.jsonl")),
        revmeta=keyed(read(rr / "P5.107/revisions.jsonl")), cand110=read(rr / "P5.110/candidates.jsonl"),
    )


def check_tables(T, stage, repo):
    # Nothing about a question changes.
    for name in IDENTICAL:
        check((stage / name).read_bytes() == (stage.parent / PREV / name).read_bytes(), name + " 必须与 " + PREV + " 逐字节相同")
    check(len(T["formal"]) == 90 and len(T["pending"]) == 20 and len(T["links"]) == 315 and T["summary"]["recommended_freeze"]["cases"] == 90, "范围或建议冻结数量")
    # Supplementary runs that close the gaps of the review's normal checks.
    supp = list(T["supp"].values())
    key = lambda x: (x["a_id"], x["revision"], x["bin"], x["profile"], x["series"])  # noqa: E731
    check(len(supp) == len(SUPP) and {key(x) for x in supp} == set(SUPP) and all(x["status"] == SUPP[key(x)] for x in supp), "补充程序运行集合或结论")
    check(all(x["receipt"] in T["receipts"] for x in supp), "回执索引缺录补充程序回执")
    for x in supp:
        f = T["formal"][x["a_id"]]
        c = f["candidate"]
        selected = x["revision"] == c["revision"] and x["patch"] == c["patch"] and x["tree"] == c["result_tree"]
        original = x["revision"] == "original" and x["patch"] == "" and x["tree"] == f["original_tree"]
        check(selected or original, x["a_id"] + " 补充程序所用修订")
        z = T["receipts"][x["receipt"]]
        check(DIGEST.fullmatch(x["receipt"]) and z["kind"] == "supplementary" and z["a_id"] == x["a_id"] and z["revision"] == x["revision"] and x["client"] == digest(repo / CLIENT_FILES[x["bin"]])
              and x["client_file"] == CLIENT_FILES[x["bin"]] and x["environment"] == STANDARD and x["features"] == "" and x["engine"] == ("native" if x["profile"] == "native" else "miri")
              and x["fail_lines"] == 0, x["a_id"] + " 补充程序回执索引")
        if x["status"] == "pass":
            check(x["code"] == 0 and x["ok_lines"] == CHECKS[x["bin"]], x["a_id"] + " 补充程序通过结果")
        else:
            check(x["code"] == 1 and 0 < x["ok_lines"] < CHECKS[x["bin"]], x["a_id"] + " 补充程序对照结果")
    for name in CLIENT_FILES:
        for engine in ("miri", "native"):
            good = {x["stdout"] for x in supp if x["bin"] == name and x["status"] == "pass" and x["engine"] == engine}
            check(len(good) == 1, "补充程序 " + name + " 各配置输出应一致")
    # Receipt index: the previous one plus exactly the supplementary receipts.
    additions = set(T["receipts"]) - set(T["p_receipts"])
    check(set(T["p_receipts"]) <= set(T["receipts"]) and all(T["receipts"][h] == T["p_receipts"][h] for h in T["p_receipts"]), "回执索引相对 " + PREV + " 发生变化")
    check(additions == set(T["supp"]), "回执索引新增应恰为本阶段补充程序回执")
    check(T["changes"] and all(x["kind"] == "index_addition" and x["was"] == "" and x["now"] in additions for x in T["changes"]) and {x["now"] for x in T["changes"]} == additions,
          "变更清单与回执索引不一致")
    check(len(T["changes_csv"]) == len(T["changes"]) and all(r["现值"] == x["now"] and r["说明"] == x["reason"] for r, x in zip(T["changes_csv"], T["changes"])), "变更清单中文表不一致")
    # Edit scope: one row per patched file, tied to the published patches and the review's patch table.
    scope = T["scope"]
    groups = {}
    for x in scope:
        check(x["a_id"] and x["revision"] and "%s-%s" % (x["a_id"], x["revision"]) in PATCHES, "可编辑范围表的修订 " + x["a_id"])
        i, rev, path = PATCHES["%s-%s" % (x["a_id"], x["revision"])]
        check(i == x["a_id"] and rev == x["revision"] and x["patch_file"] == PREFIX + path, "可编辑范围表的补丁路径 " + x["file"])
        check(digest(repo / x["patch_file"]) == x["patch"] == T["review"]["%s-%s" % (i, rev)]["patch"] and x["result_tree"] == T["review"]["%s-%s" % (i, rev)]["result_tree"], "可编辑范围表的发布补丁 " + x["file"])
        check(all(DIGEST.fullmatch(x[k]) for k in ("base", "patched", "restored", "code_restored") if x[k]) and x["base"] != x["patched"], "可编辑范围表的文件摘要 " + x["file"])
        groups.setdefault(x["patch"], []).append(x["file"])
    for h, files in groups.items():
        text = (repo / (PREFIX + next(p for i, r, p in PATCHES.values() if digest(repo / (PREFIX + p)) == h))).read_text(encoding="utf-8")
        check(sorted(files) == sorted({line.split("/", 1)[1] for line in text.splitlines() if line.startswith("+++ b/")}), "可编辑范围表的文件集合")
    check(len(groups) == len(PATCHES), "可编辑范围表的补丁集合")
    for x in scope:
        raw_rejected = x["verdict"] == "rejected" and (x["locked_lines_touched"] > 0 or x["locked_insertions"] > 0) and x["reason"] in ("locked replacement", "locked insertion", "file not editable")
        raw_ok = x["verdict"] == "accepted" and not x["locked_lines_touched"] and not x["locked_insertions"] and x["restored"] != ""
        check(raw_rejected or raw_ok, "可编辑范围表的原样提交结论 " + x["file"])
        code_ok = x["code_verdict"] == "accepted" and x["code_equal"] is True and x["code_restored"] != ""
        code_bad = x["code_verdict"] == "rejected" and not x["code_equal"] and x["code_reason"]
        check(code_ok or code_bad, "可编辑范围表的代码改动结论 " + x["file"])
        if isinstance(x["view"], dict):
            check(x["view"]["locked_code"] == [] and sum(x["view"]["locked"].values()) + x["view"]["writable_code"] > 0, "可编辑范围表的视图统计 " + x["file"])
    rows = T["scope_csv"]
    check(len(rows) == len(scope) and all(r["文件"] == x["file"] and r["编号"] == x["a_id"] and r["修订"] == x["revision"] and (r["还原代码与补丁代码逐行相同"] == "是") == bool(x["code_equal"])
                                         and (r["代码改动套到视图上提交"] == "通过") == (x["code_verdict"] == "accepted") for r, x in zip(rows, scope)), "可编辑范围中文表与记录不一致")
    # Conventions of the two accepted items.
    conv = keyed(T["conventions"], "编号")
    check(set(conv) == {"A-019", "A-052"} and all(r["选用修订"] == T["formal"][i]["candidate"]["revision"] for i, r in conv.items()), "约定表的题目或修订")
    check(all(any(x["a_id"] == i and x["status"] == "pass" and x["bin"] in r["本阶段补测"] for x in supp) for i, r in conv.items()), "约定表引用的补测")
    # Statistics: nothing moved; the stage records its own checks.
    S, P = T["summary"], T["p_summary"]
    moved = {"stage", "date", "previous", "supplementary", "receipt_index", "revision", "scope_check"}
    check(set(S) == set(P) - {"revision"} | {"scope_check"} and all(S[k] == P[k] for k in S if k not in moved), "统计：相对 " + PREV + " 只有本阶段的检查应变化")
    check(S["previous"] == {"formal_cases": 90, "pending_cases": 20, "freeze": 90} and S["stage"] == STAGE and S["environment"] == STANDARD, "统计：前值或环境")
    check(S["receipt_index"] == dict(total=len(T["receipts"]), by_kind=dict(Counter(z["kind"] for z in T["receipts"].values())), added=len(additions)), "统计：回执索引")
    check(S["supplementary"] == dict(clients={n: digest(repo / f) for n, f in CLIENT_FILES.items()}, runs=len(supp), statuses=dict(Counter(x["status"] for x in supp))), "统计：补充程序")
    check(S["scope_check"] == dict(patches=len(groups), files=len(scope), raw_rejected=sum(1 for x in scope if x["verdict"] == "rejected"), code_accepted=sum(1 for x in scope if x["code_verdict"] == "accepted"),
                                   code_equal=sum(1 for x in scope if x["code_equal"]), questions=sorted({x["a_id"] for x in scope}), table=digest(stage / "edit-scope.jsonl")), "统计：可编辑范围")
    check(S["scope_check"]["raw_rejected"] == S["scope_check"]["files"] == len(scope) and S["scope_check"]["code_equal"] == len(scope), "统计：可编辑范围结论应逐文件成立")
    return dict(receipts=len(T["receipts"]), supplementary=len(supp), scope=len(scope), freeze=S["recommended_freeze"]["cases"])


def check_controlled(root, T, stage):
    """Read every indexed receipt back: kind and revision, and the full identity and outputs of this stage's runs."""
    folder = Path(root).expanduser().resolve()
    found = {}
    for sub in ("reference-verification", "reference-fixes/receipts", "reference-fixes/superseded", "a110-admission"):
        base = folder / sub
        check(base.is_dir(), "受控材料不完整 " + sub)
        for name in ("result.json", "outcome.json"):
            for p in base.rglob(name):
                if not p.is_symlink() and base in p.resolve().parents:
                    found[digest(p)] = p
    loaded, streams = {}, set()

    def load(h, a_id):
        check(h in found, "缺少受控回执 %s（%s）" % (h[:12], a_id))
        if h not in loaded:
            p = found[h]
            r = read(p)
            check(r["a_id"] == a_id, "回执编号错误 " + h[:12])
            logs = r["logs"] if "logs" in r else {"meta": r["metadata"], "observed": r["result"]} if "metadata" in r else {"observed": r["result"]}
            for label, z in logs.items():
                check(re.fullmatch(r"[A-Za-z0-9_-]+", label), "不可信的输出文件名")
                for ext in ("stdout", "stderr"):
                    log = p.with_name(label + "." + ext)
                    check(not log.is_symlink() and digest(log) == z[ext], a_id + " 输出摘要不符 " + h[:12])
                    streams.add(log)
            loaded[h] = (r, p)
        return loaded[h]

    def shape(r):
        if "binding" in r and "result" in r:
            return "original" if r["source"].get("patch") is None else "run", r["source"].get("patch")
        if "status" in r and "codes" in r:
            return "build", r["source"].get("patch")
        if "client" in r and "stage" in r:
            return "supplementary", r["source"].get("patch")
        if "patch" in r and "source_tree" in r:
            return "ordinary", r["patch"]
        raise ValueError("未知回执结构 " + r["a_id"])

    # Revision of every maintainer patch digest that an indexed receipt can carry.
    rev = {(i, T["checks"][i]["patch"]): "r0" for i in T["checks"]}
    rev.update({(i, c["candidate"]["patch"]): c["candidate"]["revision"] for i, c in T["cases108"].items() if c["candidate"]})
    rev.update({(i, v["patch"]): v["revision"] for i, v in T["revmeta"].items()})
    rev.update({(v["a_id"], v["patch"]): v["revision"] for v in T["cand110"]})
    rev.update({(i, v["candidate"]["patch"]): v["candidate"]["revision"] for i, v in T["formal"].items() if v["stage"] != "P5.95"})
    rev.update({(x["a_id"], x["patch"]): x["revision"] for x in T["supp"].values() if x["patch"]})
    rev.update({(x["a_id"], x["patch"]): x["revision"] for x in T["scope"]})
    for h, z in T["receipts"].items():
        r, p = load(h, z["a_id"])
        kind, patch = shape(r)
        check(z["kind"] == kind and z["revision"] == ("original" if patch is None else rev[(z["a_id"], patch)]), "回执索引的类别或修订与受控回执不一致 " + h[:12])
    for x in T["supp"].values():
        r, p = load(x["receipt"], x["a_id"])
        out, err = p.with_name("observed.stdout").read_bytes(), p.with_name("observed.stderr").read_bytes()
        check(r["stage"] == STAGE and r["slot"] == x["slot"] and r["profile"] == x["profile"] and r["series"] == x["series"] and r["engine"] == x["engine"] and r["features"] == ""
              and r["client_file"].endswith("/" + x["bin"] + ".rs") and r["environment"] == x["environment"] == STANDARD and (r["source"]["patch"] or "") == x["patch"]
              and r["source"]["tree"] == x["tree"], x["a_id"] + " 补充程序回执身份")
        check(r["result"]["status"] == x["status"] and r["result"]["code"] == x["code"] and r["result"]["stdout"] == x["stdout"] == hashlib.sha256(out).hexdigest()
              and r["result"]["stderr"] == x["stderr"] == hashlib.sha256(err).hexdigest(), x["a_id"] + " 补充程序回执结论")
        check(sum(1 for line in out.splitlines() if line.startswith(b"ok ")) == x["ok_lines"] and not any(line.startswith(b"FAIL") for line in out.splitlines()), x["a_id"] + " 补充程序输出计数")
        if x["status"] == "pass":
            check(out.rstrip().endswith(b"pass") and not re.search(rb"(?m)^error[:\[]", err) and b"panicked at" not in err, x["a_id"] + " 补充程序输出")
        else:
            check(UB in err and not out.rstrip().endswith(b"pass"), x["a_id"] + " 补充程序对照输出")
    return dict(receipts=len(loaded), streams=len(streams))


def verify(stage, repo, controlled=None):
    stage, repo = Path(stage).resolve(), Path(repo).resolve()
    check_manifest(stage)
    T = load(stage, stage.parent.parent)
    report = check_tables(T, stage, repo)
    if controlled:
        report["controlled"] = check_controlled(controlled, T, stage)
    return report


def edit_jsonl(p, fn, key="a_id"):
    rows = keyed(read(p), key)
    fn(rows)
    write_jsonl(p, rows.values())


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

    def edit_rows(p, fn):
        rows = read(p)
        fn(rows)
        write_jsonl(p, rows)

    def flip(rows):
        next(x for x in rows if x["code_verdict"] == "accepted")["code_verdict"] = "rejected"

    def wrongpatch(rows):
        rows[0]["patch"] = "0" * 64

    def status(rows):
        next(x for x in rows.values() if x["status"] == "pass")["status"] = "fail"

    cases = [
        ("正式记录改动", lambda d: edit_jsonl(d / "formal.jsonl", lambda rows: rows["A-001"].__setitem__("review_note", rows["A-001"]["review_note"] + "（改写）")), "逐字节相同"),
        ("补充程序结论改写", lambda d: edit_jsonl(d / "supplementary.jsonl", status, "receipt"), "补充程序运行集合或结论"),
        ("补充程序行缺失", lambda d: write_jsonl(d / "supplementary.jsonl", [x for n, x in enumerate(read(d / "supplementary.jsonl")) if n]), "补充程序运行集合"),
        ("回执索引漏录", lambda d: write_jsonl(d / "receipts.jsonl", [x for x in read(d / "receipts.jsonl") if x["receipt"] != next(s["receipt"] for s in read(d / "supplementary.jsonl") if s["a_id"] == "A-052")]),
         "回执索引缺录补充程序回执"),
        ("可编辑范围结论翻转", lambda d: edit_rows(d / "edit-scope.jsonl", flip), "可编辑范围表的代码改动结论"),
        ("补丁摘要不符", lambda d: edit_rows(d / "edit-scope.jsonl", wrongpatch), "可编辑范围表的发布补丁"),
        ("统计改写", lambda d: edit_json(d / "summary.json", lambda s: s["scope_check"].__setitem__("code_equal", 0)), "统计：可编辑范围"),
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
    p.add_argument("--controlled", type=Path, help="可选，只读核对受控端的回执与输出文件")
    p.add_argument("--self-test", action="store_true", help="在隔离副本上模拟九类错误并要求全部被拒绝")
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
    s = "正式 90 题、待办 20 题、建议冻结 %d 题，全部表格与 P5.115 逐字节相同；回执索引 %d 份，补充程序运行 %d 次，可编辑范围 %d 个文件。" % (
        r["freeze"], r["receipts"], r["supplementary"], r["scope"])
    if "controlled" in r:
        s += "已读取 %d 份受控回执并核对 %d 份输出文件。未重新运行原题，未运行模型。" % (r["controlled"]["receipts"], r["controlled"]["streams"])
    else:
        s += "仅公开索引比对，未读取受控回执。"
    print("核对通过。" + s)
    return 0


if __name__ == "__main__":
    sys.exit(main())
