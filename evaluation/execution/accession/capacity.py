"""Conditional arithmetic for the actual A120 roster. No eligibility, group decisions or task counts are written."""
from register import *
from itertools import combinations
import closing,worklists as wl
from historic_roles import FOCUS
from transitions import recheck

LOST=set(cohort(57))
OLD_RUNS=keyed(view(65,'roles.csv'),ids=set(FOCUS))
BY_GROUP={k:set(v['members'].split())for k,v in GROUPS.items()}
SOFT=set(wl.ART)
PREVIOUS=view(64,'summary.json')
def ceiling(missing,groups,nonrepresentatives):
    require(missing<=IDS and groups<=BY_GROUP.keys()and nonrepresentatives<=IDS,'invalid conditional scope')
    impacted=missing|nonrepresentatives|set().union(*(BY_GROUP[k]for k in groups))
    return len(IDS-impacted)

def subsets(pool):
    for n in range(len(pool)+1):
        for choice in combinations(sorted(pool),n):yield set(choice)

def scenarios():
    candidates={BASE[i]['group']for i in FOCUS}
    require(len(FOCUS)==5 and len(candidates)==5 and all(BY_GROUP[g]=={g}for g in candidates)
          and not LOST&set(FOCUS)and len(LOST)==6,'conditional identities')
    cells=defaultdict(set)
    totals=Counter()
    for restored in subsets(LOST):
        for excluded in subsets(candidates):
            num=ceiling(LOST-restored,excluded,set())
            cells[len(restored),len(excluded)].add(num)
            totals[len(restored),len(excluded)]+=1
    result=[]
    require(sum(totals.values())==2048 and len(cells)==42,'conditional coverage')
    for (r,k),outcomes in sorted(cells.items()):
        bound,=outcomes
        require(bound==114+r-k,'unexpected non-additive overlap')
        result.append({'假设恢复并可独立计分的缺件题数':r,'假设另有多少个关联组不能计分':k,'对应编号组合数':totals[r,k],
          '条件上限':bound,'距114仍需独立代表':max(0,114-bound),'距120仍需独立代表':120-bound,
          '性质':'仅测算，未发生任何批准或排除'})
    return result

def note65(i):
    if i not in OLD_RUNS:return ''
    d=OLD_RUNS[i]
    return (f"早期 {d['old_identities']} 个标识。{d['rows']} 行中有 {d['iterations']} 行记录迭代，"
            f"{d['skipped']} 行跳过，{d['no_iteration']} 行无迭代。需核实际输入、方法版本及后续选模或调优用途")

def board(cards,cells):
    updated=wl.web(cards).decode()
    updated=updated.replace('"用途关联","缺原入口"','"用途关联","历史评测","缺原入口"')
    require(updated.count('"历史评测"')==len(FOCUS)+1,'missing role tab')
    widget=(HERE/'conditions.html').read_text(encoding='utf-8')
    require(widget.count('__VALUES__')==1 and 'https:' not in widget and 'src=' not in widget,'unbound widget')
    grid=[int(r['条件上限'])for r in cells]
    widget=widget.replace('__VALUES__',json.dumps(grid,separators=(',',':')))
    require(updated.count('<nav id="tabs"')==1,'missing placement')
    return updated.replace('<nav id="tabs"',widget+'\n<nav id="tabs"').encode()

def role_table():
    roles=[
      ('研究与方法负责人','组内用途',IDS,'方法版本、使用时段、各成员接触范围、原始用途证据','核完一个完整组即可重算其成员范围'),
      ('评测组织','资格与交接',IDS,'权限原件及独立核实的摘要、回避和撤回状态','技术与用途条件满足后按实际受控交接登记'),
      ('独立复核人','逐题技术裁定与决定',IDS,'对照当前范围、六项依据和原始凭据的独立决定','逐组生效。先核三个单题组'),
      ('研究与方法负责人','早期实验关联',set(FOCUS),'旧输入、相关评测版本和时间，与调优、选模及检索的关系','区分前期评测与实际开发用途，逐成员认证'),
      ('采集归档方','补入口原件',LOST,'原批次、非空入口、原工程与版本、原描述及摘要绑定','找回一题就按该原编号复核'),
      ('采集归档方','目标登记',{i for i,r in wl.CURRENT.items()if r['registered_targets']=='0'},
          '与原题身份、来源相符的真实目标登记及原始依据','有登记后再核配置和两端回执'),
      ('授权评测方','同配置目标回执',IDS-set(wl.COMPILE),'原编号、两端版本、有效配置和逐项对照回执','逐题核 G3 与 G4'),
      ('工程维护方','单题维护和校准',IDS-set(wl.COMPILE),'单题改动来源、实际工作树和读入证据、校准回执','逐题核 G5'),
      ('行为复核人','行为争议',set(wl.BEHAVIOR),'合法前提、允许的结果、相反观察的适用范围','逐题明确并复核受影响记录'),
      ('可见范围复核人','文件待核',IDS-SOFT,'按序号核定代码、宏、许可、输入和可见边界','不确定文件继续保留，完整副本仍需独立审定')]
    output=[]
    for role,subject,ids,need,when in roles:
        output.append({'责任角色':role,'办理事项':subject,'原编号数':len(ids),'隔离组数':len({BASE[i]['group']for i in ids}),
           '最低材料':need,'恢复条件':when,'原编号按当前优先顺序':' '.join(i for i in PLAN if i in ids)})
    require([d['原编号数']for d in output]==[120,120,120,5,6,80,116,116,17,11],'role inventory mismatch')
    return output

