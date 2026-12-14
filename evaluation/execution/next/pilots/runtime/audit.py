"""Read the two runtime pilot dossiers. No historical code or Rust is executed."""
import argparse
from collections import Counter
import csv
import io
import json
from pathlib import Path
import re

from normal import EX, HERE, IDS, PROFILES, inventory, rows, sha, packed, need

P5 = EX/'p5/v1-candidate.1'
HISTORY = EX/'p2/history/history.json'
REPORT = HERE/'receipts.json'
EXPECTED = '47d054d8b00e1a64441a884909acbcf571d4834ed77608faff8acd583182a4c6'


def check_runs(report, meta):
    endpoints,private,pub,files=meta
    need(report['tools']==pub[0]['tools'] and report['approvals']==report['target_runs']==0
         and report['miriflags']==report['rustflags']=='' and report['seed']=='default','settings')
    expected={(i,i+'-'+c,k,p) for i in IDS for c in ('P1','P2')
              for k in (['old','projection','reference'] if i=='A-062' else ['old','reference'])
              for p in PROFILES}
    seen=set()
    trees={}
    tests={}
    for r in report['rows']:
        i,c,k,p=(r[f] for f in ('a_id','scenario_id','side','profile'))
        key=i,c,k,p
        need(key in expected and key not in seen,'scope')
        seen.add(key)
        need(r['record_sha256']==sha(packed({x:y for x,y in r.items() if x!='record_sha256'})),'row drift')
        ep=endpoints[i]
        side='reference' if k=='reference' else 'old'
        a=next(x for x in private['rows'] if (x['a_id'],x['side'])==(i,side))
        b=next(x for x in pub if (x['a_id'],x['side'])==(i,side))
        need(r['archive_sha256']==a['archive_sha256']==b['archive_sha256']==ep[
            'reference_sha256' if side=='reference' else 'source_sha256'],'archive')
        need(r['version']==b['version'] and r['default_features']==b['default_features'] and
             r['features']==sorted(a['features']) and r['lock_sha256']==b['lock_sha256'],'build scope')
        client=b['control_sha256'] if c.endswith('P1') else a['test_sha256']
        need(client==r['client_sha256']==tests.setdefault(c,client),'client pin')
        need(trees.setdefault((i,side,'upstream'),r['upstream_tree_sha256'])==r['upstream_tree_sha256']
             and trees.setdefault((i,k,'build'),r['subject_tree_sha256'])==r['subject_tree_sha256']
             and (r['upstream_tree_sha256']!=r['subject_tree_sha256'])==(k=='projection'),'wrong root')
        need([s['stage'] for s in r['stages']]==['metadata','check','miri'],'phase order')
        for s in r['stages']:
            cmd=s['command']
            need(s['code']==0 and re.fullmatch('[0-9a-f]{64}',s['process_sha256']) and
                 '--offline' in cmd and '--locked' in cmd,'invalid stage')
            if s['stage']!='metadata':
                need(cmd[-4:]==['--bin','paired-control','--profile',p],'bad profile')
        need(r['stages'][-1]['output_matched'] is True,'semantic mismatch')
    need(seen==expected,'missing arms')
    need(len(report['visibility'])==len(files)==10,'view denominator')
    for x,y in zip(report['visibility'],files):
        need(x['a_id']==y['a_id'] and x['file_id']==y['file_id'] and x['original_sha256']==y['sha256']
             and x['export']=='withheld' and x['license_links_kept']==y['license_links'],'visibility')
        if x['a_id']=='A-074':
            need(x['original_sha256']==x['projected_sha256'],'license drift')


def recommendations(i,r,seq):
    if r=='target':
        return 'required_proposal', ('建议保留为必过目标。按配置核对正常完成与预期观察值。'
            if i=='A-062' else '建议保留为必过目标。须在预期客户端位置出现相应约束拒绝，区分构建失败。')
    if r=='profile_probe':
        return 'separate_profile','两种配置的旧端行为不一致，单列供复核，不作为正常对照或必过目标。'
    if r=='supplemental':
        return {1:('disputed','两端均异常。保留争议，先核定原契约与任务边界，暂不计入。'),
                2:('corroboration','仅一轮符合主目标的阶段差异。待核对与主目标的重合范围及相应主诊断。'),
                3:('disputed','两端均异常。单独核实是否属于同一修复责任，不将参考端当作通过。'),
                4:('not_discriminating','两端均正常。缺乏区分能力，未验证独立合法断言，保留为背景。')}[seq]
    return 'history_only','属于历史正常行为对照，保留原作用域，不与同一入口的新记录重复计数。'


