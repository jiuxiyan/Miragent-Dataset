"""Render and verify the offline scope page from immutable inputs without running any project code."""

import html
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import status as data


def one(t):
    i = t["a_id"]
    key = (i + " " + t["package"]).lower()
    tags = [t["tier"]] + [v for v, yes in t["versions"].items() if yes]
    if t["preferred"]:
        tags.append("preferred")
    if t["extended_runtime"] and not t["formal_runtime"]:
        tags.append("pending")
    if t["patch"]:
        tags.append("patch")
    if t["extra"] == "diagnostic_hold":
        tags.append("hold")
    badges = " ".join(tags)
    level = "、".join(v for v, yes in t["versions"].items() if yes)
    if t["compile_separate"]:
        level = "独立编译差分"
    if t["excluded"]:
        level = "缺原始入口"
    label = data.LABEL[t["tier"]]
    origin = data.ORIGIN.get(t["origin"], "—")
    if t["prior_review"]:
        label += '<br><span class="warn">旧参考普通检查待复核</span>'
    if t["preferred"]:
        level += '<br><span class="note">建议优先使用</span>'
    if t["patch"]:
        origin += '<br><span class="note">普通检查匹配，原目标待验</span>'
    if t["extra"] == "diagnostic_hold":
        origin += '<br><span class="warn">追加检查待复核</span>'
    details = [data.REASON[t["reason"]], t["detail"]]
    if t["extended_runtime"]:
        details.append(
            f"原版 {t['original']}　旧参考版 {t['reference']}　隔离组 {t['group']}　目标 {t['goals']}　配置 {t['configurations']}　留出 {t['heldout']}"
        )
    if t["patch"]:
        details.append(
            "补丁用于原版。追加接口检查结果为" + data.EXTRA[t["extra"]] + "。本轮未重跑原始目标。"
            if t["extra"] != "none"
            else "补丁用于原版。未重跑原始目标。"
        )
        details.append("补丁 SHA-256　" + t["patch"])
    if t["tier"] == "compile":
        details.append("必过编译项 " + str(t["configurations"]) + "，另须通过正常功能和私有回归。")
    msg = "".join("<p>" + html.escape(x) + "</p>" for x in details)
    return f"""<details id="{i}" data-tier="{t['tier']}" data-views="{badges}" data-key="{html.escape(key,quote=True)}"><summary class="row"><span><span class="id">{i}</span><strong>{html.escape(t['package'])}</strong></span><span class="tag">{label}</span><span>{level}</span><span>{origin}</span></summary><div class="more">{msg}</div></details>"""


def page(standalone):
    folder = HERE if standalone else HERE / "P5.102"
    data.check(folder)
    rows = [json.loads(l) for l in (folder / "scope.jsonl").read_bytes().splitlines()]
    prefix = "" if standalone else "../P5.102/"
    template = (HERE / "index.html.in").read_text(encoding="utf-8")
    return (
        template.replace("__CSV__", prefix + "scope.zh.csv")
        .replace("__JSON__", prefix + "scope.jsonl")
        .replace("__RECORDS__", "\n".join(one(t) for t in rows))
        .encode("utf-8")
    )


def verify():
    standalone = (HERE / "inputs").is_dir()
    dst = HERE if standalone else HERE / "P5.103"
    data.demand((dst / "index.html").read_bytes() == page(standalone), "page mismatch")
    if standalone:
        manifest = HERE / "SHA256SUMS.txt"
        paths = {
            p.relative_to(HERE).as_posix(): p
            for p in HERE.rglob("*")
            if p.is_file() and p != manifest and "__pycache__" not in p.parts and p.name != ".DS_Store"
        }
        expected = "".join(
            data.digest(paths[key].read_bytes()) + "  " + key + "\n" for key in sorted(paths)
        )
        data.demand(
            all(p.resolve() == p for p in paths.values()) and manifest.read_bytes() == expected.encode(),
            "file inventory",
        )
        fixes = data.source("fixes")
        expected_names = {i + suffix for i in fixes for suffix in (".json", ".patch")}
        data.demand({p.name for p in (HERE / "patches").iterdir()} == expected_names, "patch inventory")
        for i, q in fixes.items():
            spec = (HERE / "patches" / (i + ".json")).read_bytes()
            patch = (HERE / "patches" / (i + ".patch")).read_bytes()
            m = json.loads(spec)
            data.demand(
                q["spec"] == data.digest(spec)
                and q["patch"] == data.digest(patch) == m["patch"]
                and m["a_id"] == i
                and q["result_tree"] == m["after"]
                and m["archive"] == q["archive"],
                "patch drift " + i,
            )
    print("Verified 120 IDs, 110 runtime contracts, four separate compile cases and six missing entries.")
    if standalone:
        print("Verified 37 local patch files and their source and result identifiers.")


if __name__ == "__main__":
    verify()
