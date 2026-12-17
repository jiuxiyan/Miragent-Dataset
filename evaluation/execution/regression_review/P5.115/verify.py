"""Read-only checks for the P5.115 tables: the revised reference implementation of A-036 (r2).

Every count is recomputed from the per-binding link table. All records but A-036 must equal their
P5.114 predecessors byte for byte. The A-036 record is checked against its P5.114 predecessor, the
r2 patch and specification published in this directory, the stage's own configuration records and
the change list, so that a record of another revision, an undeclared change, a reclassified receipt
without a declared change, a wrong freeze count or a rewritten supplementary result is rejected.
With --controlled the cited receipts are read back and their output digests, revisions, sources and
outcomes are verified, including the supplementary client runs. --self-test applies such faults to
an isolated copy and requires each to be rejected. No test program is built or run here.

    python3 -I -B evaluation/execution/regression_review/P5.115/verify.py
    python3 -I -B evaluation/execution/regression_review/P5.115/verify.py --controlled ../Miragent-A120-private
    python3 -I -B evaluation/execution/regression_review/P5.115/verify.py --self-test
"""
import argparse
import copy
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
PREFIX = "evaluation/execution/regression_review/"
STANDARD = "11df0b3cf59f49c7fca20ab136bbd760a4e5ce257a9ec3d823bd7ec0cfa5edda"
EMPTY = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
# Miri writes a fixed 113-byte banner before some outputs; the digest of that prefix is compared
# with the same rule as P5.111-review/evidence/review.py.
BANNER = "395a924e2d900bc7b0b6d6c8d6f5f4b1f4aea01f2f6c01269e0df95092b6c901"
UB = b"error: Undefined Behavior"
REVISED = ("A-065", "A-090")  # the seven build links corrected in P5.112
REVISED_Q = "A-036"  # the question revised in this stage
# Earlier revision stages: the question each one restored and the revision it replaced there.
EARLIER = {"P5.113": ("A-029", "r1"), "P5.114": ("A-033", "r2")}
REVISED_ALL = (REVISED_Q,) + tuple(v[0] for v in EARLIER.values())
REV = "r2"
PREV = "P5.114"
PREV_REV = "r1"  # the revision it had in the previous stage
DEFERRED = set()
PREV_FREEZE = 89
INDEX_TOTAL, INDEX_ADDED = 327, 18
SERIES = ("dev", "release")
CLIENT_FILES = {"itree_checks": "evaluation/execution/regression_review/P5.115/supplementary/itree_checks.rs", "itree_stray": "evaluation/execution/regression_review/P5.115/supplementary/itree_stray.rs"}
# Supplementary runs: (revision, binary, profile, series, library feature) -> status.
SUPP = {
    ('original', 'itree_stray', 'SB', 'debug', ''): 'panic',
    ('r1', 'itree_stray', 'SB', 'debug', ''): 'review',
    ('r1', 'itree_stray', 'native', 'debug', ''): 'fail',
    ('r2', 'itree_checks', 'SB', 'debug', ''): 'pass',
    ('r2', 'itree_checks', 'SB', 'release', ''): 'pass',
    ('r2', 'itree_checks', 'TB', 'debug', ''): 'pass',
    ('r2', 'itree_checks', 'TB', 'release', ''): 'pass',
    ('r2', 'itree_checks', 'native', 'debug', ''): 'pass',
    ('r2', 'itree_stray', 'SB', 'debug', ''): 'pass',
    ('r2', 'itree_stray', 'native', 'debug', ''): 'pass',
}
OWN = ("README.md", "candidates.jsonl", "changes.jsonl", "changes.zh.csv", "conflicts.jsonl", "conflicts.zh.json", "controls.jsonl", "formal.jsonl", "ledger.zh.csv",
       "links.jsonl", "pending.jsonl", "receipts.jsonl", "requirements.csv", "summary.json", "supplementary.jsonl", "verify.py", "maintainer/A-036-r2.patch",
       "maintainer/A-036-r2.json") + tuple("supplementary/%s.rs" % n for n in CLIENT_FILES)
FROZEN = ("regression_review/P5.108/cases.jsonl", "regression_review/P5.108/requirements.csv", "regression_review/P5.108/receipts.jsonl",
          "regression_review/P5.108/candidates.jsonl", "feasibility/P5.95/cases.jsonl", "feasibility/P5.95/admitted.jsonl", "repair/P5.88/suite.json",
          "reference_fixes/P5.101/checks.jsonl", "regression_review/P5.105/configurations.csv", "regression_review/P5.106/paired.csv",
          "regression_review/P5.107/configurations.csv", "regression_review/P5.107/revisions.jsonl", "regression_review/P5.109/formal.jsonl",
          "regression_review/P5.109/receipts.jsonl", "regression_review/P5.110/formal.jsonl", "regression_review/P5.110/receipts.jsonl",
          "regression_review/P5.110/candidates.jsonl", "regression_review/P5.110/admitted.jsonl", "regression_review/P5.111/formal.jsonl",
          "regression_review/P5.111/pending.jsonl", "regression_review/P5.111/receipts.jsonl", "regression_review/P5.111/candidates.jsonl",
          "regression_review/P5.111/conflicts.jsonl", "regression_review/P5.111/conflicts.zh.json", "regression_review/P5.111/requirements.csv",
          "regression_review/P5.111-review/evidence/fix-links-7.csv", "regression_review/P5.111-review/evidence/controls-68.csv") + tuple(
    "regression_review/P5.114/" + n for n in ("formal.jsonl", "pending.jsonl", "links.jsonl", "controls.jsonl", "receipts.jsonl", "candidates.jsonl", "changes.jsonl",
                                               "summary.json", "ledger.zh.csv", "requirements.csv", "conflicts.jsonl", "conflicts.zh.json")) + ("regression_review/P5.113/supplementary.jsonl", "regression_review/P5.114/supplementary.jsonl", "regression_review/P5.113/supplementary/constant_bounds.rs", "regression_review/P5.114/supplementary/fastable_checks.rs", "regression_review/P5.114/supplementary/fastable_pool_checks.rs", )
REVISED_KEYS = ("candidate", "configurations", "link_history", "ordinary", "review", "reverified", "supplementary", "review_note", "date", "interfaces", "limits")


def check(ok, what):
    if not ok:
        raise ValueError(what)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for piece in iter(lambda: f.read(1024 * 1024), b""):
            h.update(piece)
    return h.hexdigest()


def canon(x):
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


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


def maintainer_files(ex):
    files = []
    for stage in ("P5.108", "P5.110") + tuple(EARLIER) + (STAGE,):
        files += sorted(p for p in (ex / "regression_review" / stage / "maintainer").iterdir() if p.suffix in (".patch", ".json"))
    return files


def frozen_files(ex):
    return [ex / f for f in FROZEN] + maintainer_files(ex)