def scenarios(history,source):
    by_key={}
    for case in history['cases']:
        i=case['a_id']
        need(case['track']=='runtime' and case['environment_as_recorded']['host']=='x86_64-unknown-linux-gnu'
             and case['default_features']==(i=='A-062'),'historical scope')
        for r in case['paired_scenarios']:
            key=f"{i}-H-{r['role']}-{r['scenario']:02}"
            ps=by_key.setdefault(key,{})
            need(r['profile'] not in ps,'duplicate profile')
            ps[r['profile']]=r
    need(len(by_key)==11,'historical scope')
    result=[]
    for x in source:
        i,k,role=x['a_id'],x['scenario_id'],x['role']
        need(x['scoring']=='no','approval')
        if x['origin']=='p2_history':
            ps=by_key.pop(k)
            need(set(ps)=={'debug','release'},'historical profile')
            f=ps['debug']
            need(k==f"{i}-H-{role}-{f['scenario']:02}",'historical identity')
            joined=' | '.join(f"{p} {r['old']}/{r['reference']} x{r['records_per_arm']}" for p,r in sorted(ps.items()))
            need(joined==x['observations'],'historical outcome drift')
            action,note=recommendations(i,role,f['scenario'])
            fresh='not_run'
        elif x['origin']=='baseline':
            action,note='baseline_only','原合法对照留作证据，不另立任务。'
            fresh='not_run'
        else:
            need(k in {i+'-P1',i+'-P2'},'client')
            action,note=('legal_proposal','拟作合法行为必过检查。保留完整正常结果与后续状态。') if k.endswith('P1') else (
                'regression_proposal','拟作评测端补充回归。与公开检查有部分重合，独立性待确认。')
            fresh='dev matched | release matched'
        result.append(dict(a_id=i,scenario_id=k,role=role,origin=x['origin'],prior=x['observations'],
            p52_old_reference=fresh,proposed_scope=action,reason=note,decision='hold',scoring='no'))
    need(not by_key and len({r['scenario_id'] for r in result})==len(result)==17,'scenario coverage')
    return result


def cases():
    return [
        dict(a_id='A-062',decision='hold',
             finding='两主目标分列，配置敏感比较单列。两种正常客户端在两配置、两端共 8 次通过，屏蔽视图另 4 次通过。未复验目标。',
             next_step='确认两个主目标的预期观察与配置范围，复核屏蔽后输入、相同环境的目标记录、候选补丁绑定及人工决定。',
             g1='建议两主场景均必过。附加比较保留为配置差异，不作正常行为证据。',
             g2='九份源码逐文件核对。临时屏蔽测试、示例与文档外引，行号不变。尚未审定最终诊断和可见内容。',
             g3='历史 Linux 两种配置均有成对目标记录。macOS 仅检验正常输入，不能替代目标同环境核验。',
             g4='两个客户端分别核对正常行为，公开断言覆盖符号复用、反查与表长。私有回归互补但独立性未签认。',
             g5='已核验清单、锁、实际路径及运行前后源码树。屏蔽副本不构成真实修复补丁的绑定。',
             g6='技术复核已记录。无正式批准记录。'),
        dict(a_id='A-074',decision='hold',
             finding='两主目标参考端均为编译拒绝，派生 01 和 03 两端异常。两种正常客户端在两配置、两端共 8 次通过。未复验目标。',
             next_step='核定两组拒绝的契约边界、两项争议场景及隐藏回归独立性，复核同环境目标记录与候选工作树后签认。',
             g1='保持运行期轨道。建议两主目标均必过。派生 01 和 03 争议，02 补充，04 无区分能力。',
             g2='唯一外链为许可证，保留原文，工作副本不变。待确认诊断及模型最终可见范围。',
             g3='区分旧端运行失败和参考端预期编译拒绝，退出码相同也须分阶段核对。目标仍仅有历史记录。',
             g4='公开对照验证首次写入、拒绝重复提交、取出和后续状态。私有正常回归互补，仅单线程，仍需独立确认。',
             g5='两端正常客户端的清单、锁、实际路径及运行前后源码树均已核，不代表实际修复绑定。',
             g6='技术复核已记录。无正式批准记录。')]


def render(path,values,write):
    out=io.StringIO(newline='')
    w=csv.DictWriter(out,fieldnames=list(values[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(values)
    b=out.getvalue().encode('utf-8-sig')
    if write:
        with path.open('xb') as f:f.write(b)
    need(path.read_bytes()==b,'derived table drift '+path.name)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--create',action='store_true')
    parser.add_argument('--compare',type=Path,help='compare the two approved clients in a separately generated report')
    args=parser.parse_args()
    need(sha(REPORT.read_bytes())==EXPECTED,'receipt pin')
    need(sha(HISTORY.read_bytes())=='2993254dbce0d2c13112a9a4d095115e133489d29218b0d45bd1faa73de4213a','history pin')
    source=P5/'scenarios.csv'
    need(sha(source.read_bytes())=='5bdd6185ab52ea1101cd888d83ff23093ad7366ff64bfd68f5762db0c99c1d3f','P5 scope')
    report=json.loads(REPORT.read_bytes())
    check_runs(report,inventory())
    if args.compare:
        need(report==json.loads(args.compare.read_bytes()),'repeat mismatch')
    for name,values in [('cases',cases()),('scenarios',scenarios(json.loads(HISTORY.read_bytes()),rows(source))),
                        ('visibility',report['visibility'])]:
        render(HERE/(name+'.csv'),values,args.create)
    print('2 held runtime pilots, 17 logical scenarios, 20 normal observations, 0 fresh target runs.')


if __name__=='__main__':
    main()
