"""Reconcile public release bindings and optionally verify private dep-info and reference archives."""
import argparse
from itertools import product
from pathlib import Path, PurePosixPath
import tempfile
from binding import (ARMS, HERE,IDS,PROFILES,ROOT,STORE,catalog,delta_for,inputs,json,
                     need,pin,public,sha,table)

SNAPSHOT='0ce89cf9c2b3fdf205de2732c08547caee963303c8c9edcf4620427a30ec2042'
PROGRAM='d66341ea31b846bf28b8a18c3583d3e4bc7eef44cebb110b0d39d90df49731a6'


def hashpin(value):
    return isinstance(value,str) and len(value)==64 and all(x in '0123456789abcdef' for x in value)


def key(row):
    return tuple(row[k] for k in ['a_id','scenario_id','profile','arm'])


def verify(doc):
    tasks,prior,tools,history=catalog()
    need(doc['tools']==tools and doc['scope']=='release_maintenance_legal_only'
         and doc['target_runs']==doc['method_patch_runs']==doc['admissions']==0,'scope')
    rows={key(r):r for r in doc['rows']}
    want={(i,i+'-'+c,p,a) for i,c,p,a in product(IDS,('P1','P2'),PROFILES,ARMS)}
    need(set(rows)==want and len(rows)==len(doc['rows']),'client matrix')
    manifests={x['a_id']:x for x in doc['changes']}
    need(len(doc['changes'])==len(manifests)==len(IDS) and set(manifests)==set(IDS),'missing package')
    summaries=[]
    for i,t in sorted(tasks.items()):
        change=manifests[i]
        need(hashpin(change['patch_sha256']) and change['old_archive_sha256']==t['source_sha256']
             and change['reference_archive_sha256']==t['reference_sha256'] and
             change['old_tree_sha256']!=change['result_tree_sha256'] and
             all(type(change[k]) is int and change[k]>0 for k in ['old_files','result_files','operations']),
             'change scope')
        for client,profile in product(('P1','P2'),PROFILES):
            sid=i+'-'+client
            group={a:rows[i,sid,profile,a] for a in ARMS}
            for arm,r in group.items():
                ref=arm!='old'
                p=prior[sid,'reference' if ref else 'old',profile]
                need(r['matched'] is True and r['receipt_sha256']==pin({k:v for k,v in r.items()
                                                                  if k!='receipt_sha256'}),'receipt')
                need(r['prior_record_sha256']==p['record_sha256'] and all(
                     r[k]==p[k] for k in ['archive_sha256','version','client_sha256']),'client or release pin')
                need(r["initial_tree_sha256"]==change['result_tree_sha256' if arm=='reference' else 'old_tree_sha256']
                     and r["compiled_tree_sha256"]==change["result_tree_sha256" if ref else "old_tree_sha256"]
                     and r["compiled_tree_sha256"]==p["subject_tree_sha256"]
                     and r["patch_sha256"]==(change["patch_sha256"] if arm=='maintenance' else None),'tree binding')
                need(r['environment_sha256']==pin(dict(tools=tools,seed='default',profile=profile,
                        features=p['features'],offline=True,miriflags='',rustflags='')),'environment')
                graph=pin([t['crate'],p['version'],p['features'],p['lock_sha256'],
                           p['manifest_sha256'],'paired-control','../subject'])
                need(r['dependency_graph_sha256']==graph,'graph')
                need(hashpin(r['check_inputs_sha256']) and r['miri_inputs_sha256']==r['check_inputs_sha256']
                     and type(r["compiler_inputs"]) is int and r['compiler_inputs']==(9 if i=='A-062' else 1),
                     'compiler consumption')
                need([s['stage'] for s in r['stages']]==['metadata','check','miri'] and
                     all(step['exit_code']==0 and step['process_sha256']==p0['process_sha256']
                         and step['warning_count']==p0['warnings'] for step,p0 in zip(r['stages'],p['stages'])),
                     'process observation')
            need(len({r['environment_sha256'] for r in group.values()})==1 and
                 len({r['client_sha256'] for r in group.values()})==1,'unpaired')
            need(group['old']['check_inputs_sha256']!=group['reference']['check_inputs_sha256'] and
                 group['old']['dependency_graph_sha256']!=group['reference']['dependency_graph_sha256'],
                 'stale dependency')
            need(all(group['maintenance'][k]==group['reference'][k] for k in
                 ('version','archive_sha256','check_inputs_sha256','miri_inputs_sha256','dependency_graph_sha256',
                  'stages','compiled_tree_sha256','client_sha256')),'maintenance drift')
        hist=history[i]
        scope=[r for r in hist['paired_scenarios'] if r['role']=='target']
        expect='normal' if i=='A-062' else 'compile_rejection'
        need(all(row['records_per_arm']==2 and row['old']=='runtime_ub' and row['reference']==expect
                 for row in scope) and {(r['scenario'],r['profile']) for r in scope}==set(product((1,2),('debug','release'))),
             'historical matrix')
        summaries.append(dict(a_id=i,decision="hold",
            finding="两套正常客户端分别按 dev 与 release 核对旧包、应用维护变更后的旧工作树和参考包。12 条均通过，第二轮独立复建一致。",
            next_step=("复核屏蔽视图、主场景同配置证据及私有补充观察的独立性，保留配置探针单独判定。" if i=="A-062" else
                       "逐一确认两项争议范围、预期拒绝和兼容性约束，核实同配置目标及独立补充观察。")+
                       "补真实候选补丁绑定和正式复核。",
            g3=("历史 Linux 主目标旧端运行异常、参考端正常。" if i=="A-062" else
                "历史 Linux 主目标旧端运行异常、参考端编译拒绝，须区分失败阶段。")+
                "本轮 macOS 的正常客户端按配置配对，目标同环境证据仍待补。",
            g5="发行维护变更、完整树和编译器实际引用已核。每次 check 和 Miri 均核对 "+
               str(9 if i=="A-062" else 1)+" 份库输入。缺待评方法的真实候选补丁与目标结果绑定。",
            old_version=t['version'],reference_endpoint=t['reference_endpoint'],
            paired_profiles=4,arm_observations=12,matched=12,independent_rebuilds=1,
            target_runs=0,method_patch_runs=0,patch_sha256=change['patch_sha256']))
    return table(summaries)


