"""Read every archived observation of 15 disputed controls, including superseded trials. Never replays diagnostics."""
from core import *
from itertools import product
import argparse

STAGE=OUT/'P5.45'
REVIEW={
 'A-036':('接口适配','公开正常观察在两端匹配，私有断言两次在参考端不符','分别核定时效前提、两端接口语义与查询状态变化'),
 'A-097':('构建与行为分列','两端主工程均未运行。补充工程两类客户端均保留诊断','核实构建来源和共同依赖，先确定正常契约再裁定允许结果'),
 'A-115':('依赖来源','首次有接口编译差异，修订后一类正常观察匹配，另一类有单侧诊断','核实原工程实际依赖版本、读取范围和正常行为范围'),
 'A-037':('覆盖收窄','早期有单侧诊断与编译差异，后续两轮只验证缩小后的观察','核实原用途与后续功能对照的差别'),
 'A-043':('覆盖收窄','早期不同角色有编译、终止及行为差异，后续元数据对照一致','明确允许读取的范围，不能从元数据推断其他操作'),
 'A-058':('覆盖收窄','首轮一类观察在两端均有诊断，后续观察对象不同','分别审核两场景与转换、持有结束的对应关系'),
 'A-063':('双方诊断','首轮四项都有诊断，历史存在多个变体','分开 18 个视图与同组另一题的版本，不按工程数计分'),
 'A-001':('单侧分歧','两类对照均见单侧分歧，存在接口适配，原两端无共同入口摘要','补原工程及入口的逐轮绑定，先审适配范围'),
 'A-071':('单侧分歧','两类对照均见单侧分歧，保留一次完整比较','核正常行为前提及归档入口与控制标签的关系'),
 'A-108':('角色分歧','一类观察两端均有诊断，另一类两端通过','两类对照须逐项裁定，不能互相替代'),
 'A-083':('双方诊断','两类观察在双方均有诊断','确认正常用法、资源状态及适用性后再定范围'),
 'A-016':('单侧分歧','两类观察均见单侧分歧，候选参考端仅复核元数据','审核多入口、原参考工程及正常行为的对应关系'),
 'A-023':('单侧分歧','适配后保留单侧分歧','先核版本与返回类型适配，再审对照前提'),
 'A-046':('角色分歧','首轮公开对照两端通过，另一类都有诊断','分别审查入口分工和私有回归是否适用'),
 'A-050':('双方诊断','两端两类观察都有诊断，依赖有本地替换','核历史本地替换和异常契约，保留元数据结论')
}

def collect(private):
    selected=set(members(45))
    base=MAC/'batches'
    items=[]
    for filename,label in [('observations','primary'),('prior','earlier'),('supplementary','supplement')]:
        for p in sorted(base.glob('P5.*/'+filename+'.csv')):
            for row in load(p):
                i=row['a_id']
                if i not in selected:continue
                role=row['role']
                side=row['side']
                run=row['run']
                require(side in ('old','reference') and role in ('public','private') and
                        re.fullmatch('[a-z0-9]+',run),'unsafe labels')
                if label=='supplement':
                    require(i=='A-097' and row['observation']=='held_diagnostic','unexpected supplemental record')
                    evidence=row['receipt']
                    result='supplemental_diagnostic'
                    if private:
                        d=PRIVATE/'secondary'/run/i/side
                        record=load(d/'receipt.json')
                        r=record['results'][role]
                        require(fingerprint(r)==evidence and record['a_id']==i and record['side']==side
                            and r['compile']==0 and r['run']!=0 and r['stderr']==sha((d/(role+'-run.stderr')).read_bytes())
                            and r['stdout']==sha((d/(role+'-run.stdout')).read_bytes()),'changed supplemental evidence')
                else:
                    if private:
                        from observations import inspect
                        matches=[r for r in inspect(i,run,side,fingerprint(load(MAC/'environment.json'))) if r['role']==role]
                        require(len(matches)==1 and {k:str(v) for k,v in matches[0].items()}==row,'changed observation')
                    evidence=row['evidence_sha256']
                    value=row['miri']
                    require((value=='not_run')==(row['compile']!='pass') and row['metadata']=='pass','invalid phase assignment')
                    if value=='failed' and private:
                        d=PRIVATE/'normal'/run/i/side
                        data=(d/(role+'-miri.stderr')).read_bytes()
                        if b'panicked' in data:result='unexpected_termination'
                        elif b'Undefined Behavior' in data:result='interpreter_diagnostic'
                        else:raise ValueError('unclassified prior observation')
                    elif value=='failed':result='needs_private_label'
                    else:result={'pass':'pass','assertion':'assertion_difference','not_run':'compile_blocked'}[value]
                items.append(dict(a_id=i,batch=ROSTER[i]['batch'],prior_phase=p.parent.name,sequence=label,run=run,
                    side=side,role=role,compile=row['compile'],classification=result,
                    adapted=row.get('adapted','separate'),evidence=evidence,admission='pending'))
    return sorted(items,key=lambda q:(members(45).index(q['a_id']),q['run'],q['side'],q['role']))

