"""Read-only P5 cross-check of recorded positive controls. Runs no clients."""
import argparse
import csv
import hashlib
import io
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

try:
    import tomllib
except ImportError:
    import tomli as tomllib

HERE = Path(__file__).resolve().parent
E = HERE.parents[2]
BASE = E / "results/macos-arm64"
P1 = E / "execution/p1"
P3 = E / "execution/p3/controls"
P4 = E / "execution/p4"
ADJ = E / "adjudication"
INPUTS = E.parent / "Miragent-A120"
ADAPT = {"A-005": "renamed", "A-036": "keyed"}
SIDES = {"old": ("version", "source_sha256"), "reference": ("reference_endpoint", "reference_sha256")}
PLATFORM = "aarch64-apple-darwin"
# Pin pre-existing snapshots, including fields which cannot be regenerated from redacted logs.
PINS = {
    E/"data/endpoints.csv": "3a176ec829a8d0058382536123f491536f3ce87cc88691cbad47545b685ede33",
    E/"data/recovered/reference-archives.csv": "3c0bf6b7101b071f909eec35a4f2254906f3b0cd95f3375cd3f3de31d68990af",
    INPUTS/"SHA256SUMS": "a5188dba1b27c06817f5271f63263ba5db6187476fc773579e1e3f0afe219c4e",
    ADJ/"controls.csv": "1ac420e139077a5188b651b302c8008f7a1439c886062bae0e48c9fc79d0c461",
    BASE/"controls.jsonl": "beeebeff5fa5c200b1efa0e4fb9cd4c965a29ef6121f0b4affacf91f42b46d47",
    BASE/"extra-controls.jsonl": "3a6443d5a270210e73e1a428c7e726e03623d8b9c4c345ecb054060cd7ff9257",
    BASE/"reference-controls.jsonl": "14f3ceda8c2b59c028bcbc9fde1755df5c5eeb4478eba605dd6c81d855c342e8",
    P1/"public.json": "27855fffce573af3e345f8525243d8989a0452ad0b58b9fc72b25868ae44b6d4",
    P3/"receipts.jsonl": "db9f2760c600f56568431d4cdf833966b59f8b20b668a40f53a16de51ea89f71",
    P3/"locks.json": "d71256fadac0a7f2771320664e373e24ec1428221611dc5a6f0c6114b1ea753a",
    P4/"controls/receipts.json": "6118205380e32fc3db2bff4fa91fadfb69941534e38f84aebf0b749d70dfcc30",
    P4/"controls/held.json": "642318075d4c31461aeef62356c3539b3b8ec60da037200ae85b8e6584135984",
}


def need(ok, why):
    if not ok:
        raise ValueError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    if path.suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    if path.suffix == ".jsonl":
        return [json.loads(r) for r in path.read_bytes().splitlines()]
    return json.loads(path.read_bytes())


def keyed(rows, *keys):
    keys = keys or ("a_id",)
    out = {}
    for r in rows:
        k = r[keys[0]] if len(keys) == 1 else tuple(r[x] for x in keys)
        need(k not in out, "duplicate record")
        out[k] = r
    return out


def success(code):
    return type(code) is int and code == 0


def baseline_state(r):
    phases = r["metadata_exit_code"], r["check_exit_code"], r["exit_code"]
    if phases == (101, None, None) and r["matched"] is False and r["stdout"] is None:
        return "metadata_blocked"
    if phases == (0, 101, None) and r["matched"] is False and r["stdout"] is None:
        return "compile_failed"
    need(all(map(success, phases)) and r["matched"] is True and
         r["stdout"] == r["baseline_stdout"] == r["expected_stdout"] + "\n", "baseline stage/output")
    return "matched"


def has_assertion(code):
    return bool(re.search(rb"(?m)^\s*assert(?:_eq|_ne)?!", code))


def common(r, tools):
    need(r["tools"] == tools and r["seed"] == "default" and r["miriflags"] == r["rustflags"] == "",
         "environment differs")


