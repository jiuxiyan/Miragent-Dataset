"""P5.7: two fixed maintenance releases, three isolated arms, approved normal clients only."""
from collections import Counter
from hashlib import sha256
import argparse
import csv
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
EX=HERE.parents[1]
E=EX.parent
ROOT=E.parent
P52=EX/"next/pilots/runtime"
STORE=ROOT.parent/"Miragent-A120-private"
IDS=("A-062","A-074")
ARMS=("old","maintenance","reference")
PROFILES=("dev","release")
FILES={
    P52/'normal.py':'258e1da5f7a3ece02919f3c46cad4a67ae295a4db1e7db0b75ddea2641400d56',
    P52/'receipts.json':'47d054d8b00e1a64441a884909acbcf571d4834ed77608faff8acd583182a4c6',
    EX/'p2/history/history.json':'2993254dbce0d2c13112a9a4d095115e133489d29218b0d45bd1faa73de4213a',
    EX/'next/v1-candidate.2/tasks.csv':'09c6eac26992d3ca6a289b436db4c4107d38e623ebd39c6ec888a15084bb69d6',
    EX/'next/v1-candidate.2/scenarios.csv':'5e26a7fb008bc9c6835cf6c29463c1673741cd57d7e9e4e8941dbe5bcdc5285a',
    EX/'P5-PILOT-SCOPE.csv':'384d6596c9ec28e129cc42c9eb40410f07ae79b0ac276ddd4bc497409268395d',
}


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def sha(data):
    return sha256(data).hexdigest()


