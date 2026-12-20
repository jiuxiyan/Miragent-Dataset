"""Reconcile B07–B12 metadata and review boundaries. No execution or source inspection."""
import argparse
import csv
import io
import json
from collections import Counter, defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parent
P4 = OUT.parent
E = P4.parents[1]
D = E / 'data'
A = E / 'adjudication'
Q = P4 / 'projects'

# Each entry is an editorial review assignment. Numbers and memberships are
# computed separately from the immutable snapshots, never from the live ledger.
NOTES = {
    '003': ('历史借用模型和本次环境的可比性尚未确认。', '隔离重叠材料，补参考工程，再按借用模型分开核对正常返回值。'),
    '047': ('原版已撤回，视图解析成功仍缺实际源码树的绑定证据。', '固定原归档摘要，排除重复控制，核对插入和移除后保留元素的值。'),
    '049': ('两端归档与实际使用的历史依赖仍需对应。', '保留一个异摘要候选，检查正常容器的长度、元素顺序和读取结果。'),
    '054': ('历史记录涉及不同的失败处理方式，单套判据无法覆盖。', '分别核对断言载荷和错误返回，为两类场景关联合法对照并确认验证端点。'),
    '114': ('与 A-009 共用源码归档，材料存在串题风险。', '与 A-009 整组隔离，排除重复控制，按模型核对本题正常字符串行为。'),
    '023': ('验证端点跨主版本，未确定首次修复版本和兼容范围。', '核定两端共同 API，复核同一合法输入的长度、顺序和元素值。'),
    '032': ('缺依赖且未确认参考端工程。捕获异常的后续状态仍待核实。', '按版本和摘要补依赖，与 A-069 共用相同归档。检查捕获位置、载荷及结束状态。'),
    '048': ('多个旧端视图的差异是否影响同一场景尚未核清。', '先按配置归并历史视图，再核对容量异常和小容量数据往返。'),
    '053': ('内联适配和模型差异会影响对参考行为的解释。', '分开保留两种借用模型的结果，逐场景审核发布树、变体和参考行为。'),
    '069': ('历史修订与实际发布验证端点的差异仍需确认。', '补齐依赖，保留原始清单，核对异常捕获后状态及锁是否释放。'),
    '088': ('修改变体与正式发行端点不能直接互换。', '核实内联测试声明，分别核对正常完成、异常恢复和对象清理。'),
    '061': ('历史拒绝与正常调用的适用范围待区分。', '同组隔离，移除重叠控制，单独核对参考端拒绝及调度完成状态。'),
    '063': ('多份旧端与参考端视图之间缺少逐场景的唯一映射。', '保留两个独立场景，各自核对主诊断、正常查询和迭代次序，分离变体。'),
    '094': ('历史捕获行为和资源清理结论需要分别复核。', '补齐依赖，核对队列后续状态和独立清理证据，同组编译条目仍单列。'),
    '099': ('同组另一个版本的测试不能证明本题行为。', '剔除重叠控制，分别核对两种模型下的返回值、排序和淘汰次序。'),
    '010': ('两个端点的本地依赖替换集合不同。', '逐端核对替换包来源与摘要，再按配置验证队列操作及顺序。'),
    '018': ('版本已撤回，只有旧端本地替换线索。', '保留原发布归档和本地依赖映射，核对字段偏移及两种配置的合法结果。'),
    '050': ('拒绝发生的阶段和是否保持原状态未决。', '核对本地依赖来源，记录拒绝前后容器长度、内容及异常是否被捕获。'),
    '058': ('内联场景与变体均需归属，尚未确认实际参考工程。', '与同组按发行版本分开核对，审查两个场景及公开行为，避免借用其他题的结果。'),
    '083': ('两端有依赖替换，仍缺实际解析树。', '核实两端各自的替换来源和主诊断，分别检查合法访问及所有权操作。'),
    '115': ('缺历史锁，不能仅凭路径判为旧端。', '追溯原锁及本地依赖版本，若只能重建则另标来源。核对读写、顺序和清理。'),
    '059': ('工程名与历史锁中根包名称冲突，重定位记录不能证明原锁一致。', '保留两份原始映射，审核工作锁名称调整和直接依赖，再核对正常读取。'),
    '067': ('历史日志副作用发生变化，可观察行为边界尚未确定。', '先确认日志是否属于契约，再按相同 feature 和 profile 核对返回值及副作用。'),
    '086': ('旧版辅助工程构建异常不能解释参考端对目标的拒绝。', '分开登记辅助构建故障和两个主场景，分别核对参考诊断与合法行为。'),
    '013': ('测试适配与发布树的差异尚未完成独立审查。', '逐项核对适配范围、目标拒绝和正常字节读取行为。'),
    '024': ('本地替换与独立变体并存，借用模型条件需单列。', '核实补丁来源及配置信息，再按模型检查正常分配和读写。'),
    '079': ('历史摘要缺少明确的主诊断编号。', '定位参考端原工程和完整诊断，核对约束归属及合法用法。'),
    '081': ('目标自身被本地替换，清单相同无法证明源码内容相同。', '核对本地替换包和实际树摘要，确认目标端点，再核实合法后端行为。'),
    '112': ('只有旧端元数据可用，两个历史场景仍待分别核实。', '按版本补齐参考工程，分别核对两种表现及正常清理与迭代状态。'),
    '116': ('正常完成与捕获异常需要不同判据。', '对齐两端 feature，分开记录返回值、断言及后续状态，构建失败单列。'),
}


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        return [json.loads(s) for s in f] if p.suffix=='.jsonl' else list(csv.DictReader(f))


def keyed(p):
    data=rows(p)
    result={x['a_id']:x for x in data}
    check(len(data)==len(result), p.name)
    return result