def verify_private(doc,reference,rounds):
    tasks,_,_,_=catalog()
    _,_,_,_,unpack,_,_,_=inputs()
    with tempfile.TemporaryDirectory() as tmp:
        inventories={}
        for t,change in zip(sorted(tasks),doc['changes']):
            before,after,_,delta=delta_for(tasks[t],reference,Path(tmp).resolve()/t,unpack)
            need(delta==change,'maintenance file digest')
            inventories[t]=(before,after)
        for folder in rounds:
            need((folder/'redacted.json').read_bytes()==public(doc),'rerun mismatch')
            entries=json.loads((folder/'inputs.json').read_bytes())
            per_key={key(row):row['files'] for row in entries}
            need(len(entries)==len(per_key)==len(doc['rows']),'dep-info count')
            for r in doc['rows']:
                consumed=per_key[key(r)]
                files=inventories[r['a_id']][r['arm']!='old']
                need('src/lib.rs' in consumed and len(consumed)==r['compiler_inputs'] and
                     all(path in files and files[path]==digest for path,digest in consumed.items()) and
                     pin(consumed)==r['miri_inputs_sha256']==r['check_inputs_sha256'],'dep-info provenance')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--reference',type=Path,default=ROOT/'reference')
    p.add_argument('--rounds',nargs='+',type=Path)
    p.add_argument('--create',action='store_true')
    a=p.parse_args()
    raw=(HERE/'receipts.json').read_bytes()
    need(sha(raw)==SNAPSHOT and sha((HERE/'binding.py').read_bytes())==PROGRAM,'record or command drift')
    doc=json.loads(raw)
    derived=verify(doc)
    if a.rounds:
        need(len(set(p.resolve() for p in a.rounds))==len(a.rounds),'duplicate rerun')
        verify_private(doc,a.reference,a.rounds)
        print(len(a.rounds),'rounds verified against both release pairs and dep-info.')
    output=HERE/'cases.csv'
    if a.create:
        with output.open('xb') as f:f.write(derived)
    need(derived==output.read_bytes(),'pilot report changed')
    print('24 maintenance observations checked, two cases held, zero target runs or approvals.')


if __name__=='__main__':
    main()