def verify_baseline(table, sums, tools):
    controls = keyed(read(ADJ/"controls.csv"))
    old = keyed(read(BASE/"controls.jsonl") + read(BASE/"extra-controls.jsonl"))
    ref = keyed(read(BASE/"reference-controls.jsonl"))
    preflight = keyed(read(BASE/"preflight.csv"), "a_id", "project")
    need(len(old) == 15 and old.keys() == ref.keys() == controls.keys(), "baseline coverage")
    for aid, c in controls.items():
        a, b, t = old[aid], ref[aid], table[aid]
        for r in (a, b):
            common(r, tools)
            need(r["project"] == c["project"] and r["profile"] == "dev" and
                 r["archive_sha256"] == t["source_sha256"] and r["control_sha256"] == c["control_sha256"],
                 "baseline identity")
        need(a["role"] == "legal_control_only" and b["role"] == "reference_legal_control_only"
             and a["matched"] is True and success(a["exit_code"])
             and a["expected_stdout"] == b["expected_stdout"]
             and a["stdout"] == b["baseline_stdout"] == a["expected_stdout"] + "\n", "old output")
        need(b["case_id"] == t["case_id"] and b["version"] == c["version"] == t["version"]
             and b["reference_endpoint"] == c["endpoint"] == t["reference_endpoint"]
             and b["reference_sha256"] == t["reference_sha256"] and c["crate"] == t["crate"],
             "baseline endpoint")
        status = baseline_state(b)
        need(status == b["status"] == c["result"], "reference status")
        for k, col in (("metadata_exit_code", "metadata_exit"), ("check_exit_code", "build_exit"),
                       ("exit_code", "reference_exit")):
            need(c[col] == ("" if b[k] is None else str(b[k])), "stage mismatch")
        p = preflight[aid, c["project"]]
        need(p["typecheck"] == "passed" and p["resolved_target"] == "matched"
             and p["lock_sha256"] == b["old_lock_sha256"] == c["old_lock_sha256"]
             and b["lock_sha256"] == c["reference_lock_sha256"], "baseline lock mismatch")
        if "manifest_sha256" in a:
            need(a["manifest_sha256"] == b["manifest_sha256"] and a["lock_sha256"] == p["lock_sha256"]
                 and a["features"] == b["features"] and a["default_features"] == b["default_features"],
                 "extended baseline")
        rel = f"cases/{aid}/harness-original/{c['project']}/{c['source']}"
        need(c["source"] == b["source"] and sums[rel] == c["control_sha256"], "control provenance")
        code = (INPUTS/rel).read_bytes()
        need(sha(code) == sums[rel] and has_assertion(code) == (c["observation"] == "inline_assertion"),
             "baseline source changed")
    return controls


def check_phases(r, names, field, output, stderr=None):
    phases = r["phases"]
    need(tuple(x[field] for x in phases) == names and all(success(x["exit_code"]) for x in phases),
         "stage failure or omission")
    if field == "stage":
        need(r["matched"] is True and r["observed_stdout_sha256"] == sha(output.encode()), "P4 output")
        return
    need(phases[-1]["stdout"] == output, "stdout mismatch")
    for stage, verb in zip(phases, ("metadata", "check", "miri")):
        cmd = stage["command"]
        need(cmd[:2] == ["cargo", verb] and "--offline" in cmd and "--locked" in cmd, "phase metadata")
        need(("--release" in cmd) == (r["profile"] == "release" and verb != "metadata"), "profile")
        client = r.get("client_feature")
        need(("--features" in cmd) == bool(client) and (not client or cmd[-1] == client), "adapter flag")
        if stderr is not None:
            h = stage["stderr_sha256"]
            need(sha(stderr[h].encode()) == h, "stderr reference")