def load(stage, ex):
    """Parse the stage tables and the frozen public inputs they are checked against."""
    rr = ex / "regression_review"
    p_prev = rr / PREV  # the tables of the previous stage
    T = dict(
        formal=keyed(read(stage / "formal.jsonl")), pending=keyed(read(stage / "pending.jsonl")), links=keyed(read(stage / "links.jsonl"), "binding"),
        controls=read(stage / "controls.jsonl"), receipts=keyed(read(stage / "receipts.jsonl"), "receipt"), changes=read(stage / "changes.jsonl"),
        candidates=keyed(read(stage / "candidates.jsonl")), conflicts=keyed(read(stage / "conflicts.jsonl")),
        conf_text=json.loads((stage / "conflicts.zh.json").read_text(encoding="utf-8")), requirements=keyed(read(stage / "requirements.csv"), "binding"),
        summary=json.loads((stage / "summary.json").read_text(encoding="utf-8")), ledger=keyed(read(stage / "ledger.zh.csv"), "编号"),
        supp=keyed(read(stage / "supplementary.jsonl"), "receipt"),
        cases108=keyed(read(rr / "P5.108/cases.jsonl")), base95=keyed(read(ex / "feasibility/P5.95/cases.jsonl")),
        formal95=keyed(read(ex / "feasibility/P5.95/admitted.jsonl")), suite=keyed(json.loads((ex / "repair/P5.88/suite.json").read_text())["tasks"]),
        checks=keyed(read(ex / "reference_fixes/P5.101/checks.jsonl")), first=keyed(read(rr / "P5.105/configurations.csv"), "binding"),
        paired=keyed(read(rr / "P5.106/paired.csv"), "binding"), revised=keyed(read(rr / "P5.107/configurations.csv"), "binding"),
        revmeta=keyed(read(rr / "P5.107/revisions.jsonl")), f110=keyed(read(rr / "P5.110/formal.jsonl")), r110=keyed(read(rr / "P5.110/receipts.jsonl"), "receipt"),
        cand110=read(rr / "P5.110/candidates.jsonl"), fix7=keyed(read(rr / "P5.111-review/evidence/fix-links-7.csv"), "binding"),
        f_prev=keyed(read(p_prev / "formal.jsonl")), p_prev=keyed(read(p_prev / "pending.jsonl")), l_prev=keyed(read(p_prev / "links.jsonl"), "binding"),
        c_prev=keyed(read(p_prev / "candidates.jsonl")), r_prev=keyed(read(p_prev / "receipts.jsonl"), "receipt"), ch_prev=read(p_prev / "changes.jsonl"),
        sum_prev=json.loads((p_prev / "summary.json").read_text(encoding="utf-8")), led_prev=keyed(read(p_prev / "ledger.zh.csv"), "编号"),
        f111=keyed(read(rr / "P5.111/formal.jsonl")), c111=keyed(read(rr / "P5.111/conflicts.jsonl")),
    )
    # Earlier revision stages keep their own supplementary tables; their runs are read back as well.
    T["prev_supp"] = [(st, x) for st in EARLIER for x in read(rr / st / "supplementary.jsonl")]
    T["ctrl68"] = {(r["a_id"], r["profile"]): r for r in read(rr / "P5.111-review/evidence/controls-68.csv")}
    T["ctrl_prev"] = {(r["a_id"], r["series"]): r for r in read(p_prev / "controls.jsonl")}
    # Revision of every maintainer patch digest that can appear in a receipt.
    rev = {(i, T["checks"][i]["patch"]): "r0" for i in T["checks"]}
    rev.update({(i, c["candidate"]["patch"]): c["candidate"]["revision"] for i, c in T["cases108"].items() if c["candidate"]})
    rev.update({(i, v["patch"]): v["revision"] for i, v in T["revmeta"].items()})
    rev.update({(v["a_id"], v["patch"]): v["revision"] for v in T["cand110"]})
    rev.update({(i, v["candidate"]["patch"]): v["candidate"]["revision"] for i, v in T["formal"].items() if v["stage"] != "P5.95"})
    T["rev_of"] = rev
    return T


def candidate(T, i):
    """Revision, patch and tree of the selected candidate of a non-baseline question."""
    if i in T["formal"] and T["formal"][i]["stage"] != "P5.95":
        c = T["formal"][i]["candidate"]
        return dict(revision=c["revision"], patch=c["patch"], tree=c["result_tree"])
    m = T["conflicts"][i]["candidate"]
    return dict(revision=m["revision"], patch=m["patch"], tree=m["result_tree"])


def stats(T, ids):
    rows = [l for l in T["links"].values() if l["a_id"] in ids]
    return dict(cases=len(ids), groups=len({T["suite"][i]["group"] for i in ids}), goals=len({(l["a_id"], l["client"], l["selector"]) for l in rows}),
                configurations=len(rows), results=dict(Counter(l["result"] for l in rows)))


def change_key(x):
    if x["kind"] in ("build_link", "run_link", "ordinary_link"):
        return (x["kind"], x["a_id"], x.get("binding") or x["series"])
    return (x["kind"], x["a_id"], x["now"] if x["kind"] == "index_addition" else x["was"])


