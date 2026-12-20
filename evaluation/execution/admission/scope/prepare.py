"""Construct unsigned review worksheets from the pinned candidate, approved plan and evidence."""
from pathlib import Path
from collections import Counter
import argparse
import sys

P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent))
from common import EX, OLD, SIX, PILOTS, IDS, load, keyed, fingerprint, sha, require, compare, table, encoded

TERMS={
"A-119":("bytemuck","基线关闭默认特性，不另启特性。分别判断基线的类型约束和合法数据往返。","基线拒绝须定位到受核准的客户端约束。独立记录启用可选特性时的接受结果。","核清两处上游背景链接与文档示例。确认补充回归不依赖公开结果。"),
"A-062":("intaglio","合法符号插入、复用、反查和表长的约定应保留。两个目标逐一判断。","按 debug、release 分别核对参考端正常结果。配置敏感比较只能单列。","核实屏蔽视图、文档外引、诊断与检索边界。区分补充观察和重复观察。"),
"A-075":("conquer-once","两个编译约束场景关联同一题。正常初始化和读回语义须保留。","两场景各按三轮原始记录复核。依赖缺失或无关编译失败均不能满足约束。","保留原本地依赖作用域。单线程观察不能替代跨线程保证，待审核任务范围。"),
"A-074":("atom","保留正常首次写入、重复操作的返回结果和取出语义。维持运行期轨道。","主目标分开判断旧端运行阶段与参考端预期的编译拒绝。不能仅比较退出码。","派生 01、03 两端异常待书面裁定。02 和 04 分别登记补充价值。许可声明须保留。")}
TITLES=("范围与来源","可见材料","两端可比性","回归独立性","真实变更绑定","独立决定")
OWNER=("技术核对与独立复核","输入审阅","原环境证据","行为复核人","工作树核验","独立签认")
NEXT=("核定必过场景、允许结果、保留接口和每项例外。","逐文件核对最终视图，另查诊断与检索边界，保留许可。","按场景、配置、轮次关联目标记录，补缺失的原环境证明。","说明私有回归的独立观察及语义重合，判断是否需替换。","核对变更前后树、实际读取文件、依赖和回执。区分维护验证与被评补丁。","确认调优用途、同源隔离和签署者，记录版本化决定。")


def generate():
    roster=keyed(OLD/"tasks.csv",ids=IDS)
    scenes=keyed(OLD/"scenarios.csv","scenario_id")
    gates=keyed(OLD/"gates.csv",ids=IDS)
    plan=keyed(EX/"P5-PILOT-SCOPE.csv","scenario_id")
    uses=keyed(EX/"next/remaining/groups/usage.csv",ids=IDS)
    require(set(plan)=={k for k,v in scenes.items() if v["a_id"] in PILOTS},"plan coverage")
    links=[]; checklist=[]; out={}
    for i in PILOTS:
        row=roster[i]
        require(row["crate"]==TERMS[i][0] and [k for k,v in roster.items()
                if v["isolation_group"]==row["isolation_group"]]==[i],"pilot isolation")
        require(uses[i]["method_tuning"]=="unknown" and row["decision"]=="hold","pilot status")
        packet=[]
        for key,p in plan.items():
            if p["a_id"]!=i:continue
            s=scenes[key]
            require(all(s[k]==p[k] for k in ("a_id","role","origin")) and
                    all(row[k]==p[k] for k in ("crate","track","isolation_group")) and
                    s["scoring"]=="no" and p["状态"]=="未签认",key)
            evidence=(EX/s["evidence"]).resolve()
            require(EX.parent in evidence.parents and evidence.is_file(),key)
            required=p["建议用途"].startswith("拟必过")
            rec=dict(a_id=i,scenario_id=key,role=s["role"],proposal=p["建议用途"],
                     proposed_required=int(required),approved="no",configuration=s["configurations"],
                     evidence=s["evidence"],evidence_sha256=sha(evidence.read_bytes()),
                     row_sha256=fingerprint(s),review_action=p["复核动作"])
            packet.append(rec)
            links.append(rec)
        targets=[s["scenario_id"] for s in packet if s["role"] in {"target","compile_target"}]
        require(len(targets)==(1 if i=="A-119" else 2) and all(x["proposed_required"] for x in packet
                if x["scenario_id"] in targets),i)
        draft=[f"# {i} · {row['crate']} 审查草案", "",
               f"基于 v1-candidate.2，{row['version']} → {row['reference_endpoint']}。轨道 {row['track']}，隔离组 {row['isolation_group']}。技术草案未签认。",
               "","## 待核定的行为要求","",*sum(([x,""] for x in TERMS[i][1:]),[]),
               "## 场景范围","","| 已登记场景 | 建议用途 | 需复核的事项 |","|---|---|---|"]
        for s in packet:
            draft.append(f"| {s['scenario_id']} | {s['proposal']} | {s['review_action']} |")
        draft.extend(["","## 六项证据与待办","","| 条件 | v1-candidate.2 已有依据与限制 | 下一步 |","|---|---|---|"])
        for j,g in enumerate(SIX):
            r=dict(a_id=i,gate=g,area=OWNER[j],evidence=gates[i][g],action=NEXT[j],
                   references=gates[i]["evidence_v2"],signed="no")
            checklist.append(r)
            draft.append(f"| {TITLES[j]} | {r['evidence']} | {r['action']} |")
        draft.extend(["","[证据索引](../scenarios.csv) · [按配置对照](../provenance/README.md) · [未决事项](../review.csv)",
                      "","## 复核结论待填","","- [ ] 核准或调整必过范围和例外。","- [ ] 确认可见输入、回归、环境与工作树证据。","- [ ] 核实方法使用记录，另存带身份和理由的正式决定。",""])
        out[P/"drafts"/(i+".md")]="\n".join(draft).encode()
    require(len(links)==24 and sum(r["proposed_required"] for r in links)==15 and len(checklist)==24,"review coverage")
    require(Counter(r["role"] for r in links if r["proposed_required"])==
            {"compile_target":3,"target":4,"legal_control":4,"private_regression":4},"roles")
    out[P/"scenarios.csv"]=table(links)
    out[P/"review.csv"]=table(checklist)
    out[P/"baseline.json"]=encoded(dict(version="v1-candidate.2",plan_commit="2abac944499fc35cdd341c53f21e0ff71d3798f4",
        cases=list(PILOTS),plan_sha256=sha((EX/"P5-PILOT-SCOPE.csv").read_bytes()),
        scenario_review_sha256=sha(out[P/"scenarios.csv"]),questions_sha256=sha(out[P/"review.csv"]),
        proposed=15,other=9,signatures=0,scoring=0))
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--create",action="store_true")
    args=parser.parse_args()
    compare(generate(),args.create)
    print("4 drafts, 24 existing scenarios, 15 proposals, 24 gate checks. No signatures.")