def enc(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()


def pin(obj):
    return sha(enc(obj))


def public(obj):
    return (json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode()


def table(rows):
    s=io.StringIO(newline='')
    w=csv.DictWriter(s,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    return s.getvalue().encode('utf-8-sig')


def select(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return [r for r in csv.DictReader(f) if r['a_id'] in IDS]


def catalog():
    for file,digest in FILES.items():
        need(not file.is_symlink() and sha(file.read_bytes())==digest,'pinned input drift '+file.name)
    tasks={r['a_id']:r for r in select(EX/'next/v1-candidate.2/tasks.csv')}
    scenes={r['scenario_id']:r for r in select(EX/'next/v1-candidate.2/scenarios.csv')}
    scope=select(EX/'P5-PILOT-SCOPE.csv')
    need(len(scope)==len(scenes)==17 and {r['scenario_id'] for r in scope}==set(scenes),'pilot scope')
    for r in scope:
        need(all(r[k]==scenes[r['scenario_id']][k] for k in ('a_id','role','origin')),'role binding')
    p52=json.loads((P52/'receipts.json').read_bytes())
    prior={(r['scenario_id'],r['side'],r['profile']):r for r in p52['rows'] if r['side']!='projection'}
    need(len(prior)==16 and p52['target_runs']==p52['approvals']==0,'baseline')
    hist=json.loads((EX/'p2/history/history.json').read_bytes())
    history={r['a_id']:r for r in hist['cases']}
    for i in IDS:
        t=tasks[i]
        h=history[i]
        need(h['old_version']==t['version'] and h['reference_version']==t['reference_endpoint'] and
             h['default_features']==(i=='A-062') and t['track']=='runtime','archived identity')
        need(h['environment_as_recorded']['host']=='x86_64-unknown-linux-gnu' and
             'host: aarch64-apple-darwin' in p52['tools']['rustc'],'platform labels')
        need(len([x for x in h['paired_scenarios'] if x['role']=='target'])==4,'target history')
        for tag,role in (('P1','legal_control'),('P2','private_regression')):
            need(scenes[i+'-'+tag]['role']==role,'non-client input')
    return tasks,prior,p52['tools'],history


def inventory(folder):
    result={}
    for f in folder.rglob('*'):
        need(not f.is_symlink(),'symlink')
        if f.is_file():
            result[f.relative_to(folder).as_posix()]=sha(f.read_bytes())
    need('Cargo.toml' in result and 'src/lib.rs' in result,'subject identity')
    return result


def release_delta(before,after):
    # Only evaluator-owned disposable copies of the four checksum-pinned archives reach this function.
    a,b=inventory(before),inventory(after)
    operations=[]
    for k in sorted(set(a)|set(b)):
        if a.get(k)==b.get(k):
            continue
        content=(after/k).read_bytes() if k in b else None
        operations.append((k,a.get(k),content))
    need(operations,'identical revisions')
    return a,b,operations


def patch_digest(ops):
    # Exact framed full-file replacements. Never persist payload, raw file paths or text.
    h=sha256(b'miragent-maintenance-overlay-v1\x00')
    for name,prior,content in ops:
        key=enc([name,prior,None if content is None else len(content)])
        h.update(len(key).to_bytes(8,"big"))
        h.update(key)
        if content is not None:h.update(content)
    return h.hexdigest()


def apply_in_memory(subject,before,after,ops):
    need(inventory(subject)==before,'wrong initial tree')
    seen=set()
    for key,old,data in ops:
        p=subject/key
        need(key not in seen and p.resolve()==p and subject in p.parents and
             p.relative_to(subject).as_posix()==key and old==before.get(key),'unexpected member')
        seen.add(key)
        if old is not None:
            need(p.is_file() and sha(p.read_bytes())==old,'preimage')
        else:
            need(not p.exists(),'preexisting added file')
        if data is None:
            need(key not in after and old is not None,'wrong deletion')
            p.unlink()
        else:
            need(sha(data)==after.get(key),'wrong replacement')
            p.parent.mkdir(exist_ok=True,parents=True)
            p.write_bytes(data)
    need(inventory(subject)==after,'incomplete application')


def compiler_inputs(cwd,name,tree,miri):
    # Distinct compiler invocations emit separate Makefile-style metadata rules.
    folder=cwd/'target'
    subject=cwd.parent/'subject'
    records=[]
    for path in folder.rglob('*.d'):
        if path.stem.split('-')[0]!=name or ('miri' in path.relative_to(folder).parts)!=miri:
            continue
        for line in path.read_text().splitlines():
            target,sep,inputs=line.partition(': ')
            if not sep or not target.endswith('.rmeta'):
                continue
            seen={}
            for part in inputs.split():
                f=(cwd/part).resolve()
                need(subject in f.parents and f.is_file(),'foreign compiler input')
                member=f.relative_to(subject).as_posix()
                need(sha(f.read_bytes())==tree.get(member),'compiler input drift')
                seen[member]=tree[member]
            need('src/lib.rs' in seen,'missing subject')
            records.append(seen)
    need(len(records)==1,'no unique compiler record')
    return records[0]


def command(args,cwd,env):
    p=subprocess.run(args,cwd=cwd,env=env,text=True,capture_output=True,timeout=180)
    need(p.returncode==0,'unexpected command status in legal check')
    return p


def inputs():
    sys.path.insert(0,str(P52))
    import normal
    ep,priv,pub,_=normal.inventory()
    sys.path.insert(0,str(E))
    from positive_pair import prepare,guard,META
    from reference_controls import unpack
    return normal,prepare,guard,META,unpack,ep,priv,pub


def archives(t,reference):
    i=t['a_id']
    name=t['crate']
    old=ROOT/'Miragent-A120/cases'/i/'source'/(name+'-'+t['version']+'.crate')
    new=reference/(name+'-'+t['reference_endpoint']+'.crate')
    return old,new


def delta_for(t,ref,folder,unpack):
    a,b=archives(t,ref)
    left,right=folder/'before',folder/'after'
    unpack(a,t['source_sha256'],left)
    unpack(b,t['reference_sha256'],right)
    before,after,ops=release_delta(left,right)
    patch=patch_digest(ops)
    apply_in_memory(left,before,after,ops)
    return before,after,ops,dict(a_id=t['a_id'],patch_sha256=patch,
        old_archive_sha256=t['source_sha256'],reference_archive_sha256=t['reference_sha256'],
        old_tree_sha256=pin(before),result_tree_sha256=pin(after),old_files=len(before),
        result_files=len(after),operations=len(ops))


def trial(tmp,t,arm,stage,ref,prior,client_info,env,tools,prepare,guard,meta,proof):
    before,after,ops,delta=stage
    old,new=archives(t,ref)
    i=t['a_id']
    name=t['crate']
    arm_old=arm=='old'
    use_prior=arm!='reference'
    code,expected=client_info
    sid,profile=prior['scenario_id'],prior['profile']
    parent=tmp/i/sid/profile
    client=prepare(parent,arm,t['version' if use_prior else 'reference_endpoint'],
            old if use_prior else new,t['source_sha256' if use_prior else 'reference_sha256'],i=='A-062',code)
    subject=client.parent/'subject'
    root=client.parent
    before_apply=pin(inventory(subject))
    if arm=='maintenance':
        apply_in_memory(subject,before,after,ops)
        lock=client/'Cargo.lock'
        previous=lock.read_text()
        needle='version = "'+t["version"]+'"'
        need(previous.count(needle)==1,'lock update')
        lock.write_text(previous.replace(needle,'version = "'+t['reference_endpoint']+'"'))
    subject_state=before if arm_old else after
    need(inventory(subject)==subject_state and pin(subject_state)==prior["subject_tree_sha256"],'input mismatch')
    def verify_files():
        need(inventory(subject)==subject_state and sha((client/'src/main.rs').read_bytes())==prior['client_sha256']
             and sha((client/'Cargo.toml').read_bytes())==prior['manifest_sha256']
             and sha((client/'Cargo.lock').read_bytes())==prior['lock_sha256'],'changed subject or client')
    verify_files()
    version=t['version' if arm_old else 'reference_endpoint']
    cmds=[meta]+[head+['--offline','--locked','--quiet','--bin','paired-control','--profile',profile]
                 for head in (['cargo','check'],['cargo','miri','run'])]
    need([s['command'] for s in prior['stages']]==cmds,'prior launch mismatch')
    stages=[]
    files=[]
    for step,cmd in zip(('metadata','check','miri'),cmds):
        p=command(cmd,client,env)
        verify_files()
        if step=='metadata':
            md=json.loads(p.stdout)
            guard(md,client,name,version)
            node=next(z for z in md['resolve']['nodes'] if z['id']!=md['resolve']['root'])
            need(sorted(node['features'])==prior['features'],'feature drift')
            depgraph=pin([name,version,prior['features'],prior['lock_sha256'],prior['manifest_sha256'],
                          'paired-control','../subject'])
        else:
            files.append(compiler_inputs(client,name,subject_state,step=='miri'))
            if step=='miri':
                need(p.stdout==expected,'unexpected legal result')
        def norm(text):
            return text.replace(str(root),'$WORK').replace(str(tmp),'$TMP').replace(str(Path.home()),'$HOME')
        stages.append(dict(stage=step,exit_code=p.returncode,
                 process_sha256=pin([p.returncode,norm(p.stdout),norm(p.stderr)]),
                 warning_count=sum(w.startswith('warning:') for w in p.stderr.splitlines())))
    need(files[0]==files[1],'Miri and check read different files')
    need([s['process_sha256'] for s in stages]==[s['process_sha256'] for s in prior['stages']],
         'normalized P5.2 process mismatch')
    environment=dict(tools=tools,seed='default',profile=profile,features=prior['features'],
                     offline=True,miriflags='',rustflags='')
    row=dict(a_id=i,scenario_id=sid,arm=arm,profile=profile,version=version,
             archive_sha256=prior['archive_sha256'],initial_tree_sha256=before_apply,
             compiled_tree_sha256=pin(subject_state),patch_sha256=delta['patch_sha256'] if arm=='maintenance' else None,
             client_sha256=prior['client_sha256'],prior_record_sha256=prior['record_sha256'],
             dependency_graph_sha256=depgraph,environment_sha256=pin(environment),
             compiler_inputs=len(files[0]),check_inputs_sha256=pin(files[0]),miri_inputs_sha256=pin(files[1]),
             matched=True,stages=stages)
    proof.append(dict(a_id=i,scenario_id=sid,arm=arm,profile=profile,files=files[0]))
    return dict(**row,receipt_sha256=pin(row))


def run(root,ref,priv):
    tasks,prior,tools,_=catalog()
    normal,prepare,guard,meta,unpack,ep,ps,pub=inputs()
    codes=normal.test_codes(priv,pub,ps)
    env={k:os.environ[k] for k in ('PATH','HOME','RUSTUP_HOME') if k in os.environ}
    env.update(TMPDIR=str(root),RUSTUP_TOOLCHAIN='nightly',RUSTUP_NO_UPDATE_CHECK='1',
               CARGO_HOME=str(root/'cargo'),CARGO_NET_OFFLINE='true',RUSTFLAGS='',MIRIFLAGS='')
    actual={name:command(cmd,root,env).stdout.strip() for name,cmd in
             [('rustc',['rustc','-vV']),('cargo',['cargo','-V']),('miri',['cargo','miri','--version'])]}
    need(actual==tools,'wrong toolchain')
    report=dict(rows=[],changes=[],tools=tools,target_runs=0,admissions=0,
                method_patch_runs=0,scope="release_maintenance_legal_only")
    proof=[]
    for i,t in sorted(tasks.items()):
        need(ep[i]['source_sha256']==t["source_sha256"] and ep[i]['reference_sha256']==t["reference_sha256"],
             "version index")
        stage=delta_for(t,ref,root/'overlays'/i,unpack)
        report['changes'].append(stage[3])
        for role in ('P1','P2'):
            for profile in PROFILES:
                for arm in ARMS:
                    saved=prior[i+'-'+role,'old' if arm=='old' else 'reference',profile]
                    row=trial(root,t,arm,stage,ref,saved,codes[i,role],env,tools,prepare,guard,meta,proof)
                    report['rows'].append(row)
                print(i,role,profile,'three legal records checked',flush=True)
    return report,proof


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference',type=Path,default=ROOT/'reference')
    parser.add_argument('--clients',type=Path,default=STORE/'independent-p2')
    parser.add_argument('--output',type=Path,required=True)
    a=parser.parse_args()
    target=a.output.resolve()
    need(ROOT not in target.parents and not target.exists(),'fresh private destination required')
    with tempfile.TemporaryDirectory() as tmp:
        result,evidence=run(Path(tmp).resolve(),a.reference.resolve(),a.clients.resolve())
    target.mkdir(mode=0o700)
    for name,content in [('redacted.json',result),('inputs.json',evidence)]:
        with (target/name).open('xb') as f:f.write(public(content))
