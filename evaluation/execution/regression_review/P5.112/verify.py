"""Read-only checks for the P5.112 tables: corrected evidence links, receipt index and statistics.

Every count is recomputed from the per-binding link table. Each run receipt of an admitted or pending
configuration is tied to its build receipt and to the public stage table that published it, so a build
of another revision, a duplicated or missing binding, a path that does not resolve from the repository
root, an undeclared change or a wrong total is rejected. With --controlled the cited receipts are read
back and their output digests, revisions, sources and outcomes are verified. --self-test applies such
faults to an isolated copy and requires each to be rejected. No test program is built or run here.

    python3 -I -B evaluation/execution/regression_review/P5.112/verify.py
    python3 -I -B evaluation/execution/regression_review/P5.112/verify.py --controlled ../Miragent-A120-private
    python3 -I -B evaluation/execution/regression_review/P5.112/verify.py --self-test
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
DIGEST = re.compile(r"[a-f0-9]{64}")
PREFIX = "evaluation/execution/regression_review/"
STANDARD = "11df0b3cf59f49c7fca20ab136bbd760a4e5ce257a9ec3d823bd7ec0cfa5edda"
# Miri writes a fixed 113-byte banner before some outputs; the digest of that prefix is compared
# with the same rule as P5.111-review/evidence/review.py.
BANNER = "395a924e2d900bc7b0b6d6c8d6f5f4b1f4aea01f2f6c01269e0df95092b6c901"
REVISED = ("A-065", "A-090")
DEFERRED = {"A-029", "A-033", "A-036"}
SERIES = ("dev", "release")
OWN = ("README.md", "candidates.jsonl", "changes.jsonl", "changes.zh.csv", "conflicts.jsonl", "conflicts.zh.json", "controls.jsonl", "formal.jsonl",
       "ledger.zh.csv", "links.jsonl", "pending.jsonl", "receipts.jsonl", "requirements.csv", "summary.json", "verify.py")
FROZEN = ("regression_review/P5.108/cases.jsonl", "regression_review/P5.108/requirements.csv", "regression_review/P5.108/receipts.jsonl",
          "regression_review/P5.108/candidates.jsonl", "feasibility/P5.95/cases.jsonl", "feasibility/P5.95/admitted.jsonl", "repair/P5.88/suite.json",
          "reference_fixes/P5.101/checks.jsonl", "regression_review/P5.105/configurations.csv", "regression_review/P5.106/paired.csv",
          "regression_review/P5.107/configurations.csv", "regression_review/P5.107/revisions.jsonl", "regression_review/P5.109/formal.jsonl",
          "regression_review/P5.109/receipts.jsonl", "regression_review/P5.110/formal.jsonl", "regression_review/P5.110/receipts.jsonl",
          "regression_review/P5.110/candidates.jsonl", "regression_review/P5.110/admitted.jsonl", "regression_review/P5.111/formal.jsonl",
          "regression_review/P5.111/pending.jsonl", "regression_review/P5.111/receipts.jsonl", "regression_review/P5.111/candidates.jsonl",
          "regression_review/P5.111/conflicts.jsonl", "regression_review/P5.111/conflicts.zh.json", "regression_review/P5.111/requirements.csv",
          "regression_review/P5.111-review/evidence/fix-links-7.csv", "regression_review/P5.111-review/evidence/controls-68.csv")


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
    for stage in ("P5.108", "P5.110"):
        files += sorted(p for p in (ex / "regression_review" / stage / "maintainer").iterdir() if p.suffix in (".patch", ".json"))
    return files


def frozen_files(ex):
    return [ex / f for f in FROZEN] + maintainer_files(ex)


def load(stage, ex):
    """Parse the stage tables and the frozen public inputs they are checked against."""
    rr = ex / "regression_review"
    T = dict(
        formal=keyed(read(stage / "formal.jsonl")), pending=keyed(read(stage / "pending.jsonl")), links=keyed(read(stage / "links.jsonl"), "binding"),
        controls=read(stage / "controls.jsonl"), receipts=keyed(read(stage / "receipts.jsonl"), "receipt"), changes=read(stage / "changes.jsonl"),
        candidates=keyed(read(stage / "candidates.jsonl")), conflicts=keyed(read(stage / "conflicts.jsonl")),
        conf_text=json.loads((stage / "conflicts.zh.json").read_text(encoding="utf-8")), requirements=keyed(read(stage / "requirements.csv"), "binding"),
        summary=json.loads((stage / "summary.json").read_text(encoding="utf-8")), ledger=keyed(read(stage / "ledger.zh.csv"), "编号"),
        cases108=keyed(read(rr / "P5.108/cases.jsonl")), base95=keyed(read(ex / "feasibility/P5.95/cases.jsonl")),
        formal95=keyed(read(ex / "feasibility/P5.95/admitted.jsonl")), suite=keyed(json.loads((ex / "repair/P5.88/suite.json").read_text())["tasks"]),
        checks=keyed(read(ex / "reference_fixes/P5.101/checks.jsonl")), first=keyed(read(rr / "P5.105/configurations.csv"), "binding"),
        paired=keyed(read(rr / "P5.106/paired.csv"), "binding"), revised=keyed(read(rr / "P5.107/configurations.csv"), "binding"),
        revmeta=keyed(read(rr / "P5.107/revisions.jsonl")), f110=keyed(read(rr / "P5.110/formal.jsonl")), r110=keyed(read(rr / "P5.110/receipts.jsonl"), "receipt"),
        cand110=read(rr / "P5.110/candidates.jsonl"), f111=keyed(read(rr / "P5.111/formal.jsonl")), p111=keyed(read(rr / "P5.111/pending.jsonl")),
        c111=keyed(read(rr / "P5.111/conflicts.jsonl")), cand111=keyed(read(rr / "P5.111/candidates.jsonl")), r111=keyed(read(rr / "P5.111/receipts.jsonl"), "receipt"),
        fix7=keyed(read(rr / "P5.111-review/evidence/fix-links-7.csv"), "binding"),
    )
    T["ctrl68"] = {(r["a_id"], r["profile"]): r for r in read(rr / "P5.111-review/evidence/controls-68.csv")}
    # Revision of every maintainer patch digest that can appear in a receipt.
    rev = {(i, T["checks"][i]["patch"]): "r0" for i in T["checks"]}
    rev.update({(i, c["candidate"]["patch"]): c["candidate"]["revision"] for i, c in T["cases108"].items() if c["candidate"]})
    rev.update({(i, v["patch"]): v["revision"] for i, v in T["revmeta"].items()})
    rev.update({(v["a_id"], v["patch"]): v["revision"] for v in T["cand110"]})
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
    if x["kind"] in ("build_link", "ordinary_link", "history_label"):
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
    req, suite, cases, f111 = T["requirements"], T["suite"], T["cases108"], T["f111"]
    # Scope and partition: the original 110 identifiers, split into formal and pending.
    check(set(formal) | set(pending) == set(cases) == set(suite) == set(T["base95"]) == set(T["ledger"]) and not set(formal) & set(pending) and len(cases) == 110, "110 题范围")
    check(set(formal) == set(f111) and set(pending) == set(T["p111"]), "与 P5.111 的题集不一致")
    base = {i for i, v in formal.items() if v["stage"] == "P5.95"}
    check(base == set(T["formal95"]) and all(formal[i] == dict(T["formal95"][i], stage="P5.95") for i in base), "P5.95 基线记录")
    check(Counter(formal[i]["stage"] for i in formal) == Counter({"P5.95": 76, "P5.109": 9, "P5.110": 5}), "准入阶段计数")
    p111dir = stage.parent / "P5.111"
    for name in ("requirements.csv", "conflicts.jsonl", "conflicts.zh.json"):
        check((stage / name).read_bytes() == (p111dir / name).read_bytes(), name + " 相对 P5.111 发生变化")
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
        check(all(l[k] == u[k] for k in ("client", "selector", "profile", "result", "revision", "environment", "old_evidence")), where + " 与配置表不一致")
        check(l["run_receipt"] == u["candidate_evidence"], where + " 运行回执与配置表不一致")
        check(l["status"] == u["status"] == ("baseline" if i in base else "admitted" if i in formal_ids else "pending"), where + " 状态")
        check(l["profile"] == g["slot"].split("/")[-1], where + " 配置名")
        check(all(DIGEST.fullmatch(l[k]) for k in ("client", "selector")) and all(l[k] == "" or DIGEST.fullmatch(l[k]) for k in ("old_evidence", "run_receipt", "build_receipt", "build_patch", "build_tree", "environment")), where + " 摘要格式")
        if i in base:
            check(l["evidence"] == "historical_record" and l["original_evidence"] == "p5.95_record" and l["result"] == "historical_pass" and l["origin"] == "P5.95"
                  and not l["run_receipt"] and not l["build_receipt"] and u["old_evidence"] == T["base95"][i]["evidence"], where + " 历史记录")
            continue
        check(l["revision"] == c["revision"] and l["build_patch"] == c["patch"], where + " 修订")
        check(l["evidence"] in ("controlled_receipt", "compat_inline") and l["origin"] in ("P5.105", "P5.106", "P5.107", "P5.110"), where + " 证据状态")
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
        else:
            check(i in T["f110"] and T["f110"][i]["stage"] == "P5.110" and any(x["a_id"] == i for x in T["cand110"]), where + " P5.110 范围")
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
            table = T["revised"][b]["build_receipt"] if l["origin"] == "P5.107" else T["first"][b]["build_receipt"] if l["origin"] in ("P5.105", "P5.106") else cfg110["build_receipt"]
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
    # Formal records: identical to P5.111 apart from the declared corrections.
    for i, v in formal.items():
        b = f111[i]
        if i in base:
            check(v == b, i + " 基线记录变化")
            continue
        c, a = candidate(T, i), copy.deepcopy(v)
        mine = [l for l in links.values() if l["a_id"] == i]
        old = b["candidate"]["patch_file"]
        check(a["candidate"]["patch_file"].startswith(PREFIX) and ".." not in a["candidate"]["patch_file"] and (repo / a["candidate"]["patch_file"]).is_file(), i + " 补丁路径必须从仓库根目录解析")
        check(digest(repo / a["candidate"]["patch_file"]) == c["patch"] == T["cand111"][i]["patch"] and digest(repo / a["candidate"]["spec_file"]) == a["candidate"]["spec"] == T["cand111"][i]["spec"], i + " 补丁或规格摘要")
        check(a["candidate"]["patch_file"] == T["candidates"][i]["patch_file"] and a["candidate"]["spec_file"] == T["candidates"][i]["spec_file"], i + " 正式表与候选索引路径不一致")
        if a["candidate"]["patch_file"] != old:
            actual.add(("patch_path", i, "formal|%s|%s" % (b["stage"], old)))
        later = a["review"]["status"] == "deferred"
        check((i in DEFERRED) == later and a["review"]["recommended_freeze"] == (not later), i + " 复核标记")
        if later:
            actual.add(("review_flag", i, ""))
        check([x["binding"] for x in a["configurations"]] == [l["binding"] for l in mine], i + " 正式配置集合")
        for x, l in zip(a["configurations"], mine):
            check(x["receipt"] == l["run_receipt"] and all(x[k] == l[k] for k in ("result", "exit_code", "build_receipt", "slot", "client", "selector", "profile")) and x["result"] == "pass" and x["exit_code"] == "0",
                  i + " 正式配置与链接表不一致 " + x["binding"][:8])
            y = next(q for q in b["configurations"] if q["binding"] == x["binding"])
            if x["build_receipt"] != y["build_receipt"]:
                actual.add(("build_link", i, x["binding"]))
            if x["build_receipt"] == "":
                check(x["build_evidence"] == "compat_inline" and x["embedded"]["environment"] == l["environment"] and x["standard_environment"] == l["compat"]["standard_environment"], i + " 兼容配置记录")
        check(a["original_evidence"] == {l["binding"]: l["old_evidence"] for l in mine}, i + " 原版证据映射")
        for key, names in (("link_history", ("build_receipt", "run_receipt")), ("other_observations", ("receipt",))):
            for h in a.get(key, []):
                check(all(h[n] in index for n in names), i + " 历史回执索引")
        check(a["ordinary"]["dev"] == ctrl_by[(i, "dev")]["primary"] and a["ordinary"]["release"] == ctrl_by[(i, "release")]["primary"], i + " 普通回执主记录")
        if i in REVISED:
            check(len(a.get("link_history", [])) == len(mine) and all(h["revision"] != c["revision"] and h["build_result"] == "reject" for h in a["link_history"]), i + " 历史拒绝记录")
            hist = a["ordinary"]["history"]
            check(len(hist) == 1 and hist[0]["dev"] == b["ordinary"]["dev"] and hist[0]["release"] == b["ordinary"]["release"] and hist[0]["revision"] != c["revision"], i + " 历史普通回执")
            a["ordinary"] = copy.deepcopy(b["ordinary"])
        else:
            check(a["ordinary"] == b["ordinary"], i + " 普通回执发生未声明的变化")
        for s in SERIES:
            if ctrl_by[(i, s)]["primary"] != b["ordinary"][s]:
                actual.add(("ordinary_link", i, s))
        for name in b["ordinary"].get("other_runs", {}):
            actual.add(("history_label", i, name))
        for x in a["configurations"]:
            x["build_receipt"] = next(q for q in b["configurations"] if q["binding"] == x["binding"])["build_receipt"]
            for k in ("build_evidence", "embedded", "standard_environment", "paired_original_receipt"):
                x.pop(k, None)
        a["candidate"]["patch_file"] = old
        a["candidate"].pop("spec_file", None)
        for k in ("review", "link_history", "other_observations"):
            a.pop(k, None)
        check(a == b, i + " 正式记录存在未声明的变化")
    for i, v in pending.items():
        check({k: x for k, x in v.items() if k not in ("patch_file", "spec_file")} == T["p111"][i] and v["revision"] == candidate(T, i)["revision"], i + " 待办记录存在未声明的变化")
        check(v["patch_file"] == T["candidates"][i]["patch_file"] and v["spec_file"] == T["candidates"][i]["spec_file"], i + " 待办补丁路径")
        actual.add(("patch_path", i, "pending|"))
    for i, v in T["candidates"].items():
        b = T["cand111"][i]
        home = "" if b["patch_file"].startswith("P5.") else T["f111"][i]["stage"] if i in f111 and f111[i]["stage"] != "P5.95" else "P5.108"
        check(v["patch_file"].startswith(PREFIX) and ".." not in v["patch_file"] and digest(repo / v["patch_file"]) == v["patch"] == b["patch"]
              and digest(repo / v["spec_file"]) == v["spec"] == b["spec"], i + " 候选补丁路径或摘要")
        check(v == dict(b, patch_file=v["patch_file"], spec_file=v["spec_file"]), i + " 候选索引存在未声明的变化")
        actual.add(("patch_path", i, "candidates|%s|%s" % (home or "regression_review", b["patch_file"])))
    # Receipt index: complete for every cited digest and labelled with the revision it belongs to.
    cited = set()
    for l in links.values():
        cited |= {l["run_receipt"], l["build_receipt"], l.get("paired_original_receipt", "")} - {""}
        if l["evidence"] == "compat_inline":
            s = l["compat"]["standard_environment"]
            cited |= {s["build"], s["patched_run"], s["original_run"], l["compat"]["paired_original"]}
    for v in formal.values():
        if v["stage"] != "P5.95":
            o = v["ordinary"]
            cited |= {o["dev"], o["release"]} | set(o.get("other_runs", {}).values())
            for h in o.get("history", []):  # the superseded P5.109–P5.111 control block, kept verbatim
                cited |= {h["dev"], h["release"]} | set(h.get("other_runs", {}).values())
            cited |= {h[n] for h in v.get("link_history", []) for n in ("build_receipt", "run_receipt")} | {h["receipt"] for h in v.get("other_observations", [])}
    for c in T["controls"]:
        cited.add(c["primary"])
        cited |= {h["receipt"] for h in c["history"]}
    for rec in T["conflicts"].values():
        for e in rec["evidence"]:
            cited |= {e["build_receipt"], e.get("receipt", e["build_receipt"]), e.get("original_receipt", "")} - {""}
        cited |= set(rec["ordinary"].values())
    check(cited <= set(index) and set(T["r111"]) <= set(index), "回执索引不完整：" + ",".join(sorted(cited - set(index))[:3]))
    check(len(T["controls"]) == 68 and set(ctrl_by) == {(i, s) for i in T["cand111"] for s in SERIES}, "普通对照表范围")
    for (i, s), c in ctrl_by.items():
        cd = candidate(T, i)
        # Every control matches natively; A-093 alone has no Miri run under the standard toolchain (only its r1 legacy record does).
        check(c["revision"] == cd["revision"] and c["patch"] == cd["patch"] and c["source_tree"] == cd["tree"] and c["native"] == "match"
              and (c["miri"] == "match" or (i == "A-093" and c["miri"] == "not_run" and i in pending_ids)), i + " 主对照修订 " + s)
        check(index[c["primary"]]["kind"] == "ordinary" and index[c["primary"]]["revision"] == cd["revision"] and "primary" in index[c["primary"]]["roles"], i + " 主对照索引 " + s)
        r = T["ctrl68"][(i, s)]
        published = f111[i]["ordinary"][s] if i in formal_ids else T["c111"][i]["ordinary"][s]
        check(r["selected"] == c["primary"] and r["published"] == c["published_p5111"] == published, i + " 与独立复核的对照表不一致 " + s)
        for h in c["history"]:
            check(index[h["receipt"]]["kind"] == "ordinary" and index[h["receipt"]]["revision"] == h["revision"], i + " 历史对照索引 " + s)
            if h["role"] == "superseded_primary":
                check(h["revision"] != cd["revision"] and h["patch"] != cd["patch"], i + " 历史主对照应为另一修订 " + s)
    for h, z in index.items():
        check(z["kind"] in ("build", "run", "original", "ordinary") and z["roles"] and z["revision"] in ("original", "r0", "r1", "r2"), "回执索引字段 " + h[:8])
        if "primary" in z["roles"]:
            check(z["revision"] == candidate(T, z["a_id"])["revision"], "主记录回执的修订与候选不一致 " + h[:8])
    for h in set(index) - set(T["r111"]):
        actual.add(("index_addition", index[h]["a_id"], h))
    # Change list: exactly the differences above, and each entry true.
    declared = {}
    for x in T["changes"]:
        k = change_key(x)
        check(k not in declared, "变更清单重复 " + str(k))
        declared[k] = x
    check(set(declared) == actual, "变更清单与实际差异不一致：" + ",".join(sorted("%s:%s:%s" % k for k in set(declared) ^ actual)[:4]))
    for (kind, i, key), x in declared.items():
        if kind == "build_link":
            l, y = links[x["binding"]], next(q for q in f111[i]["configurations"] if q["binding"] == x["binding"])
            check(key == x["binding"] == y["binding"] and y["build_receipt"] == x["was"] and x["now"] == l["build_receipt"] and x["run_receipt"] == l["run_receipt"], i + " 构建引用变更不实")
        elif kind == "ordinary_link":
            check(key == x["series"] and f111[i]["ordinary"][x["series"]] == x["was"] and ctrl_by[(i, x["series"])]["primary"] == x["now"], i + " 普通回执变更不实")
        elif kind == "history_label":
            check(key == x["series"] and x["now"] == x["was"] and any(h["receipt"] == x["now"] and h["name"] == key and h["revision"] for h in ctrl_by[(i, "dev")]["history"]), i + " 历史标注不实")
        elif kind == "patch_path":
            check(x["now"] == T["candidates"][i]["patch_file"], i + " 补丁路径变更不实")
        elif kind == "review_flag":
            check(formal[i]["review"]["status"] == x["now"] == "deferred", i + " 复核标记变更不实")
        elif kind == "index_addition":
            check(key == x["now"] and x["was"] == "" and key in index and key not in T["r111"], i + " 索引补录不实")
        else:
            raise ValueError("未知变更类型 " + kind)
    # Statistics recomputed from the link table.
    S = T["summary"]
    check(S["scope"] == stats(T, set(cases)), "统计：范围")
    check(S["scope"]["cases"] == 110 and S["scope"]["groups"] == 102 and S["scope"]["goals"] == 166 and S["scope"]["configurations"] == 315, "统计：原始基准应为 110 题、102 组、166 个目标、315 项配置")
    check(S["formal"] == stats(T, formal_ids) and S["pending"] == stats(T, pending_ids), "统计：正式或待办")
    check(S["formal_by_stage"] == dict(Counter(formal[i]["stage"] for i in formal_ids)) and S["pending_by_conflict_category"] == dict(Counter(pending[i]["conflict_category"] for i in pending_ids)), "统计：分项")
    check(S["shared_groups"] == sorted({suite[i]["group"] for i in formal_ids} & {suite[i]["group"] for i in pending_ids}), "统计：跨正式与待办的隔离组")
    frozen_ids = formal_ids - DEFERRED
    expected = dict(stats(T, frozen_ids), deferred=sorted(DEFERRED), baseline_cases=len(base), baseline_independent_ordinary_passed=sum(1 for i in base if cases[i]["recommended"]),
                    baseline_review_flags=sorted(i for i in base if not cases[i]["recommended"]))
    check(S["recommended_freeze"] == expected and len(frozen_ids) == 87, "统计：建议冻结")
    check(S["evidence"] == dict(formal=dict(Counter(l["evidence"] for l in links.values() if l["a_id"] in formal_ids)),
                                pending=dict(Counter(l["evidence"] for l in links.values() if l["a_id"] in pending_ids)),
                                original=dict(Counter(l["original_evidence"] for l in links.values()))), "统计：证据状态")
    builds = [x for x in T["changes"] if x["kind"] == "build_link"]
    check(S["corrections"] == dict(build_links=sum(1 for x in builds if x["now"]), compat_links=sum(1 for x in builds if not x["now"]),
                                   ordinary_links=sum(1 for x in T["changes"] if x["kind"] == "ordinary_link"), questions=list(REVISED),
                                   distinct_builds=sorted({x["now"] for x in builds if x["now"]}))
          and S["corrections"]["build_links"] == 7 and len(S["corrections"]["distinct_builds"]) == 4, "统计：纠正项")
    check(S["receipt_index"] == dict(total=len(index), by_kind=dict(Counter(z["kind"] for z in index.values())), added=len(set(index) - set(T["r111"]))), "统计：回执索引")
    check(S["environment"] == STANDARD and S["previous"] == {"formal_cases": 90, "pending_cases": 20}, "统计：环境或前值")
    # Ledger rows agree with the records.
    for i, row in T["ledger"].items():
        mine = [l for l in links.values() if l["a_id"] == i]
        check(int(row["目标数"]) == len({(l["client"], l["selector"]) for l in mine}) and int(row["配置数"]) == len(mine)
              and int(row["配置通过"]) == sum(l["result"] in ("pass", "historical_pass") for l in mine)
              and row["构建回执"] == ";".join(sorted({l["build_receipt"] for l in mine if l["build_receipt"]})), i + " 台账计数")
        if i in base:
            check(row["状态"] == "正式基线" and row["准入阶段"] == "P5.95" and not row["候选证据"], i + " 台账基线")
        elif i in formal_ids:
            v, later = formal[i], formal[i]["review"]["status"] == "deferred"
            check(row["状态"] == ("正式准入（参考实现复核中）" if later else "正式准入") and row["准入阶段"] == v["stage"] and row["选用修订"] == v["candidate"]["revision"]
                  and row["候选证据"] == ";".join(l["run_receipt"] for l in mine) and row["建议冻结"] == ("暂缓" if later else "是"), i + " 台账正式")
        else:
            check(row["状态"] == "待办（接口契约冲突）" and not row["候选证据"] and row["建议冻结"] == "不适用", i + " 台账待办")
    check(Counter(r["建议冻结"] for r in T["ledger"].values())["暂缓"] == 3, "台账暂缓数量")
    return dict(links=len(links), receipts=len(index), controls=len(T["controls"]), changes=len(T["changes"]))


def check_controlled(root, T):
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
            logs = r["logs"] if "logs" in r else {"meta": r["metadata"], "observed": r["result"]}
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
        if "patch" in r and "source_tree" in r:
            return "ordinary", r["patch"]
        raise ValueError("未知回执结构 " + r["a_id"])

    index, links = T["receipts"], T["links"]
    for h, z in index.items():
        r, p = load(h, z["a_id"])
        kind, patch = shape(r)
        rev = "original" if patch is None else T["rev_of"][(z["a_id"], patch)]
        check(z["kind"] == kind and z["revision"] == rev, "回执索引的类别或修订与受控回执不一致 " + h[:12])
    chains = originals = compat = 0
    for b, l in links.items():
        if l["evidence"] == "historical_record":
            continue
        i, c = l["a_id"], candidate(T, l["a_id"])
        if l["original_evidence"] == "p5.106_paired_receipt":
            r, p = load(l["old_evidence"], i)
            s, err = status(r, p)
            check(r["binding"] == b and s == "diagnostic" and r["result"]["code"] == 1 and r["source"]["tree"] == T["suite"][i]["old"] and b"error: Undefined Behavior" in err, i + " 配对原版诊断 " + b[:8])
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
        for h in v.get("link_history", []):
            q, qp = load(h["build_receipt"], v["a_id"])
            r, rp = load(h["run_receipt"], v["a_id"])
            check(q["status"] == h["build_result"] == "reject" and q["codes"] == h["build_codes"] and r["build"] == h["build_receipt"] and r["source"] == q["source"]
                  and status(r, rp)[0] == h["result"] == "build" and T["rev_of"][(v["a_id"], q["source"]["patch"])] == h["revision"] != candidate(T, v["a_id"])["revision"], v["a_id"] + " 历史拒绝记录")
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
    return dict(receipts=len(loaded), streams=len(streams), chains=chains, originals=originals, compat=compat)


def verify(stage, repo, controlled=None):
    stage, repo = Path(stage).resolve(), Path(repo).resolve()
    check_manifest(stage)
    T = load(stage, stage.parent.parent)
    report = check_tables(T, stage, repo)
    report.update(formal=len(T["formal"]), freeze=T["summary"]["recommended_freeze"]["cases"])
    if controlled:
        report["controlled"] = check_controlled(controlled, T)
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
    tmp = Path(tempfile.mkdtemp(prefix="miragent-p5112-"))
    try:
        links = read(HERE / "links.jsonl")
        first = next(x for x in read(HERE / "changes.jsonl") if x["kind"] == "build_link" and x["a_id"] == "A-065")
        old_build, new_build = first["was"], first["now"]
        debug = next(x["binding"] for x in links if x["a_id"] == "A-065" and x["slot"].endswith("01/debug"))
        release = next(x["binding"] for x in links if x["a_id"] == "A-065" and x["slot"].endswith("01/release"))

        def cross(d):
            # The r1 run receipt is re-attached to the rejected r0 build, in both the formal table and the link table.
            edit_jsonl(d / "formal.jsonl", lambda rows: rows["A-065"]["configurations"][0].__setitem__("build_receipt", old_build))
            edit_jsonl(d / "links.jsonl", lambda rows: rows[debug].__setitem__("build_receipt", old_build))

        def duplicate(d):
            rows = read(d / "links.jsonl")
            write_jsonl(d / "links.jsonl", rows + [rows[-1]])

        def missing(d):
            write_jsonl(d / "links.jsonl", [x for x in read(d / "links.jsonl") if x["a_id"] != "A-090"])

        def path(d):
            edit_jsonl(d / "formal.jsonl", lambda rows: rows["A-029"]["candidate"].__setitem__("patch_file", "maintainer/A-029-r1.patch"))

        def swap(d):
            def go(rows):
                rows[debug]["run_receipt"], rows[release]["run_receipt"] = rows[release]["run_receipt"], rows[debug]["run_receipt"]
            edit_jsonl(d / "links.jsonl", go)

        def undeclared(d):
            edit_jsonl(d / "formal.jsonl", lambda rows: rows["A-001"].__setitem__("review_note", rows["A-001"]["review_note"] + "（改写）"))

        def revision(d):
            rows = read(d / "receipts.jsonl")
            next(x for x in rows if x["receipt"] == new_build)["revision"] = "r0"
            write_jsonl(d / "receipts.jsonl", rows)

        def tamper(d):
            with (d / "README.md").open("ab") as f:
                f.write(b" ")

        cases = [
            ("同题跨修订构建错配", cross, "跨修订构建引用"),
            ("重复绑定", duplicate, "重复键 binding"),
            ("漏配", missing, "漏配"),
            ("失效路径", path, "补丁路径"),
            ("错误汇总", lambda d: edit_summary(d, lambda s: s["formal"].__setitem__("configurations", 255)), "统计"),
            ("运行回执互换", swap, "运行回执"),
            ("未声明的变化", undeclared, "未声明的变化"),
            ("索引修订错误", revision, "修订"),
            ("证据状态计数错误", lambda d: edit_summary(d, lambda s: s["evidence"]["original"].__setitem__("p5.106_paired_receipt", 8)), "统计"),
            ("文件改动未重新封存", tamper, "文件摘要"),
        ]
        results, clean = [], None
        for n, case in enumerate([None] + cases):
            work = tmp / ("copy-%d" % n) / "regression_review/P5.112"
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
    p.add_argument("--self-test", action="store_true", help="在隔离副本上模拟十类错误并要求全部被拒绝")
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
    s += "逐绑定链接 %d 条，回执索引 %d 份，普通对照 %d 项，变更 %d 项，跨修订构建引用 0 项。" % (r["links"], r["receipts"], r["controls"], r["changes"])
    if "controlled" in r:
        c = r["controlled"]
        s += "已读取 %d 份受控回执并核对 %d 份输出文件：%d 条运行与构建链、%d 份配对原版诊断、%d 项兼容配对、%d 项普通对照。未重新运行原题。" % (
            c["receipts"], c["streams"], c["chains"], c["originals"], c["compat"], r["controls"])
    else:
        s += "仅公开索引比对，未读取受控回执。"
    print("核对通过。" + s)
    return 0


if __name__ == "__main__":
    sys.exit(main())