def rebind(stage, r, ep, locks, embedded):
    aid, side, name = r["a_id"], r["side"], ep["crate"]
    vkey, hkey = SIDES[side]
    version, pin = ep[vkey], ep[hkey]
    need(r["archive_sha256"] == pin, "wrong release")
    root = {"P1": ADJ/"public-controls", "P3": P3/"public", "P4": P4/"controls"}[stage]
    code = (root/(aid + ".rs")).read_bytes()
    need(sha(code) == r["control_sha256"] and has_assertion(code), "public test drift")
    default = aid not in {"A-036", "A-074", "A-118"}
    manifest = ('[package]\nname="paired-control"\nversion="0.0.0"\nedition="2021"\n'
                'publish=false\n[workspace]\n[dependencies]\n'
                f'{name} = {{ path = "../subject", default-features = {str(default).lower()} }}\n')
    if stage == "P3":
        adapter = ADAPT.get(aid)
        if adapter:
            manifest += f"[features]\n{adapter} = []\n"
        feature = adapter if side == "reference" else None
        need(r["client_feature"] == feature and r["active"]["paired-control"]["features"] ==
             ([feature] if feature else []), "adapter activation")
        patched = (aid, side) == ("A-020", "reference")
        if patched:
            manifest += '[patch.crates-io]\nbytemuck = { path = "../bytemuck" }\n'
            need(r["active"]["bytemuck"]["version"] == "1.2.0" and
                 r["patched_dependency_sha256"] == "37fa13df2292ecb479ec23aa06f4507928bef07839be9ef15281411076629431",
                 "dependency drift")
        need(r["active"][name]["version"] == version and r["lock_origin"] == "new_offline_resolution"
             and set(r["active"]) == {name, "paired-control"} | ({"bytemuck"} if patched else set()), "active graph")
        lock = locks[aid + "-" + side]
        nodes = keyed(tomllib.loads(lock)["package"], "name", "version")
        need((name, version) in nodes and nodes["paired-control", "0.0.0"]["dependencies"] == [name],
             "lock nodes")
    else:
        lock = f'version = 4\n\n[[package]]\nname = "{name}"\nversion = "{version}"\n'
        if aid == "A-029":
            lock += ('dependencies = ["embedded-io"]\n\n[[package]]\nname = "embedded-io"\nversion = "0.7.1"\n'
                     'source = "registry+https://github.com/rust-lang/crates.io-index"\n'
                     f'checksum = "{embedded}"\n')
        lock += f'\n[[package]]\nname = "paired-control"\nversion = "0.0.0"\ndependencies = ["{name}"]\n'
    need(r["lock_sha256"] == sha(lock.encode()), "working lock mismatch")
    if stage != "P1":
        need(r["manifest_sha256"] == sha(manifest.encode()), "client manifest")
    if stage != "P4":
        need((r["case_id"], r["crate"], r["version"]) == (ep["case_id"], name, version)
             and r["role"] == "additional_public_control" and r["default_features"] is default,
             "case or features mismatch")


def check_pairs(runs):
    seen = defaultdict(dict)
    for aid, stage, profile, side, control, output in runs:
        pair = seen[aid, stage, profile]
        need(side in SIDES and side not in pair, "duplicate or unknown endpoint")
        pair[side] = (control, output)
    for pair in seen.values():
        need(pair.keys() == SIDES.keys() and pair["old"] == pair["reference"], "unpaired inputs or observations")
    return seen


def verify_new(table, tools):
    locks = read(P3/"locks.json")
    stderr = read(P3/"receipts.stderr.json")
    b06 = read(P4/"controls/receipts.json")
    need(b06["profile"] == "dev" and b06["seed"] == "default" and not b06["flags"] and b06["offline"]
         and b06["tools"] == tools and b06["default_features"] and b06["repetitions"] == 1, "P4 conditions")
    need(set(b06["not_run"]) == {"A-060", "A-066", "A-080", "A-101"}, "held coverage")
    held = read(P4/"controls/held.json")
    need(held["decision"] == "held" and held["a_id"] == "A-089" and held["tools"] == tools, "held identity")
    observations = keyed(held["individual_runs"], "side")
    for side, codes in (("old", [0, 0, 1]), ("reference", [0, 0, 0])):
        r = observations[side]
        need(r["archive_sha256"] == table["A-089"][SIDES[side][1]]
             and [p["stage"] for p in r["phases"]] == ["metadata", "check", "miri"]
             and [p["exit_code"] for p in r["phases"]] == codes
             and r["matched"] is (side == "reference"), "held outcome")
    runs = []
    for stage, receipts in (("P1", read(P1/"public.json")), ("P3", read(P3/"receipts.jsonl")),
                            ("P4", b06["rows"])):
        for r in receipts:
            aid, side = r["a_id"], r["side"]
            rebind(stage, r, table[aid], locks, b06["embedded_sha256"])
            if stage == "P4":
                output = {"A-029": "roundtrips=3\n", "A-076": "delivered=4\n"}[aid]
                check_phases(r, ("metadata", "check", "miri"), "stage", output)
            else:
                need(r["tools"] == tools and r["profile"] in ("dev", "release"), "conditions")
                if stage == "P3":
                    common(r, tools)
                    need(r["status"] == "matched" and r["target"] == PLATFORM and r["repetitions"] == 1,
                         "P3 environment")
                    output = r["expected_stdout"]
                else:
                    need(r["matched"] is True and not r["flags"], "P1 receipt")
                    output = r["expected_stdout"] + "\n"
                check_phases(r, ("metadata", "compile", "control"), "phase", output,
                             stderr if stage == "P3" else None)
            runs.append((aid, stage, r.get("profile", "dev"), side, r["control_sha256"], output))
    return check_pairs(runs)