def render(observations):
    public=collect(False)
    require(len(public)==len(observations) and set(REVIEW)==set(members(45)),'missing case')
    for v,r in zip(public,observations):
        if v['classification']=='needs_private_label':
            require(r['classification'] in ('unexpected_termination','interpreter_diagnostic'),'unsupported diagnostic class')
            v['classification']=r['classification']
        require(v==r,'observation mapping changed')
    details=[]
    comparisons=[]
    for i in members(45):
        part=[r for r in observations if r['a_id']==i]
        require(part,'unaccounted dispute '+i)
        runs=sorted({r['run'] for r in part})
        split=Counter()
        for name in runs:
            block=[r for r in part if r['run']==name]
            group=block[0]['sequence']
            require(len(block)==4 and {(c['side'],c['role'])for c in block}==
                set(product(['old','reference'],['public','private'])) and all(c['sequence']==group for c in block),
                'omitted opposed evidence')
            for role in ('public','private'):
                x=keyed([t for t in block if t['role']==role],'side')
                old=x['old']['classification']
                ref=x['reference']['classification']
                label=('compile_incomplete' if 'compile_blocked' in (old,ref) else 'both_pass' if old==ref=='pass' else
                    'both_nonpassing' if 'pass' not in (old,ref) else 'one_side_only')
                split[label]+=1
                comparisons.append(dict(a_id=i,run=name,role=role,sequence=group,old=old,reference=ref,
                                        comparison=label,formal_credit=0))
        kind,note,next_step=REVIEW[i]
        require(any(r['classification']!='pass' for r in part),'not a disputed case')
        if kind=='覆盖收窄':
            require(OLD[i]['narrow']=='True' and all(r['classification']=='pass' for r in part if r['sequence']=='primary')
               and sum(r['sequence']=='primary' for r in part)==8,'missing narrow boundary')
        if kind in ('双方诊断','单侧分歧','角色分歧'):
            require(len(runs)==1 and part[0]['sequence']=='earlier','unplanned repeat')
            require((kind!='双方诊断' or split['both_nonpassing']==2) and
                    (kind!='单侧分歧' or split['one_side_only']==2) and
                    (kind!='角色分歧' or split['both_nonpassing']==split['both_pass']==1),'inconsistent comparison')
        details.append(dict(a_id=i,batch=ROSTER[i]['batch'],issue=kind,rounds=len(runs),
            observations=len(part),both_pass=split['both_pass'],both_nonpassing=split['both_nonpassing'],
            compile_incomplete=split['compile_incomplete'],one_side_only=split['one_side_only'],
            measured=note,needed=next_step,proof=fingerprint(part),independent_decision='absent',disposition='hold'))
    summary=dict(cases=len(details),observations=len(observations),comparisons=len(comparisons),
        per_class=Counter(r['classification'] for r in observations),per_comparison=Counter(r['comparison']for r in comparisons),
        per_sequence=Counter(r['sequence'] for r in observations),unresolved=len(details),
        complete=0,new_runs=0,approved=0,frozen=0)
    return {'observations.csv':table(observations),'comparisons.csv':table(comparisons),
        'review.csv':table(details),'summary.json':encoded(summary)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',action='store_true')
    p.add_argument('--create',action='store_true')
    a=p.parse_args()
    require(a.private or not a.create,'controlled evidence required')
    trans=collect(True) if a.private else load(STAGE/'observations.csv')
    output(45,render(trans),a.create)
    print(load(STAGE/'summary.json'))