def check_manifest(stage):
    entries = {}
    for line in (stage / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        h, relative = line.split("  ", 1)
        path = (stage / relative).resolve()
        check(relative not in entries and DIGEST.fullmatch(h) and path.is_file() and digest(path) == h, "文件摘要不符 " + relative)
        entries[relative] = path
    present = {p.resolve() for p in stage.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt"}
    check(present == {p for rel, p in entries.items() if not rel.startswith("..")}, "版本目录的文件与摘要清单不一致")
    covered = set(entries.values())
    check(all(f in covered for f in frozen_files(stage.parent.parent)), "摘要清单未覆盖全部冻结输入")
    check(all(stage / n in covered for n in OWN), "缺少版本文件")


def check_tables(T, stage, repo):
    formal, pending, links, index = T["formal"], T["pending"], T["links"], T["receipts"]
    req, suite, cases, f_prev = T["requirements"], T["suite"], T["cases108"], T["f_prev"]
    Q = REVISED_Q
    # Scope and partition: the original 110 identifiers, split into formal and pending as in the previous stage.
    check(set(formal) | set(pending) == set(cases) == set(suite) == set(T["base95"]) == set(T["ledger"]) and not set(formal) & set(pending) and len(cases) == 110, "110 题范围")
    check(set(formal) == set(f_prev) and set(pending) == set(T["p_prev"]), "与 " + PREV + " 的题集不一致")
    base = {i for i, v in formal.items() if v["stage"] == "P5.95"}
    check(base == set(T["formal95"]) and all(formal[i] == dict(T["formal95"][i], stage="P5.95") for i in base), "P5.95 基线记录")
    check(Counter(formal[i]["stage"] for i in formal) == Counter({"P5.95": 76, "P5.109": 9, "P5.110": 5}), "准入阶段计数")
    for name in ("requirements.csv", "conflicts.jsonl", "conflicts.zh.json", "pending.jsonl"):
        check((stage / name).read_bytes() == (stage.parent / PREV / name).read_bytes(), name + " 相对前阶段发生变化")
    check(set(T["conflicts"]) == set(pending) == set(T["conf_text"]), "冲突记录范围")
    # Link table: exactly one row per original target binding, agreeing with the suite and the configuration table.
    targets = {g["binding"]: (i, g) for i, t in suite.items() for g in t["requirements"] if g["kind"] == "target"}
    check(set(links) == set(targets) == set(req) and len(links) == 315, "漏配或多余的配置绑定")
    formal_ids, pending_ids = set(formal), set(pending)
    ctrl_by = {(c["a_id"], c["series"]): c for c in T["controls"]}
    check(len(ctrl_by) == len(T["controls"]), "普通对照表重复")
    actual = set()
    for b, l in links.items():
        i, g = targets[b]
        u, z = req[b], cases[i]
        c = None if i in base else candidate(T, i)
        where = i + " " + b[:8]
        check(l["a_id"] == i and l["slot"] == g["slot"] and l["group"] == z["group"] == suite[i]["group"] and l["contract"] == z["contract"] == suite[i]["id"], where + " 绑定身份")
        check(all(l[k] == u[k] for k in ("client", "selector", "profile", "result", "environment", "old_evidence")), where + " 与配置表不一致")
        if i not in REVISED_ALL:  # the configuration table of P5.108 names the first revision; a revised question selects another one
            check(l["revision"] == u["revision"], where + " 与配置表修订不一致")
        check(l["run_receipt"] == u["candidate_evidence"] or i in REVISED_ALL, where + " 运行回执与配置表不一致")
        check(l["status"] == u["status"] == ("baseline" if i in base else "admitted" if i in formal_ids else "pending"), where + " 状态")
        check(l["profile"] == g["slot"].split("/")[-1], where + " 配置名")
        check(all(DIGEST.fullmatch(l[k]) for k in ("client", "selector")) and all(l[k] == "" or DIGEST.fullmatch(l[k]) for k in ("old_evidence", "run_receipt", "build_receipt", "build_patch", "build_tree", "environment")), where + " 摘要格式")
        if i != Q:
            check(l == T["l_prev"][b], where + " 链接行相对 " + PREV + " 发生变化")
        if i in base:
            check(l["evidence"] == "historical_record" and l["original_evidence"] == "p5.95_record" and l["result"] == "historical_pass" and l["origin"] == "P5.95"
                  and not l["run_receipt"] and not l["build_receipt"] and u["old_evidence"] == T["base95"][i]["evidence"], where + " 历史记录")
            continue
        check(l["revision"] == c["revision"] and l["build_patch"] == c["patch"], where + " 修订")
        check(l["evidence"] in ("controlled_receipt", "compat_inline") and l["origin"] in ("P5.105", "P5.106", "P5.107", "P5.110") + tuple(EARLIER) + (STAGE,), where + " 证据状态")
        # The public stage table named by origin must have published this very run receipt.
        if l["origin"] == "P5.106":
            p = T["paired"][b]
            check(p["a_id"] == i and p["patched_receipt"] == l["run_receipt"] and p["patch"] == c["patch"] and p["result_tree"] == c["tree"], where + " P5.106 配对表")
        elif l["origin"] == "P5.107":
            r = T["revised"][b]
            check(r["a_id"] == i and r["receipt"] == l["run_receipt"] and r["revision"] == c["revision"] and r["patch"] == c["patch"] and r["result_tree"] == c["tree"], where + " P5.107 修订表")
        elif l["origin"] == "P5.105":
            r = T["first"][b]
            check(r["a_id"] == i and r["receipt"] == l["run_receipt"] and r["patch"] == c["patch"] and r["result_tree"] == c["tree"], where + " P5.105 首轮表")
        elif l["origin"] == "P5.110":
            check(i in T["f110"] and T["f110"][i]["stage"] == "P5.110" and any(x["a_id"] == i for x in T["cand110"]), where + " P5.110 范围")
        elif l["origin"] in EARLIER:
            # An earlier revision stage published this run and build for the question it restored then.
            check(i == EARLIER[l["origin"]][0] and i in formal and formal[i].get("reverified") == {"stage": l["origin"], "revision": l["revision"]} and c["revision"] == l["revision"],
                  where + " 前次修订范围")
            rec = next(x for x in formal[i]["configurations"] if x["binding"] == b)
            check(rec["receipt"] == l["run_receipt"] and rec["build_receipt"] == l["build_receipt"], where + " 前次修订的发布记录与链接表不一致")
        else:
            # This stage: the run and build receipts of the new revision, published in the stage's own record of the question.
            check(i == Q and c["revision"] == REV and formal[i]["reverified"] == {"stage": STAGE, "revision": REV}, where + " 本阶段修订范围")
            rec = next(x for x in formal[i]["configurations"] if x["binding"] == b)
            check(rec["receipt"] == l["run_receipt"] and rec["build_receipt"] == l["build_receipt"], where + " 本阶段发布记录与链接表不一致")
        # Build reference: a build of this very revision, the one published for this binding.
        if l["evidence"] == "compat_inline":
            # A-008: the compatibility run carries its own build metadata and has no separate build key.
            k, s = l["compat"], l["compat"]["standard_environment"]
            check(i == "A-008" and l["origin"] == "P5.106" and l["build_receipt"] == "" and l["build_result"] == "" and l["build_tree"] == c["tree"]
                  and l["paired_original_receipt"] == l["old_evidence"] and l["original_evidence"] == "p5.106_paired_receipt", where + " 兼容配对记录")
            check(k["paired_original"] == T["paired"][b]["original_receipt"] and k["metadata_code"] == 0 and k["target"] == "x86_64-unknown-linux-gnu"
                  and k["rustflags"] == "--cap-lints warn" and k["environment"] == l["environment"], where + " 兼容配对字段")
            check(s["build"] == T["first"][b]["build_receipt"] and s["patched_run"] == T["first"][b]["receipt"] and s["original_run"] == T["paired"][b]["first_receipt"]
                  and s["environment"] == STANDARD and s["build_result"] == s["patched_result"] == "pass" and s["original_result"] == "build", where + " 标准环境旁证")
        else:
            cfg110 = next((x for x in T["f110"][i]["configurations"] if x["binding"] == b), None) if l["origin"] == "P5.110" else None
            if l["origin"] == "P5.107":
                table = T["revised"][b]["build_receipt"]
            elif l["origin"] in ("P5.105", "P5.106"):
                table = T["first"][b]["build_receipt"]
            elif l["origin"] == "P5.110":
                table = cfg110["build_receipt"]
            else:
                table = next(x["build_receipt"] for x in formal[i]["configurations"] if x["binding"] == b)
            if cfg110 is not None:
                check(cfg110["receipt"] == l["run_receipt"] and T["r110"][table]["kind"] == "build", where + " P5.110 构建索引")
            check(DIGEST.fullmatch(l["build_receipt"]) and l["build_receipt"] == table, where + " 跨修订构建引用：构建回执与发布该运行的阶段表不一致")
            check(index[l["build_receipt"]]["revision"] == l["revision"] and index[l["build_receipt"]]["kind"] == "build", where + " 跨修订构建引用：构建所属修订与候选修订不一致")
            source = T["revised"][b] if l["origin"] == "P5.107" else T["first"][b] if l["origin"] in ("P5.105", "P5.106") else None
            check(l["build_tree"] == (source["result_tree"] if source else c["tree"]), where + " 构建源码树")
            if l["result"] == "build":
                check(l["status"] == "pending" and l["build_result"] == T["first"][b]["build"] and l["build_result"] in ("reject", "compiler")
                      and sorted(l["build_codes"]) == sorted(T["first"][b]["compiler"].split("+")), where + " 构建拒绝")
            else:
                check(l["build_result"] == "pass" and not l["build_codes"], where + " 构建结果")
            if i in formal_ids:
                check(l["result"] == "pass" and l["exit_code"] == "0", where + " 正式配置应通过")
        if l["original_evidence"] == "p5.106_paired_receipt":
            check(b in T["paired"] and T["paired"][b]["original_receipt"] == l["old_evidence"] == l["paired_original_receipt"], where + " 配对原版回执")
        else:
            check(l["original_evidence"] == "p5.95_record" and l["old_evidence"] == T["base95"][i]["evidence"] and not l.get("paired_original_receipt"), where + " 原版证据来源")
    for b, r in T["fix7"].items():
        l = links[b]
        check(r["a_id"] == l["a_id"] and r["observed_build"] == l["build_receipt"] and r["run_receipt"] == l["run_receipt"] and r["published_build"] != l["build_receipt"], "纠正表 " + b[:8])
    check(set(T["fix7"]) == {b for b, l in links.items() if l["a_id"] in REVISED} and len(T["fix7"]) == 7, "纠正表范围")
    # Conflict evidence of the pending questions must agree with the link table.
    for i, rec in T["conflicts"].items():
        for e in rec["evidence"]:
            check(e["build_receipt"] in index and e.get("receipt", e["build_receipt"]) in index, i + " 冲突证据回执索引")
            if e["binding"] in links and e["revision"] == links[e["binding"]]["revision"]:
                l = links[e["binding"]]
                check(e["build_receipt"] == l["build_receipt"] and e.get("receipt") == l["run_receipt"] and e["outcome"] == l["result"], i + " 冲突证据与链接表不一致")
    # Formal records: every record but the one revised here equals its previous-stage predecessor.
    for i, v in formal.items():
        if i != Q:
            check(v == f_prev[i], i + " 正式记录相对前阶段发生变化")
    v, b, c = formal[Q], f_prev[Q], candidate(T, Q)
    mine = [l for l in links.values() if l["a_id"] == Q]
    a = copy.deepcopy(v)
    cand = a["candidate"]
    check(cand["patch_file"] == T["candidates"][Q]["patch_file"] and cand["spec_file"] == T["candidates"][Q]["spec_file"], Q + " 正式表与候选索引路径不一致")
    check(cand["patch_file"].startswith(PREFIX + STAGE + "/maintainer/") and ".." not in cand["patch_file"] and (repo / cand["patch_file"]).is_file(), Q + " 补丁路径必须从仓库根目录解析")
    spec = json.loads((repo / cand["spec_file"]).read_text(encoding="utf-8"))
    check(digest(repo / cand["patch_file"]) == cand["patch"] == spec["patch"] == c["patch"] and digest(repo / cand["spec_file"]) == cand["spec"], Q + " 补丁或规格摘要")
    check(spec["a_id"] == Q and spec["after"] == cand["result_tree"] == c["tree"] and spec["origin"] == cand["origin"] == "authored" and spec["purpose"] == cand["purpose"]
          and sorted(spec["files"]) == cand["files"] and spec["before"] == b["original_tree"] and spec["archive"] == b["original_archive"], Q + " 规格与正式记录不一致")
    check(cand["revision"] == REV and b["candidate"]["revision"] == PREV_REV and cand["patch"] != b["candidate"]["patch"] and cand["result_tree"] != b["candidate"]["result_tree"], Q + " 修订标识")
    check(all(formal[i]["candidate"]["patch"] != cand["patch"] for i in formal if i != Q and formal[i]["stage"] != "P5.95"), Q + " 修订补丁与另一题相同")
    check([x["binding"] for x in a["configurations"]] == [l["binding"] for l in mine] and len(mine) == len(b["configurations"]), Q + " 正式配置集合")
    old = {x["binding"]: x for x in b["configurations"]}
    for x, l in zip(a["configurations"], mine):
        check(x["receipt"] == l["run_receipt"] and all(x[k] == l[k] for k in ("result", "exit_code", "build_receipt", "slot", "client", "selector", "profile")) and x["result"] == "pass" and x["exit_code"] == "0",
              Q + " 正式配置与链接表不一致 " + x["binding"][:8])
        y = old[x["binding"]]
        check(x["receipt"] != y["receipt"] and x["build_receipt"] != y["build_receipt"], Q + " 修订后的证据应不同于 " + PREV_REV + " " + x["binding"][:8])
        if x["build_receipt"] != y["build_receipt"]:
            actual.add(("build_link", Q, x["binding"]))
        if x["receipt"] != y["receipt"]:
            actual.add(("run_link", Q, x["binding"]))
    check(a["review"] == {"status": "accepted", "recommended_freeze": True, "source": STAGE, "stage": STAGE} and a["reverified"] == {"stage": STAGE, "revision": REV}
          and b["review"]["status"] == "deferred" and Q not in DEFERRED, Q + " 复核标记")
    actual.add(("review_flag", Q, "deferred"))
    actual.add(("revision", Q, PREV_REV + "|" + b["candidate"]["patch"]))
    # Link history: the records of the replaced revision exactly as the previous stage published them.
    hist = a.get("link_history", [])
    check([h["binding"] for h in hist] == [l["binding"] for l in mine], Q + " 历史记录集合")
    for h in hist:
        y = old[h["binding"]]
        check(h["revision"] == PREV_REV and h["run_receipt"] == y["receipt"] and h["build_receipt"] == y["build_receipt"] and h["result"] == y["result"] == "pass" and h["exit_code"] == y["exit_code"]
              and h["build_result"] == "pass" and h["build_patch"] == b["candidate"]["patch"] and not h["build_codes"] and index[h["build_receipt"]]["roles"] == ["history"]
              and index[h["run_receipt"]]["roles"] == ["history"], Q + " 历史记录与 " + PREV + " 发布的 " + PREV_REV + " 记录不一致 " + h["binding"][:8])
    # Ordinary regression: the new receipts are primary; the block of the replaced revision is kept as history.
    check(a["ordinary"]["dev"] == ctrl_by[(Q, "dev")]["primary"] and a["ordinary"]["release"] == ctrl_by[(Q, "release")]["primary"]
          and a["ordinary"]["revision"] == REV and a["ordinary"]["frozen"] == "matched" and a["ordinary"]["native_profiles"] == a["ordinary"]["miri_profiles"] == 2, Q + " 普通回执主记录")
    hist = a["ordinary"]["history"]
    check(len(hist) == 1 and hist[0]["role"] == "superseded" and hist[0]["revision"] == PREV_REV
          and all(hist[0][k] == b["ordinary"][k] for k in b["ordinary"] if k != "history"), Q + " 历史普通回执")
    for s in SERIES:
        if ctrl_by[(Q, s)]["primary"] != b["ordinary"][s]:
            actual.add(("ordinary_link", Q, s))
    # Supplementary client runs: the published table and the record agree.
    sup_rec = a["supplementary"]
    check(sup_rec["clients"] == {n: {"sha": digest(repo / CLIENT_FILES[n]), "file": CLIENT_FILES[n]} for n in CLIENT_FILES}, Q + " 补充程序源码与记录不一致")
    check(sup_rec["runs"] == [x["receipt"] for x in T["supp"].values() if x["revision"] == REV]
          and sup_rec["contrast"] == [x["receipt"] for x in T["supp"].values() if x["revision"] != REV], Q + " 补充程序记录与补充表不一致")
    for k in REVISED_KEYS:
        a.pop(k, None)
    d = copy.deepcopy(b)
    for k in REVISED_KEYS:
        d.pop(k, None)
    check(a == d, Q + " 正式记录存在未声明的变化")
    for i, v in pending.items():
        check(v == T["p_prev"][i], i + " 待办记录相对 " + PREV + " 发生变化")
    for i, v in T["candidates"].items():
        if i != Q:
            check(v == T["c_prev"][i], i + " 候选索引相对 " + PREV + " 发生变化")
    check(T["candidates"][Q] == dict(T["c_prev"][Q], files=cand["files"], origin=cand["origin"], patch=cand["patch"], patch_file=cand["patch_file"], revision=REV,
                                      spec=cand["spec"], spec_file=cand["spec_file"], tree=cand["result_tree"], outcomes=dict(Counter(l["result"] for l in mine))),
          Q + " 候选索引与正式记录不一致")
    # Supplementary table: exactly the expected runs with their statuses; the new revision passes wherever the environment allows it.
    supp = list(T["supp"].values())
    key = lambda x: (x["revision"], x["bin"], x["profile"], x["series"], x["features"])  # noqa: E731
    check(len(supp) == len(SUPP) and {key(x) for x in supp} == set(SUPP) and all(x["status"] == SUPP[key(x)] for x in supp), "补充程序运行集合或结论")
    for name in CLIENT_FILES:
        good = [x for x in supp if x["revision"] == REV and x["bin"] == name and x["status"] == "pass"]
        check(all(x["code"] == 0 and x["fail_lines"] == 0 and x["ok_lines"] == good[0]["ok_lines"] > 0 and x["patch"] == c["patch"] and x["tree"] == c["tree"] for x in good), Q + " 补充程序 " + name + " 通过结果")
        check(all(len({x["stdout"] for x in good if x["engine"] == e}) <= 1 for e in ("miri", "native")), Q + " 补充程序 " + name + " 各配置输出应一致")
        check(all(x["code"] == 1 and x["ok_lines"] == 0 and not x["fail_lines"] for x in supp if x["revision"] == REV and x["bin"] == name and x["status"] == "environment"), Q + " 补充程序环境受限记录")
    check(all(x["code"] in (1, 101) and x["patch"] == b["candidate"]["patch"] and x["tree"] == b["candidate"]["result_tree"] for x in supp if x["revision"] == PREV_REV), Q + " 补充程序对照修订")
    check(all(x["code"] in (1, 101) and x["patch"] == "" and x["tree"] == b["original_tree"] for x in supp if x["revision"] == "original"), Q + " 补充程序原版对照")
    check(all(x["revision"] in (REV, PREV_REV, "original") for x in supp), Q + " 补充程序运行的修订范围")
    check(all(x["a_id"] == Q and x["client"] == sup_rec["clients"][x["bin"]]["sha"] and x["client_file"] == CLIENT_FILES[x["bin"]] and x["environment"] == STANDARD and DIGEST.fullmatch(x["receipt"])
              and x["engine"] == ("native" if x["profile"] == "native" else "miri") and x["slot"].endswith("/" + "/".join([x["profile"], x["series"]] + ([x["features"]] if x["features"] else [])))
              and index[x["receipt"]]["kind"] == "supplementary" and index[x["receipt"]]["revision"] == x["revision"] for x in supp), Q + " 补充程序回执索引")
    check(all(z["kind"] == "supplementary" or z["a_id"] == Q for h, z in index.items() if h not in T["r_prev"]), "本阶段新增回执应只属于本题或为补充程序回执")
    # Receipt index: complete for every cited digest and labelled with the revision it belongs to.
    cited = set()
    for l in links.values():
        cited |= {l["run_receipt"], l["build_receipt"], l.get("paired_original_receipt", "")} - {""}
        if l["evidence"] == "compat_inline":
            se = l["compat"]["standard_environment"]
            cited |= {se["build"], se["patched_run"], se["original_run"], l["compat"]["paired_original"]}
    for w in formal.values():
        if w["stage"] != "P5.95":
            o = w["ordinary"]
            cited |= {o["dev"], o["release"]} | set(o.get("other_runs", {}).values())
            for h in o.get("history", []):
                cited |= {h["dev"], h["release"]} | set(h.get("other_runs", {}).values())
            cited |= {h[n] for h in w.get("link_history", []) for n in ("build_receipt", "run_receipt")} | {h["receipt"] for h in w.get("other_observations", [])}
            cited |= {h for v in w.get("supplementary", {}).values() if isinstance(v, list) for h in v}
    for ctl in T["controls"]:
        cited.add(ctl["primary"])
        cited |= {h["receipt"] for h in ctl["history"]}
    for rec in T["conflicts"].values():
        for e in rec["evidence"]:
            cited |= {e["build_receipt"], e.get("receipt", e["build_receipt"]), e.get("original_receipt", "")} - {""}
        cited |= set(rec["ordinary"].values())
    check(cited <= set(index) and set(T["r_prev"]) <= set(index), "回执索引不完整：" + ",".join(sorted(cited - set(index))[:3]))
    check(len(T["controls"]) == 68 and set(ctrl_by) == {(i, s) for i in T["c_prev"] for s in SERIES}, "普通对照表范围")
    for (i, s), ctl in ctrl_by.items():
        cd = candidate(T, i)
        # Every control matches natively; A-093 alone has no Miri run under the standard toolchain (only its r1 legacy record does).
        check(ctl["revision"] == cd["revision"] and ctl["patch"] == cd["patch"] and ctl["source_tree"] == cd["tree"] and ctl["native"] == "match"
              and (ctl["miri"] == "match" or (i == "A-093" and ctl["miri"] == "not_run" and i in pending_ids)), i + " 主对照修订 " + s)
        check(index[ctl["primary"]]["kind"] == "ordinary" and index[ctl["primary"]]["revision"] == cd["revision"] and "primary" in index[ctl["primary"]]["roles"], i + " 主对照索引 " + s)
        for h in ctl["history"]:
            check(index[h["receipt"]]["kind"] == "ordinary" and index[h["receipt"]]["revision"] == h["revision"], i + " 历史对照索引 " + s)
            if h["role"] == "superseded_primary":
                check(h["revision"] != cd["revision"] and h["patch"] != cd["patch"], i + " 历史主对照应为另一修订 " + s)
        if i != Q:
            check(ctl == T["ctrl_prev"][(i, s)], i + " 普通对照相对 " + PREV + " 发生变化 " + s)
            r = T["ctrl68"][(i, s)]
            published = T["f111"][i]["ordinary"][s] if i in formal_ids else T["c111"][i]["ordinary"][s]  # what the review saw
            # A question restored by an earlier stage has a new primary; what the review selected is kept as published_p5111.
            selected = ctl["published_p5111"] if i in REVISED_ALL else ctl["primary"]
            check(r["selected"] == selected and r["published"] == ctl["published_p5111"] == published, i + " 与独立复核的对照表不一致 " + s)
        else:
            # The primary control is the new revision; the previous primary is history next to it.
            check(ctl["published_p5111"] == b["ordinary"][s] != ctl["primary"] and ctl["history"][:-1] == T["ctrl_prev"][(i, s)]["history"]
                  and ctl["history"][-1]["role"] == "superseded_primary" and ctl["history"][-1]["receipt"] == ctl["published_p5111"] and ctl["history"][-1]["revision"] == PREV_REV, i + " 普通对照历史 " + s)
    for h, z in index.items():
        check(z["kind"] in ("build", "run", "original", "ordinary", "supplementary") and z["roles"] and (z["revision"] == "original" or re.fullmatch(r"r[0-9]+", z["revision"])), "回执索引字段 " + h[:8])
        if "primary" in z["roles"]:
            check(z["revision"] == candidate(T, z["a_id"])["revision"], "主记录回执的修订与候选不一致 " + h[:8])
        if z["a_id"] in REVISED_ALL and {"history", "superseded"} & set(z["roles"]):
            replaced = PREV_REV if z["a_id"] == Q else EARLIER[formal[z["a_id"]]["reverified"]["stage"]][1]
            check(z["revision"] == replaced, z["a_id"] + " 的历史回执应为被替换修订 " + replaced + " 的记录 " + h[:8])
        if z["kind"] == "supplementary":
            check(z["a_id"] in REVISED_ALL, "补充程序回执归属 " + h[:8])
        if h in T["r_prev"] and z["roles"] != T["r_prev"][h]["roles"]:
            actual.add(("index_role", z["a_id"], h))
    for h in set(index) - set(T["r_prev"]):
        actual.add(("index_addition", index[h]["a_id"], h))
    # Change list: exactly the differences above, and each entry true.
    declared = {}
    for x in T["changes"]:
        k = change_key(x)
        check(k not in declared, "变更清单重复 " + str(k))
        declared[k] = x
    check(set(declared) == actual, "变更清单与实际差异不一致：" + ",".join(sorted("%s:%s:%s" % k for k in set(declared) ^ actual)[:4]))
    for (kind, i, key), x in declared.items():
        check(i == Q, "只有 " + Q + " 应有变更")
        if kind == "build_link":
            l, y = links[x["binding"]], old[x["binding"]]
            check(key == x["binding"] == y["binding"] and y["build_receipt"] == x["was"] and x["now"] == l["build_receipt"] and x["run_receipt"] == l["run_receipt"], i + " 构建引用变更不实")
        elif kind == "run_link":
            l, y = links[x["binding"]], old[x["binding"]]
            check(key == x["binding"] == y["binding"] and y["receipt"] == x["was"] and x["now"] == l["run_receipt"] and x["build_receipt"] == l["build_receipt"], i + " 运行引用变更不实")
        elif kind == "ordinary_link":
            check(key == x["series"] and b["ordinary"][x["series"]] == x["was"] and ctrl_by[(i, x["series"])]["primary"] == x["now"], i + " 普通回执变更不实")
        elif kind == "revision":
            pass
        elif kind == "revision":
            check(x["was"] == PREV_REV + "|" + b["candidate"]["patch"] and x["now"] == REV + "|" + cand["patch"], i + " 修订变更不实")
        elif kind == "review_flag":
            check(x["was"] == "deferred" and x["now"] == "accepted" and formal[i]["review"]["status"] == "accepted", i + " 复核标记变更不实")
        elif kind == "index_role":
            check(T["r_prev"][key]["roles"] != [x["now"]] and index[key]["roles"] == [x["now"]] and x["now"] in ("history", "superseded"), i + " 回执用途变更不实")
        elif kind == "index_addition":
            check(key == x["now"] and x["was"] == "" and key in index and key not in T["r_prev"], i + " 索引补录不实")
        else:
            raise ValueError("未知变更类型 " + kind)
    # Statistics recomputed from the link table; nothing moved but the freeze set.
    S = T["summary"]
    check(all(S[k] == T["sum_prev"][k] for k in ("scope", "formal", "pending", "evidence", "formal_by_stage", "pending_by_conflict_category", "shared_groups")), "统计：相对前阶段只有建议冻结应变化")
    check(S["scope"] == stats(T, set(cases)) and S["formal"] == stats(T, formal_ids) and S["pending"] == stats(T, pending_ids), "统计：范围、正式或待办")
    check(S["scope"]["cases"] == 110 and S["scope"]["groups"] == 102 and S["scope"]["goals"] == 166 and S["scope"]["configurations"] == 315, "统计：原始基准应为 110 题、102 组、166 个目标、315 项配置")
    frozen_ids = formal_ids - set(DEFERRED)
    expected = dict(stats(T, frozen_ids), deferred=sorted(DEFERRED), restored=[Q], baseline_cases=len(base), baseline_independent_ordinary_passed=sum(1 for i in base if cases[i]["recommended"]),
                    baseline_review_flags=sorted(i for i in base if not cases[i]["recommended"]))
    check(S["recommended_freeze"] == expected and len(frozen_ids) == PREV_FREEZE + 1 and expected["deferred"] == sorted(DEFERRED), "统计：建议冻结")
    reverified = {}
    for i, w in formal.items():
        if w.get("reverified"):
            reverified.setdefault(w["reverified"]["stage"], []).append(i)
    check(S["reverified_by_stage"] == reverified and reverified.get(STAGE) == [Q], "统计：复核阶段")
    mine_q = [l for l in links.values() if l["a_id"] == Q]
    check(S["revision"] == dict(question=Q, revision=REV, patch=cand["patch"], tree=cand["result_tree"], files=sorted(spec["files"]), build_links=len(mine_q), run_links=len(mine_q), ordinary_links=2,
                                review_flags=1, index_roles=sum(1 for x in T["changes"] if x["kind"] == "index_role"), supplementary_runs=len(SUPP), new_admissions=0), "统计：修订")
    check(S["supplementary"] == dict(clients={n: x["sha"] for n, x in sup_rec["clients"].items()}, runs=len(SUPP), statuses=dict(Counter(x["status"] for x in supp))), "统计：补充程序")
    check(S["receipt_index"] == dict(total=len(index), by_kind=dict(Counter(z["kind"] for z in index.values())), added=len(set(index) - set(T["r_prev"]))) and S["receipt_index"]["total"] == INDEX_TOTAL
          and S["receipt_index"]["added"] == INDEX_ADDED, "统计：回执索引")
    check(S["environment"] == STANDARD and S["previous"] == {"formal_cases": 90, "pending_cases": 20, "freeze": PREV_FREEZE} and S["stage"] == STAGE, "统计：环境或前值")
    # Ledger rows agree with the records.
    for i, row in T["ledger"].items():
        mine_i = [l for l in links.values() if l["a_id"] == i]
        check(int(row["目标数"]) == len({(l["client"], l["selector"]) for l in mine_i}) and int(row["配置数"]) == len(mine_i)
              and int(row["配置通过"]) == sum(l["result"] in ("pass", "historical_pass") for l in mine_i)
              and row["构建回执"] == ";".join(sorted({l["build_receipt"] for l in mine_i if l["build_receipt"]})), i + " 台账计数")
        if i != Q:
            check(row == T["led_prev"][i], i + " 台账行相对 " + PREV + " 发生变化")
        else:
            check(row["状态"] == "正式准入" and row["准入阶段"] == formal[i]["stage"] and row["选用修订"] == REV and row["建议冻结"] == "是"
                  and row["候选证据"] == ";".join(l["run_receipt"] for l in mine_i) and row["阻塞或说明"] == formal[i]["review_note"], i + " 台账修订行")
    freeze = Counter(r["建议冻结"] for r in T["ledger"].values())  # baseline rows read 历史保留, other formal rows 是, deferred rows 暂缓
    check(freeze["暂缓"] == len(DEFERRED) and freeze["是"] == len(frozen_ids) - len(base) == PREV_FREEZE + 1 - 76 and freeze["历史保留"] + freeze["历史保留（独立普通检查需复核）"] == len(base) == 76, "台账冻结数量")
    return dict(links=len(links), receipts=len(index), controls=len(T["controls"]), changes=len(T["changes"]), supplementary=len(supp))


def check_controlled(root, T, stage):
    """Read every indexed receipt back: output digests, revisions, sources, build chains and outcomes."""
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

    def status(run, p):
        # Frozen P5.105 rule: a run rejected with a bare lifetime error is a build rejection.
        s = run["result"]["status"]
        err = p.with_name("observed.stderr").read_bytes()
        if s == "review" and b"error: lifetime may not live long enough" in err:
            s = "build"
        return s, err

    def shape(r):
        if "binding" in r and "result" in r:
            return ("original" if r["source"].get("patch") is None else "run"), r["source"].get("patch")
        if "status" in r and "codes" in r:
            return "build", r["source"].get("patch")
        if "client" in r and "stage" in r:
            return "supplementary", r["source"].get("patch")
        if "patch" in r and "source_tree" in r:
            return "ordinary", r["patch"]
        raise ValueError("未知回执结构 " + r["a_id"])

    index, links, formal = T["receipts"], T["links"], T["formal"]
    Q = REVISED_Q
    for h, z in index.items():
        r, p = load(h, z["a_id"])
        kind, patch = shape(r)
        rev = "original" if patch is None else T["rev_of"][(z["a_id"], patch)]
        check(z["kind"] == kind and z["revision"] == rev, "回执索引的类别或修订与受控回执不一致 " + h[:12])
    # The revision under test is the one published in the stage directory; the same holds for the selections of the earlier revision stages.
    published = {Q: (STAGE, REV)}
    for st, (i, _) in EARLIER.items():
        published[i] = (st, formal[i]["candidate"]["revision"])
    for i, (st, r) in published.items():
        rev = folder / "a110-admission" / "revisions" / i / r
        check(digest(rev / "spec.json") == digest(stage.parent / st / ("maintainer/%s-%s.json" % (i, r))) and digest(rev / "change.patch") == digest(stage.parent / st / ("maintainer/%s-%s.patch" % (i, r))),
              "受控端的修订文件与发布文件不一致 " + i)
    chains = originals = compat = 0
    for b, l in links.items():
        if l["evidence"] == "historical_record":
            continue
        i, c = l["a_id"], candidate(T, l["a_id"])
        if l["original_evidence"] == "p5.106_paired_receipt":
            r, p = load(l["old_evidence"], i)
            s, err = status(r, p)
            check(r["binding"] == b and s == "diagnostic" and r["result"]["code"] == 1 and r["source"]["tree"] == T["suite"][i]["old"] and UB in err, i + " 配对原版诊断 " + b[:8])
            originals += 1
        r, p = load(l["run_receipt"], i)
        check(r["binding"] == b and r["slot"] == l["slot"] and r["contract"] == l["contract"] and r["profile"] == l["profile"] and r["selector"] == l["selector"]
              and r["environment"] == l["environment"] and r["metadata"]["code"] == 0, i + " 运行回执身份 " + b[:8])
        s, err = status(r, p)
        check(s == l["result"] and str(r["result"]["code"]) == l["exit_code"] and (s != "pass" or not re.search(rb"(?m)^error[:\[]|memory leaked|unsupported operation:", err)), i + " 运行回执结论 " + b[:8])
        check(r["source"]["archive"] == T["cases108"][i]["source_sha256"] and r["source"]["patch"] == l["build_patch"] == c["patch"], i + " 运行回执的补丁或原包 " + b[:8])
        if l["evidence"] == "compat_inline":
            k, se = l["compat"], l["compat"]["standard_environment"]
            check("build" not in r and canon(r["config"]) == r["environment"] == k["environment"] and r["config"]["target"] == k["target"]
                  and r["config"]["rustflags"] == k["rustflags"] and r["config"]["miriflags"] == k["miriflags"] and r["metadata"]["code"] == k["metadata_code"], i + " 兼容配对运行 " + b[:8])
            q, qp = load(se["build"], i)
            check(q["status"] == "pass" and q["logs"]["build"]["code"] == 0 and q["source"]["patch"] == c["patch"], i + " 标准环境构建 " + b[:8])
            q, qp = load(se["patched_run"], i)
            check(q["binding"] == b and q["build"] == se["build"] and q["environment"] == STANDARD and status(q, qp)[0] == "pass", i + " 标准环境修订运行 " + b[:8])
            q, qp = load(se["original_run"], i)
            check(q["binding"] == b and q["environment"] == STANDARD and q["source"]["patch"] is None and status(q, qp)[0] == "build", i + " 标准环境原库被拒 " + b[:8])
            compat += 1
            continue
        check(r["build"] == l["build_receipt"], i + " 运行回执内嵌的构建键与索引不一致 " + b[:8])
        q, qp = load(l["build_receipt"], i)
        check(q["status"] == l["build_result"] and q["source"] == r["source"] and q["source"]["tree"] == l["build_tree"], i + " 构建回执 " + b[:8])
        if l["result"] == "build":
            check(q["status"] in ("reject", "compiler") and q["logs"]["build"]["code"] != 0, i + " 构建结论 " + b[:8])
        else:
            check(q["status"] == "pass" and q["logs"]["build"]["code"] == 0, i + " 构建结论 " + b[:8])
        check(sorted(q["codes"]) == sorted(l["build_codes"]), i + " 构建错误码 " + b[:8])
        chains += 1
    for v in T["formal"].values():
        if v["stage"] == "P5.95":
            continue
        i = v["a_id"]
        for h in v.get("link_history", []):
            q, qp = load(h["build_receipt"], i)
            r, rp = load(h["run_receipt"], i)
            rev = T["rev_of"][(i, q["source"]["patch"])]
            check(r["build"] == h["build_receipt"] and r["source"] == q["source"] and q["status"] == h["build_result"] and q["codes"] == h["build_codes"]
                  and status(r, rp)[0] == h["result"] and str(r["result"]["code"]) == h["exit_code"] and r["environment"] == h["environment"]
                  and rev == h["revision"] != candidate(T, i)["revision"], i + " 历史记录")
            if i == Q:
                check(q["status"] == "pass" and h["result"] == "pass" and h["revision"] == PREV_REV, i + " 历史 " + PREV_REV + " 记录")
            elif i in formal and formal[i].get("reverified"):
                # The history of a question restored by an earlier stage is the pass of the revision that stage replaced.
                replaced = EARLIER[formal[i]["reverified"]["stage"]][1]
                check(q["status"] == "pass" and h["result"] == "pass" and h["revision"] == replaced, i + " 历史 " + replaced + " 记录")
            else:
                check(q["status"] == "reject" and h["result"] == "build", i + " 历史拒绝记录")
        for h in v.get("other_observations", []):
            r, rp = load(h["receipt"], v["a_id"])
            check(status(r, rp)[0] == h["result"] == "environment" and r["environment"] == h["environment"] == STANDARD, v["a_id"] + " 环境错误记录")
    for c in T["controls"]:
        i, cd = c["a_id"], candidate(T, c["a_id"])
        r, p = load(c["primary"], i)
        check(r["patch"] == c["patch"] == cd["patch"] and r["source_tree"] == c["source_tree"] == cd["tree"] and r["native"] == c["native"] == "match" and r["miri"] == c["miri"]
              and all(r["logs"][k]["code"] == 0 for k in ("metadata", "check", "run")) and r["logs"]["run"]["stdout"] == r["expected"] and all(t["ok"] for t in r.get("types", [])), i + " 普通回归输出 " + c["series"])
        if c["miri"] == "match":
            out = p.with_name("miri.stdout").read_bytes()
            if hashlib.sha256(out[:113]).hexdigest() == BANNER:
                out = out[113:]
            check(hashlib.sha256(out).hexdigest() == r["expected"] == r["logs"]["miri"]["canonical"], i + " 普通回归 Miri 输出 " + c["series"])
        for h in c["history"]:
            r, p = load(h["receipt"], i)
            check(r["patch"] == h["patch"] and T["rev_of"][(i, r["patch"])] == h["revision"] and index[h["receipt"]]["revision"] == h["revision"], i + " 历史对照的修订标注")
            if h["role"] == "superseded_primary":
                check(r["patch"] != cd["patch"] and h["native"] == "match" and h["miri"] == "match", i + " 历史主对照应为另一修订")
    # Supplementary client runs: this stage's runs, and those of the earlier revision stages, read back the same way.
    runs = [(STAGE, x) for x in T["supp"].values()] + T["prev_supp"]
    for st, x in runs:
        i, bin_name = x["a_id"], x.get("bin") or x["client_file"].rsplit("/", 1)[-1][:-3]
        r, p = load(x["receipt"], i)
        out, err = p.with_name("observed.stdout").read_bytes(), p.with_name("observed.stderr").read_bytes()
        check(r["stage"] == st and r["slot"] == x["slot"] and r["profile"] == x["profile"] and r["series"] == x["series"] and r["engine"] == x["engine"] and r.get("features", "") == x.get("features", "")
              and r["client_file"].endswith("/" + bin_name + ".rs") and r["environment"] == x["environment"] == STANDARD and (r["source"]["patch"] or "") == x["patch"]
              and r["source"]["tree"] == x["tree"], i + " 补充程序回执身份")
        check(r["result"]["status"] == x["status"] and r["result"]["code"] == x["code"] and r["result"]["stdout"] == x["stdout"] and r["result"]["stderr"] == x["stderr"], i + " 补充程序回执结论")
        check(sum(1 for line in out.splitlines() if line.startswith(b"ok ")) == x["ok_lines"] and sum(1 for line in out.splitlines() if line.startswith(b"FAIL")) == x["fail_lines"], i + " 补充程序输出计数")
        selected = REV if i == Q else formal[i]["candidate"]["revision"]
        crate = T["cases108"][i]["package"].replace("_", "-")
        check((crate + "/" + r["features"]) in " ".join(r["command"]) if r.get("features") else "--features" not in " ".join(r["command"]), i + " 补充程序命令行特性")
        if x["revision"] == selected:
            if x["status"] == "pass":
                check(x["code"] == 0 and out.rstrip().endswith(b"pass") and not re.search(rb"(?m)^error[:\[]", err) and b"panicked at" not in err, i + " 补充程序 " + selected + " 输出")
            else:
                check(x["status"] == "environment" and x["code"] == 1 and b"unsupported operation" in err and not out.strip(), i + " 补充程序环境受限输出")
        else:
            # A contrast run: the replaced revision fails a check, or Miri stops the original library.
            check(x["status"] in ("fail", "review", "panic", "diagnostic") and x["code"] in (1, 101) and (UB in err or b"panicked at" in err or b"FAIL" in out)
                  and (x["status"] != "diagnostic" or not out.strip()), i + " 补充程序对照输出")
    return dict(receipts=len(loaded), streams=len(streams), chains=chains, originals=originals, compat=compat, supplementary=len(runs))


def verify(stage, repo, controlled=None):
    stage, repo = Path(stage).resolve(), Path(repo).resolve()
    check_manifest(stage)
    T = load(stage, stage.parent.parent)
    report = check_tables(T, stage, repo)
    report.update(formal=len(T["formal"]), freeze=T["summary"]["recommended_freeze"]["cases"])
    if controlled:
        report["controlled"] = check_controlled(controlled, T, stage)
    return report


def edit_jsonl(p, fn):
    rows = keyed(read(p), "binding" if p.name == "links.jsonl" else "a_id")
    fn(rows)
    write_jsonl(p, rows.values())


def edit_summary(d, fn):
    s = json.loads((d / "summary.json").read_text(encoding="utf-8"))
    fn(s)
    (d / "summary.json").write_text(json.dumps(s, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def reseal(stage):
    """Recompute the manifest of a faulted copy so that the table checks, not the manifest, have to reject it."""
    lines = []
    for line in (stage / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        h, relative = line.split("  ", 1)
        lines.append("%s  %s" % (h if relative.startswith("..") else digest(stage / relative), relative))
    (stage / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def run(stage, repo):
    out = subprocess.run([sys.executable, "-I", "-B", str(stage / "verify.py"), "--dir", str(stage), "--repo", str(repo)], capture_output=True, text=True)
    return out.stdout + out.stderr, out.returncode


def self_test():
    """Copy the stage directory and its frozen inputs to an empty directory, then require every fault to be rejected."""
    repo, ex = HERE.parents[3], HERE.parent.parent
    tmp = Path(tempfile.mkdtemp(prefix="miragent-" + STAGE.lower() + "-"))
    try:
        links = read(HERE / "links.jsonl")
        changes = read(HERE / "changes.jsonl")
        first = next(x for x in changes if x["kind"] == "build_link")
        old_build = first["was"]
        debug = next(x["binding"] for x in links if x["a_id"] == REVISED_Q)
        stale_run = next(x["was"] for x in read(HERE / "changes.jsonl") if x["kind"] == "run_link")

        def cross(d):
            # The new run receipt is re-attached to the replaced revision's build, in both the formal table and the link table.
            edit_jsonl(d / "formal.jsonl", lambda rows: rows[REVISED_Q]["configurations"][0].__setitem__("build_receipt", old_build))
            edit_jsonl(d / "links.jsonl", lambda rows: rows[debug].__setitem__("build_receipt", old_build))

        def duplicate(d):
            rows = read(d / "links.jsonl")
            write_jsonl(d / "links.jsonl", rows + [rows[-1]])

        def missing(d):
            write_jsonl(d / "links.jsonl", [x for x in read(d / "links.jsonl") if x["a_id"] != "A-090"])

        def path(d):
            # The patch path no longer resolves from the repository root, in both the formal table and the candidate index.
            edit_jsonl(d / "formal.jsonl", lambda rows: rows[REVISED_Q]["candidate"].__setitem__("patch_file", "maintainer/%s-%s.patch" % (REVISED_Q, REV)))
            edit_jsonl(d / "candidates.jsonl", lambda rows: rows[REVISED_Q].__setitem__("patch_file", "maintainer/%s-%s.patch" % (REVISED_Q, REV)))

        def stale(d):
            # The link table cites the run receipt of the replaced revision instead of the new one.
            edit_jsonl(d / "links.jsonl", lambda rows: rows[debug].__setitem__("run_receipt", stale_run))

        def undeclared(d):
            edit_jsonl(d / "formal.jsonl", lambda rows: rows["A-001"].__setitem__("review_note", rows["A-001"]["review_note"] + "（改写）"))

        def revision(d):
            rows = read(d / "receipts.jsonl")
            next(x for x in rows if x["receipt"] == first["now"])["revision"] = PREV_REV
            write_jsonl(d / "receipts.jsonl", rows)

        def role(d):
            # The replaced revision's build receipt claims to still be the primary build proof, without a declared change.
            rows = read(d / "receipts.jsonl")
            next(x for x in rows if x["receipt"] == old_build)["roles"] = ["primary"]
            write_jsonl(d / "receipts.jsonl", rows)

        def supp(d):
            # A contrast run of the replaced revision is rewritten as a pass.
            rows = read(d / "supplementary.jsonl")
            r = next(x for x in rows if x["revision"] == PREV_REV)
            r.update(status="pass", code=0)
            write_jsonl(d / "supplementary.jsonl", rows)

        def tamper(d):
            with (d / "README.md").open("ab") as f:
                f.write(b" ")

        def drop(d):
            # One run disappears from the table: a contrast or environment run, or else the last run.
            rows = read(d / "supplementary.jsonl")
            k = next((n for n, x in enumerate(rows) if x["status"] != "pass"), len(rows) - 1)
            write_jsonl(d / "supplementary.jsonl", [x for n, x in enumerate(rows) if n != k])

        cases = [
            ("同题跨修订构建错配", cross, "跨修订构建引用"),
            ("重复绑定", duplicate, "重复键 binding"),
            ("漏配", missing, "漏配"),
            ("失效路径", path, "补丁路径必须从仓库根目录解析"),
            ("错误汇总", lambda d: edit_summary(d, lambda s: s["formal"].__setitem__("configurations", 255)), "统计"),
            ("沿用旧修订运行回执", stale, "发布记录与链接表不一致"),
            ("未声明的变化", undeclared, "正式记录相对前阶段发生变化"),
            ("索引修订错误", revision, "修订"),
            ("回执用途改动未声明", role, PREV_REV + " 记录不一致"),
            ("补充程序对照结果改写", supp, "补充程序运行集合或结论"),
            ("冻结数量错误", lambda d: edit_summary(d, lambda s: s["recommended_freeze"].__setitem__("cases", 87)), "统计"),
            ("文件改动未重新封存", tamper, "文件摘要"),
            ("补充程序配置缺失", drop, "补充程序记录与补充表不一致"),
        ]
        results, clean = [], None
        for n, case in enumerate([None] + cases):
            work = tmp / ("copy-%d" % n) / "regression_review" / STAGE
            work.parent.mkdir(parents=True)
            shutil.copytree(HERE, work, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
            for f in frozen_files(ex):
                target = work.parent.parent / f.relative_to(ex)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(f, target)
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
        return clean and all(results)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--controlled", type=Path, help="可选，只读核对受控端的回执、输出文件、修订与结论")
    p.add_argument("--self-test", action="store_true", help="在隔离副本上模拟十三类错误并要求全部被拒绝")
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
    s = "范围 110 题、102 组、166 个目标、315 项配置；正式 %d 题（84 组、132 个目标、256 项配置：223 项沿用 P5.95 历史记录，31 项有受控运行回执，2 项为 A-008 兼容配对的内嵌记录）；待办 20 题（34 个目标、59 项配置）；建议冻结 %d 题。" % (r["formal"], r["freeze"])
    s += "逐绑定链接 %d 条，回执索引 %d 份，普通对照 %d 项，变更 %d 项，补充程序运行 %d 次。" % (r["links"], r["receipts"], r["controls"], r["changes"], r["supplementary"])
    if "controlled" in r:
        c = r["controlled"]
        s += "已读取 %d 份受控回执并核对 %d 份输出文件：%d 条运行与构建链、%d 份配对原版诊断、%d 项兼容配对、%d 项普通对照、%d 次补充程序运行。未重新运行原题。" % (
            c["receipts"], c["streams"], c["chains"], c["originals"], c["compat"], r["controls"], c["supplementary"])
    else:
        s += "仅公开索引比对，未读取受控回执。"
    print("核对通过。" + s)
    return 0


if __name__ == "__main__":
    sys.exit(main())
