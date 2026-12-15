"""Bind four unsigned pre-review packets to their scenarios and configuration requirements."""
from pathlib import Path
import argparse
from engine import profiles,bind
from common import BASE, PILOTS, OLD, SIX, VERSION, keyed, compare, load, fingerprint, sha, encoded, table, require

HERE=Path(__file__).resolve().parent
NOTES={
"A-119":"确认关闭默认特性的 C01 合同和文档语境，独立判断补充观察。可选配置未并入基线。",
"A-062":"核准两个主目标与配置探针的边界，核实屏蔽视图及检索、诊断。两种配置不能合并。",
"A-075":"核实本地依赖的原进程读取证明。明确单线程合法观察的边界和两场景的一题计分单位。",
"A-074":"分别裁定派生 01、03 的双端异常，核准主场景拒绝归因与合法接口，复核异常记录能否排除。"}
BLOCKERS={
"g1_scope":"必过范围仍为待签草案。",
"g2_visibility":"仅形成受限源码视图，诊断与检索未获准。",
"g3_pair":"历史记录与本机合法客户端的实际评测条件仍未对齐。",
"g4_behavior":"私有回归的独立语义尚缺签认。",
"g5_binding":"已验证整包维护变更，未取得实际候选补丁的计分证据。",
"g6_approval":"缺组用途确认和独立复核人的版本决定。"}


def produce():
    tasks=keyed(OLD/"tasks.csv")
    scenes=keyed(OLD/"scenarios.csv","scenario_id")
    plan=keyed(BASE/"scope/scenarios.csv","scenario_id")
    technical=keyed(BASE/"evidence/cases.csv",ids=PILOTS)
    checkpoint=load(HERE/"checkpoint.json")
    require(not checkpoint["records"] and not checkpoint["unsigned"] and
            checkpoint["version"]==VERSION,"review decisions changed")
    frames={}; items=[]; questions=[]; outcomes=[]
    for i in PILOTS:
        t=tasks[i]
        trial=technical[i]
        catalog={k:v for k,v in scenes.items() if v["a_id"]==i}
        require({k for k,r in plan.items() if r["a_id"]==i}==set(catalog),i)
        requirements={}
        for sid,s in catalog.items():
            scope=plan[sid]
            require(fingerprint(s)==scope["row_sha256"],"changed scope")
            if scope["proposed_required"]!="1":continue
            requirements[sid]=profiles(i)
            for cfg in profiles(i):
                items.append(dict(a_id=i,scenario_id=sid,role=s["role"],configuration=cfg,
                                  approved="no",target_execution="not_run",receipt_status="pending_review"))
        frame=bind(t,catalog,VERSION)
        frame.update(proposed_configurations=requirements,technical_snapshot_sha256=fingerprint(trial),
                     draft_sha256=sha((BASE/"scope/drafts"/(i+".md")).read_bytes()),
                     isolation_usage="unknown",signed_off=False,review_state="incomplete")
        frames[i]=frame
        for n,col in enumerate(SIX,1):
            questions.append(dict(a_id=i,gate=col,review_evidence=trial["g"+str(n)],
                               unresolved=BLOCKERS[col],state="未签认",case_note=NOTES[i] if n==1 else ""))
        outcomes.append(dict(a_id=i,track=t["track"],scenario_sha256=frame["scenario_sha256"],
                     proposed_scenarios=len(requirements),proposed_configured_pairs=sum(map(len,requirements.values())),
                     ready_for_submission="no",signed="no",decision="hold",reason=NOTES[i]))
    require(len(items)==23 and len(questions)==24,"pilot coverage")
    return {HERE/"pilot-scope.json":encoded(frames),HERE/"configurations.csv":table(items),
            HERE/"open-items.csv":table(questions),HERE/"outcomes.csv":table(outcomes)}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--create",action="store_true")
    compare(produce(),p.parse_args().create)
    print("15 proposed logical checks -> 23 profile-specific pairs. Four unsigned cases.")