def current():
    d=closing.snapshot()
    entries,report=recheck()
    require(d==view(64,'double-build.json')and report==view(63,'summary.json') and
            table(entries)==(out(63)/'snapshot.csv').read_bytes(),'new evidence must be reviewed')
    return report

def render(live_cut):
    require(live_cut==view(63,'summary.json')and not live_cut['current_authority_applied']and
        not live_cut['proposed_authorized']and not live_cut['changed_scope']and
        PREVIOUS['frozen']==0 and PREVIOUS['approved']==0,'historical coverage changed')
    by=keyed(view(64,'status.zh.csv'),'原编号',ids=IDS)
    raw=keyed(view(64,'final.csv'),ids=IDS)
    cards=[];status=[];ledger=[]
    for i in PLAN:
        a=by[i].copy()
        card=wl.details(i)
        comment=note65(i)
        if comment:
            require(card['group']==i and i not in LOST and '用途关联'in card['tags'],'unresolved membership')
            card['tags'].append('历史评测')
            card['history']=comment+'。'+card['history']
        cards.append(card)
        a.update({'旧评测记录联查':comment,'历史角色索引':'accession/P5.65/roles.csv'if comment else '',
            '归属与收件条件':'accession/P5.66/roles.zh.csv'})
        status.append(a)
        ledger.append(dict(**raw[i],historic_eval_link=bool(comment),
           historic_iteration_rows=OLD_RUNS[i]['iterations']if comment else '',
           historical_role_verified_for_present_use=False))
    scenarios_table=scenarios();roles=role_table()
    cases=keyed(status,'原编号',ids=IDS)
    require(len(set(x['隔离组']for x in cases.values()))==109 and all(
        d['正式冻结']==d['可送审']=='否'and d['实际交接']=='无'and d['独立决定']=='未签暂缓'
        and (d['技术预检']=='通过')==(i in wl.COMPILE)and int(d['受控副本文件数'])==int(raw[i]['files'])
        and int(d['待核文件数'])==int(raw[i]['unresolved']) and
        all((EX/v).is_file()for k,v in d.items()if k.endswith('索引')and v)for i,d in cases.items()),
        'publication count or links changed')
    summary=dict(PREVIOUS,stage='P5.66',reference_date='2026-12-16',historic_eval_links=list(OLD_RUNS),
        confirmed_usage_exclusions=0,conditional_cells=len(scenarios_table),conditional_combinations=sum(
            x['对应编号组合数']for x in scenarios_table),confirmed_merged_ids=0,first_release_pending=True,
        signed_usage_members=0,authenticated_handoffs=0,authenticated_decisions=0,
        official_published=False,scope_digest=live_cut['candidate_scope_digest'],
        first_groups=['A-119','A-075','A-082'],cross_track_group='A-061',runtime_priority=['A-076','A-027'])
    require(summary['conditional_maximum']==ceiling(LOST,set(),set())and
        all(i in wl.COMPILE and BY_GROUP[i]=={i}for i in summary['first_groups'])and
        BY_GROUP[summary['cross_track_group']]=={'A-061','A-078','A-094'} and
        set(summary['runtime_priority'])=={i for i in wl.FOCUS if int(raw[i]['registered_targets'])and i in SOFT},
        'front group drift')
    return {'summary.json':encoded(summary),'recheck.json':encoded(live_cut),'cases.csv':table(ledger),
        'status.zh.csv':wl.clean_table(status),'roles.zh.csv':wl.clean_table(roles),
        'scenarios.zh.csv':wl.clean_table(scenarios_table),'index.html':board(cards,scenarios_table)}
if __name__=='__main__':
    arg=flags()
    save(66,render(current()if arg.private else view(66,'recheck.json')),arg.create)
    print('verified',len(PLAN),'cases,',len(GROUPS),'groups, frozen',view(66,'summary.json')['frozen'])