def reconcile():
    for path, checksum in PINS.items():
        need(sha(path.read_bytes()) == checksum, "snapshot mismatch: " + path.name)
    table = keyed(read(E/"data/endpoints.csv"))
    refs = keyed(read(E/"data/recovered/reference-archives.csv"))
    sums = {line[66:]: line[:64] for line in (INPUTS/"SHA256SUMS").read_text().splitlines()}
    tools = read(BASE/"controls.jsonl")[0]["tools"]
    need(PLATFORM in tools["rustc"] and "4f14395c37" in tools["miri"] and "3861f60f6" in tools["cargo"],
         "toolchain identity")
    baseline = verify_baseline(table, sums, tools)
    pairs = verify_new(table, tools)
    base_ok = {a for a, r in baseline.items() if r["result"] == "matched"}
    fresh = {a for a, _, _ in pairs}
    all_ids = fresh | base_ok
    need(len(pairs) == 15 and len(fresh) == 14 and len(base_ok) == 11 and len(all_ids) == 17, "coverage")
    routes = keyed(read(ADJ/"routing.csv"))
    dispositions = keyed(read(P4/"dispositions.csv"))
    need(table.keys() == routes.keys() == dispositions.keys() and len(table) == 120, "case universe")
    statuses = Counter()
    rows = []
    for aid, ep in sorted(table.items()):
        d = dispositions[aid]
        base = baseline.get(aid, {})
        state = base.get("result", "not_run")
        statuses[state] += 1
        updated = sorted((s, p) for a, s, p in pairs if a == aid)
        need(routes[aid]["legal_pair"] == state == d["baseline_pair"]
             and d["new_matched_profiles"] == str(len(updated)) and d["any_matched"] == str(int(aid in all_ids))
             and d["adapted"] == str(int(aid in ADAPT)), "routing mismatch")
        if aid not in all_ids:
            continue
        need(sums[f"cases/{aid}/source/{ep['crate']}-{ep['version']}.crate"] == ep["source_sha256"]
             and refs[aid]["case_id"] == ep["case_id"] and refs[aid]["endpoint"] == ep["reference_endpoint"]
             and refs[aid]["sha256"] == ep["reference_sha256"], "source registry")
        need(all(pairs[aid, s, p]["old"][0] != base.get("control_sha256") for s, p in updated),
             "duplicate public client")
        strength = ("adapted_assertions" if aid in ADAPT else "public_assertions" if updated
                    else "baseline_assertions" if base["observation"] == "inline_assertion" else "stdout_only")
        finding, action = NOTES[aid]
        rows.append(dict(a_id=aid, finding=finding, next_step=action, baseline=state,
                         additional="|".join(s + "_" + p for s, p in updated) or "none",
                         matched_pairs=int(aid in base_ok) + len(updated), evidence=strength,
                         source_compatibility="adapted" if aid in ADAPT else "same_client",
                         scoring_basis="insufficient"))
    need(read(ADJ/"summary.json")["legal_pairs"] == statuses, "baseline totals")
    need(read(P4/"summary.json")["public_legal"] == dict(adapted=sorted(ADAPT), baseline=len(base_ok),
         new_cases=len(fresh), new_profile_pairs=len(pairs), newly_covered=sorted(fresh-base_ok),
         with_any_pair=len(all_ids)), "P4 summary")
    return rows


