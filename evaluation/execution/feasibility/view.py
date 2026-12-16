"""Render an offline index. This page uses the same immutable case list as the JSONL export."""

from dataset import *
from html import escape
from hashlib import sha256


def card(r):
    s = as_zh(r)
    tags = ["all", "admitted" if r["admitted_historical"] else "pending"]
    if r["recommended"]:
        tags.append("recommended")
    if r["reference_ordinary"] == "diagnostic_hold":
        tags.append("review")
    primary = "yes" if r["admitted_historical"] else "hold"
    checkstyle = "review" if "review" in tags else "yes"
    key = escape(" ".join((r["a_id"], r["package"], r["group"])).lower())
    s = {k: escape(str(v)) for k, v in s.items()}
    return f"""<details id="{r["a_id"]}" data-group="{r["group"]}" data-sets="{" ".join(tags)}" data-reason="{r["reason"]}" data-search="{key}">
<summary class="grid"><span class="id">{r["a_id"]}</span><b>{s["包名"]}</b><span class="versions">{s["原版"]} → {s["参考版"]}</span><span class="status {primary}">{s["主因"]}</span><span class="status normal {checkstyle}">{s["本轮参考端普通检查"]}</span><span class="arrow" aria-hidden="true"></span></summary>
<div class="details"><p>{s["逐题依据"]}</p><p>{s["处置"]}</p>
<small>证据来源 {s["来源"]}　·　目标 {s["原目标数"]}　·　配置 {s["原配置数"]}　·　建议使用 {s["建议使用"]}</small>
<small>隔离组 {s["隔离组"]}　·　组内题号 {s["组内原题"]}　·　其他历史行为差异 {s["有其他历史行为差异"]}　·　留出覆盖有限 {s["留出覆盖有限"]}</small>
<small>证据 SHA-256　<span class="hash">{s["证据摘要"]}</span></small></div></details>"""


def render():
    rows = facts()
    template = (HERE / "index.html.in").read_text()
    num = exports()["catalog.json"]["subsets"]
    names = {
        "all": "全部",
        "admitted": "历史准入",
        "recommended": "建议使用",
        "pending": "待补",
        "review": "需复核",
    }
    tabs = "".join(
        f'<button data-subset="{k}" aria-pressed="{str(k=="all").lower()}">{v} {num[k]["cases"]}</button>'
        for k, v in names.items()
    )
    counts = Counter(r["reason"] for r in rows)
    options = "".join(f'<option value="{k}">{v} · {counts[k]}</option>' for k, v in CAUSE.items())
    return (
        template.replace("@@TABS@@", tabs)
        .replace("@@ROWS@@", "\n".join(map(card, rows)))
        .replace("@@OPTIONS@@", options)
        .encode()
    )


if __name__ == "__main__":
    a = settings()
    body = render()
    publish({"index.html": body}, a.create, OUT)
    print(len(body), sha256(body).hexdigest())
