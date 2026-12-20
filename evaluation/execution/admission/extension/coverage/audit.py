"""P5.9 static joint review. No admission decisions or program executions."""
import argparse
import json
from collections import Counter
from checks import P,NEXT,E,CLIENTS,need,sha,csv_data,table,encoded,validate
from locks import verify

NOTES={
 "A-067":(
 "两端客户端均直接依赖 log。目标库仅旧端有该依赖，参考端同名特性为空；两端元数据图选中的注册表包集合仍相同。",
 "按各端实际日志契约核查副作用，分开记录客户端依赖和库行为。完整锁补件及工作树证据仍需核查。",
 "A-118 同组。限定平台图已核，完整归档仍缺两项。",
 "仅 macOS arm64 指定配置的静态图可比，不能证明运行中日志等价。"),
 "A-078":(
 "两端各三份原工程锁均指定 pin-utils 0.1.1，两版都直接声明该必需依赖。本机仅有其他版本。",
 "先补 0.1.1 索引及准确发行包，再按两端各自原锁区分其他同系列依赖。",
 "两个编译场景按同题复核，与 A-061、094 隔离。",
 "历史编译轨的两组拒绝已核。新增资料仅确认依赖归属，本轮未重放。"),
 "A-082":(
 "两端各三份原工程锁均指定 parking_lot 0.11.2。虽为可选依赖，历史 std 配置两端都将其启用。索引摘要匹配、离线原包缺失。",
 "核对剩余直接依赖的原包与实际平台选择，独立审阅历史宽松语义检查及有效配置。",
 "两组编译差分保留。与 A-059 的单个冲突视图有同一缺包，不能据此认定同一任务。",
 "历史语义检查有 30 次使用宽松设置。保留原结果，不能替代默认配置下的证据。"),
 "A-094":(
 "两个直接依赖视图均要求 pin-utils，锁定 0.1.1。按锁离线查询均在版本选择阶段失败。",
 "补准确索引与原包后复核参考端。旧端另缺 futures-core 与 futures-task 0.3.30。",
 "与 A-061、078 按同组隔离，保留运行期轨道。",
 "两端均为依赖解析受阻，不能当成目标诊断或编译差分。"),
 "A-092":(
 "新增独立编写的单线程正常回归，两端各两轮通过。此前与入口重叠的旧控制不作为独立回归。",
 "复核原工程入口角色和参考视图，确认新回归相对公开正常对照的额外语义。",
 "现有有效视图仅旧端一份。历史记录含入口与控制角色重叠。",
 "两端正常行为可核对。原目标仍待同环境佐证。"),
 "A-100":(
 "新增评测端正常行为，两端各两轮通过。仍需区分原工程、历史构建器与覆盖副本。",
 "复核两份旧工程视图、参考端来源和补充正常回归的独立性。",
 "两份原工程视图均指旧端，既有构建器记录单列。",
 "正常客户端可比，历史构建器的两套结果尚不能证明原工程读取的真实源码。"),
 "A-110":(
 "两版各两轮正常行为符合预期。两端原工程视图可定位，历史独立控制的成员归属仍缺直接证据。",
 "核准实际实现范围、控制归属以及新回归相对公开检查的覆盖。",
 "按摘要补录历史来源，两端各一份视图。",
 "当前正常观察仅限已选实现，未在历史环境核验目标结果。"),
 "A-112":(
 "两端补充回归在两轮中均符合预期。保留原参考工程归属阻塞。",
 "补原参考工程，分别确认两个历史场景及正常回归的适用范围。",
 "旧端原工程一份，尚未确认参考端原视图。",
 "本机合法行为可核，独立临时工程不能代替原始目标工程。")
}


def index(p):
    rows=csv_data(p)
    data={r['a_id']:r for r in rows}
    need(len(rows)==len(data),'duplicate ID')
    return data


def join():
    meta={r['a_id']:r for r in map(json.loads,(E/'data/cases.jsonl').read_text().splitlines())}
    roster=index(NEXT/'v1-candidate.2/tasks.csv')
    visibility=index(NEXT/'remaining/visibility.csv')
    origin=index(E/'data/recovered/cases.csv')
    controls=index(P/'new_scenarios.csv')
    need(set(controls)==set(CLIENTS),'control IDs')
    stats=json.loads((P/'receipts.json').read_bytes())
    validate(stats)
    locks=csv_data(P/'bindings.csv')
    log=csv_data(P/'logging.csv')
    verify(locks,log)
    facts=[]
    for i,(finding,action,scope,config) in sorted(NOTES.items()):
        c=meta[i]; t=roster[i];h=origin[i];v=visibility[i]
        need(c['case_id']==h['case_id']==t['case_id'] and t['decision']=='hold'
             and v['release']=='held_for_review','decision or input drift')
        regression=i in CLIENTS
        if regression:
            d=controls[i]
            need(d['scenario_id']==i+'-P59-R' and d['role']=='private_regression'
                 and d['observations']=='matched' and t['has_legal_pair']=='1','control drift')
            need((h['old_views'],h['reference_views'])=={
                'A-092':('1','0'),'A-100':('2','0'),'A-110':('1','1'),'A-112':('1','0')}[i],'scope drift')
            evidence='receipts.json'
            g4="补充正常回归与旧公开控制不同，单线程两轮双端一致。语义独立性待签认，未检查异常路径。"
            g5="发行树、锁、清单与已审公开客户端一致，正常客户端独立绑定。未绑定实际修复补丁。"
        else:
            need(sum(r['a_id']==i for r in locks)==2,'missing lock proof')
            evidence='logging.csv' if i=='A-067' else 'bindings.csv'
            g4="本轮只补依赖证据，独立正常回归尚待核实。"
            g5="原锁与发行依赖声明已核，未复验真实补丁与编译工作树。"
        g2=("旧端存在提示待核。 " if v['priority']=='hint' else "")+"未放行。"+v["next_step"]
        facts.append(dict(a_id=i,decision="hold",finding=finding,next_step=action,g1=scope,
            g2=g2,g3=config,g4=g4,g5=g5,g6="方法调优范围待确认，无独立审批记录。",
            status=t['status'],track=t['track'],isolation_group=t['isolation_group'],
            source_batch=c['snapshot_batch'],evidence=evidence))
    summary=dict(cases=len(facts),tracks=dict(Counter(r['track'] for r in facts)),
        source_batches=len({r['source_batch'] for r in facts}),normal_regressions=4,
        first_endpoints=8,repeat_endpoints=8,trial_elapsed_ms=[
            sum(sum(x['runs'][i]['timing_ms']) for x in stats["rows"]) for i in (0,1)],
        private_regression_family_count=1,original_target_runs=0,approvals=0,
        file_sha256={n:sha((P/n).read_bytes()) for n in ('receipts.json','bindings.csv','logging.csv','new_scenarios.csv')})
    return {'cases.csv':table(facts),'summary.json':encoded(summary)}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--create',action='store_true')
    opts=p.parse_args()
    for name,b in join().items():
        if opts.create:
            with (P/name).open('xb') as f:f.write(b)
        need((P/name).read_bytes()==b,'output drift')
    print("8 reviews, 4 new normal pairs, 0 target executions and 0 approvals.")