# Reviewed descriptions of the pinned public inputs, not an automatic semantic verdict.
NOTES = {
    "A-005": ("原客户端在参考端编译失败。新对照切换类型别名后，单字节和切片读回一致。", "独立确认旧接口保留要求，并用不切换类型名的客户端另测源码兼容性。"),
    "A-007": ("单声道静音块核验格式、64 个样本和结束状态，只覆盖常量输入。", "补非零样本和多块衔接的合法输入，逐项核对输出顺序及流末状态。"),
    "A-008": ("仅有原对照在默认特性下的索引读写与更新断言。本轮无新客户端。", "补多轮操作、相邻槽位互不影响的对照，分列实际启用的特性。"),
    "A-019": ("四种合法排列逐项核验 24 个元素的去向及返回后的索引。", "换用不同长度与重复值，独立核对元素和索引的后置状态。"),
    "A-020": ("原参考端解析受阻。新工作锁恢复指定依赖后，两像素长度和全部字节一致。两端实际特性集不同。", "复核原依赖闭包与特性差异，补多种合法长度和切片边界。"),
    "A-029": ("新对照核验三条消息按序读回和输入耗尽，依赖另行锁定。", "补不同长度和空消息的合法往返，单独确认未覆盖的常量读取。"),
    "A-036": ("原客户端在参考端编译失败。适配后的两条调用路径验证空状态及单元素查值。", "先核对两端接口是否承诺同一语义，补多元素查询和状态变化。"),
    "A-042": ("原对照仅在安全解码特性下核验一个合法块的完整字节，本轮无新客户端。", "增加多块输入与不同长度的断言，分开核对其他特性。"),
    "A-062": ("新增七次插入与四个不同值，逐步核对符号复用、双向查询和表长。", "以独立数据和操作次序验证跨阶段查询，单列配置相关场景。"),
    "A-065": ("原输出只比较缩减值。新对照核验交错实例和重放中的 15 个完整返回值。", "增加种子和交错次序，验证后续状态，并限定小端结果的适用平台。"),
    "A-068": ("原参考端解析受阻。新工作锁下的顺序读写和可选值断言通过，条件依赖未激活。", "区分未激活依赖的版本差异与已测行为，补独立状态序列并另审并发范围。"),
    "A-073": ("单线程四次更新均核验旧读数和新值。原锁后补，解释器记录有检测覆盖警告。", "保留锁来源和警告，补独立读者状态断言，另审并发范围。"),
    "A-074": ("四次单线程状态转换核对写入、拒绝返回值、交换和取出。", "补独立状态序列，并将合法客户端可用性与目标编译判据分别复核。"),
    "A-076": ("新客户端断言四个值顺序读出，覆盖清空和再填充。仅单线程。", "增加不同批量和交错顺序，限定本记录只支持顺序语义。"),
    "A-084": ("仅有原单线程最终输出比对，无内联断言，不能区分中间状态。", "先加逐步读写、释放后重取及最终状态断言，再独立评估并发要求。"),
    "A-117": ("原锁后补。新增三处普通值的读写和相互隔离，分别通过 dev 与 release。", "按配置保留不同断言状态，补独立操作序列，不从解释执行推断优化后结果。"),
    "A-118": ("旧输出丢弃错误。新对照要求明确成功，核对两次填充、后续返回值和位置。", "补不同合法长度的连续操作与返回状态，区分当前小端平台和其他架构。"),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--emit", action="store_true", help="print the sanitized CSV instead of comparing it")
    args = parser.parse_args()
    rows = reconcile()
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    if args.emit:
        print(out.getvalue(), end="")
    else:
        need((HERE/"cases.csv").read_bytes() == out.getvalue().encode(), "P5 snapshot mismatch")
        print(f"Verified {len(rows)} cases, {sum(x['matched_pairs'] for x in rows)} paired controls.")


if __name__ == "__main__":
    main()