def compare_scope():
    routing=keyed(A/'routing.csv')
    materials=keyed(A/'material-map.csv')
    review=keyed(A/'review.jsonl')
    original=keyed(D/'cases.jsonl')
    endpoints=keyed(D/'endpoints.csv')
    cases=keyed(D/'recovered/cases.csv')
    queue=keyed(Q/'cases.csv')
    screens=keyed(P4/'input-audit.csv')
    views=defaultdict(list)
    for v in rows(Q/'views.csv'):
        views[v['a_id']].append(v)
    missing=defaultdict(set)
    for item in rows(Q/'dependencies.csv'):
        if item['origin']=='missing':
            for aid in item['cases'].split('|'):
                missing[aid].add((item['crate'],item['version'],item['sha256']))
    selected={k for k,v in queue.items() if v['batch'] in ('B07','B08','B09','B10','B11','B12')}
    check(selected=={'A-'+x for x in NOTES},'scope drift')
    check(Counter(queue[k]['batch'] for k in selected)==
          dict(B07=5,B08=6,B09=4,B10=6,B11=3,B12=6),'batch drift')
    output=[]
    for i in sorted(selected,key=lambda k:(queue[k]['batch'],k)):
        p,r,a,u=queue[i],routing[i],review[i],cases[i]
        ep,m,c=endpoints[i],materials[i],original[i]
        g=r['split_group']
        batch=p['batch']
        check(all(y['case_id']==ep['case_id'] for y in (r,a,u,m,c)),i)
        check(all(y['split_group']==g for y in (p,a,u,c)),i)
        check(all(a[y]==ep[y] for y in ('source_sha256','reference_sha256','reference_endpoint')),i)
        check((p['old'],p['reference'])==(ep['version'],ep['reference_endpoint']),i)
        check(r['route']=='evidence_review' and r['track']=='runtime' and
              r['eligible']=='no' and not a['approved'] and not a['hidden_regression_verified'],i)
        check(r['legal_pair']=='not_run' and r['target_pair_replay']=='not_run',i)
        flags=set(r['review_flags'].split('|'))
        check(flags==set(a['review_flags']),i)
        overlap,distinct=int(r['overlap_count']),int(r['distinct_control_count'])
        check(overlap==int(u['overlaps_entry']) and distinct==int(u['distinct_from_entries'])
              and distinct+overlap==int(u['functional_hashes']) and distinct>0,i)
        check((overlap>0)==('exclude_overlapping_control' in flags),i)
        v=views[i]
        check(len(v)==int(p['views'])==int(u['project_views'])==len({x['view_sha256'] for x in v}),i)
        for role in ('old','reference'):
            check(sum(x['binding']==role for x in v)==int(p[role+'_views'])==
                  int(r[role+'_project_views']),i)
        ok={x['binding'] for x in v if x['metadata']=='metadata_matched'}
        both={'old','reference'}<=ok
        check(both==bool(int(p['paired_metadata'])),i)
        check(len(missing[i])==int(p['missing']),i)
        others=sorted(k for k,val in routing.items() if val['split_group']==g and k!=i)
        inline=sum(x['manifest_evidence']=='inline_changed' for x in v)
        overrides={key for x in v for key in x['local_overrides'].split('|') if key}
        variant=sum(x['binding']=='variant' for x in v)
        control=f"排除 {overlap} 份同摘要材料，余 {distinct} 份待审。" if overlap else f"有 {distinct} 份与入口摘要不同的候选控制。"
        facts=[f"旧端已归属 {p['old_views']} 个视图，参考端 {p['reference_views']} 个。",control]
        if both:
            facts.append('两端各有元数据解析记录。')
        if not ep['fixed_version']:
            facts.append('只有验证端点，缺首次修复版本。')
        if others:
            facts.append('同组另有 '+'、'.join(others)+'。')
        if inline:
            facts.append(f'{inline} 个内联视图清单有改动。')
        if variant:
            facts.append(f'{variant} 个变体视图单列。')
        if overrides:
            facts.append(f'本地依赖覆盖 {len(overrides)} 个不同包名。')
        if missing[i]:
            facts.append(f'缺 {len(missing[i])} 个已锁定依赖版本。')
        if m['correction']=='pinned_jobs':
            facts.append('工程归属由历史作业补证。')
        unclear,action=NOTES[i[2:]]
        output.append(dict(batch=batch,a_id=i,finding=''.join(facts),unresolved=unclear,next_step=action,
            split_group=g,other_group_members='|'.join(others),reference_class_draft=a['reference_class'],
            entry_digests=u['entry_hashes'],exclude_overlapping=overlap,distinct_to_audit=distinct,
            source_yanked=ep['source_yanked'],endpoint_only=int(not ep['fixed_version']),
            paired_metadata=int(both),view_count=len(v),old_views=p['old_views'],reference_views=p['reference_views'],
            local_overrides=len(overrides),missing_registry_pins=len(missing[i]),input_screen=screens[i]['release'],
            scope='metadata_only'))
    check(len(missing['A-032']&missing['A-069'])==1,'shared pin drift')
    check(len(set().union(*(missing[k] for k in selected)))==113,'missing pin union changed')
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    opts=parser.parse_args()
    data=compare_scope()
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=list(data[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(data)
    content=buf.getvalue().encode('utf-8-sig')
    p=OUT/'cases.csv'
    if opts.write:
        p.write_bytes(content)
    check(p.read_bytes()==content,'scope table does not match evidence')
    print('B07-B12:',len(data),'cases,',len({x['split_group'] for x in data}),'groups')
    for key in ('view_count','paired_metadata','exclude_overlapping','distinct_to_audit',
                'missing_registry_pins','endpoint_only'):
        print(key,sum(x[key] for x in data))


if __name__=='__main__':
    main()

