"""Two-phase compilation and projection of raw execution evidence."""
import base64
import re
import secrets
import sys

import catalog as cat
import native as co
import scoring
import v2driver
from common import DATA, canonical, check as need, load, mark, packed, read, sha
from toolchain import BASE


def expected_log(c):
    return [[o['id'], o['expected']] for o in c['checks']]


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(canonical(data)+b'\n')


def taskspec(t,c,plan,source,entry):
    kind=plan['kind']
    harness=plan['runner']
    if kind=='target':
        v=next(v for v in t.variants if t.cfg_key(v)==plan['slot'])
        args=cat.ui_template(t,v)
        need(plan['argv']==sha(packed(args)),'unregistered UI argv')
        args[args.index(t.case['source'])]=entry
        args[args.index('OUT')]='out';args[args.index('--sysroot=SYSROOT')]='--sysroot='+str(co.SYSROOT)
        return source.encode(), args, []
    if kind not in ('keep','inherited'):
        return assemble(t,c,plan,source,entry)
    module=read(t.pkg/(kind+'.rs')).decode()
    need(sha(module.encode())==plan['client'],'wrong module')
    keep=kind=='keep'
    need(harness==t.harness,'test runner')
    attrs=t.semantic_features(source)
    common=co.semantic_args(t,plan['flags'],entry,test_mode=keep,harness=harness)
    need(mark(cat.norm_args(common,t,entry))==plan['argv'],'semantic flags')
    args=co.semantic_args(t,plan['flags'],entry,test_mode=keep,crate_attrs=attrs,harness=harness)
    # Candidate bytes are a literal prefix, even when they contain annotations or no final newline.
    tail=(co.KEEP_WRAP.format(co.KEEP_PRELUDE,module) if keep else co.INHERITED_WRAP.format('',module))
    if harness=='in-crate':tail+=co.INCRATE_RUNNER
    return (source+tail).encode(),args,expected_log(c) if keep else []


def prepared(t,c,plan,source,task,trial):
    entry=task['editable'][0]
    body,args,_=taskspec(t,c,plan,source,entry)
    tree=mark({entry:sha(body),**task['support']})
    norm=cat.norm_args(args,t,entry)
    argv=sha(packed(norm)) if plan['kind']=='target' else mark(norm)
    return scoring.build_key(trial,plan,sha(body),argv,tree)


def raw_check(r):
    out=base64.b64decode(r['stdout_b64']) if 'stdout_b64'in r else r['stdout'].encode()
    err=base64.b64decode(r['stderr_b64']) if 'stderr_b64'in r else r['stderr'].encode()
    need(sha(out)==r['stdout_sha256'] and sha(err)==r['stderr_sha256'],'output digest')
    need(out.decode('utf8','replace')==r['stdout'] and err.decode('utf8','replace')==r['stderr'],'output projection')
    parsed=co.parse_output(out,err)
    need(all(r[k]==v for k,v in parsed.items()),'parsed output mismatch')
    need(co.classify(parsed,r['code'],r['timed_out'])==r['outcome'],'termination mismatch')
    return parsed


def actual_tree(work,expected):
    paths=list(work.rglob('*'))
    need(not any(p.is_symlink() for p in paths),'redirected build input')
    actual={p.relative_to(work).as_posix():sha(read(p)) for p in paths if p.is_file() and p.relative_to(work).parts[0]!='out'}
    need(actual==expected,'compiled file set mismatch')
    return mark(actual)


def run(t,c,plan,source,task,trial,ordinal,nonce,folder,commit):
    kind=plan['kind'];entry=task['editable'][0]
    spec=mark(plan);exe=scoring.execution_key(nonce,trial,spec,ordinal)
    instance=secrets.token_hex(32)
    work=folder/'tree';work.mkdir(parents=True,exist_ok=False)
    body,args,expected=taskspec(t,c,plan,source,entry)
    for rel,digest in task['support'].items():
        helper=read(DATA/'upstream/tests'/rel)
        need(sha(helper)==digest,'helper changed')
        (work/rel).parent.mkdir(parents=True,exist_ok=True)
        (work/rel).write_bytes(helper)
    (work/entry).parent.mkdir(parents=True,exist_ok=True)
    (work/entry).write_bytes(body)
    (work/'out').mkdir()
    tree={entry:sha(body),**task['support']}
    before=actual_tree(work,tree)
    env=dict(stage='measure',nonce=nonce,execution=exe,instance=instance,trial=trial,
             contract_version=task['contract'],id=t.id,ordinal=ordinal,source=entry,candidate_sha256=sha(source.encode()),
             composed_sha256=sha(body),tree_sha256=before,spec=spec,client=plan['client'],commit=commit,
             tool_digest=t.tools)
    if kind=='target':
        need(body==source.encode(),'UI source changed')
    elif kind in ('inherited','keep'):
        need(body.startswith(source.encode()+b'\n'),'candidate changed')
    timeout=co.TARGET_TIMEOUT if kind=='target' else int(t.cfg.get('timeout_seconds') or 180)
    put(folder/'prepared.json',dict(env=env,plan=plan,args=args,mode=None,expected=expected))
    observed=kind in ('entry','behavior')
    if observed:
        program=[sys.executable, '-I', '-B', str(BASE/'v2driver.py'), str(t.runtime)]
        if kind=='entry':need(body==source.encode(),'modified entry observed')
    else:program=None
    r=co.run_miri(args,work,timeout=timeout,observer=program)
    if observed:
        for n in ['native','derived']:
            file=folder/(n+'.json')
            r[n+'_sha256']=sha(read(file)) if file.exists()else None
    r.update(env)
    need(before==actual_tree(work,tree),'source tree changed while running')
    need(r['cmd']==co.SANDBOX+(program or [str(co.RUSTUP),'run',co.TC,'miri'])+args,'wrong execution argv')
    norm=cat.norm_args(r['cmd'][-len(args):],t,entry)
    argv=sha(packed(norm)) if kind=='target' else mark(norm)
    need(commit==scoring.build_key(trial,plan,sha(read(work/entry)),argv,before),'prepared image changed')
    r['argv_sha256']=argv
    put(folder/'receipt.json',r)
    return r


def project(t,c,p,r,source,folder):
    """Derive test identities and assertions from the two original streams, not a stored ok flag."""
    parsed=raw_check(r)
    k=p['kind'];key=lambda name:cat.token(t.id,k,name)
    obj={x:r[x] for x in scoring.RECEIPT_FIELDS if x in r}
    obj['raw_sha256']=sha(read(folder/'receipt.json'))
    obj['diagnostic']=bool(parsed['miri'] or any(d['level']=='error' for d in parsed['diagnostics']))
    obj.update(tests={},summary=None,order=[],events=[],rejects=[],attributed=[])
    if k=='target':return obj
    if k not in ('inherited','keep'):
        return project_observation(t,c,p,r,source,folder,obj)
    obj.update(tests={key(n):v for n,v in parsed['tests'].items()},order=list(map(key,parsed['test_order'])),summary=parsed['summary'])
    body=read(folder/'tree'/r['source'])
    failed=[n for n,v in parsed['tests'].items() if v=='FAILED']
    panics=[line for file,line,col in parsed['panics'] if file==r['source']]
    if k=='keep':
        want=dict(expected_log(c))
        obj.update(events=[[key(n),value==want.get(n)]for n,value in parsed['observations']],rejects=list(map(key,parsed['rejects'])))
        owners={o['id']:cat.module_name(k)+'::'+o['test']for o in c['checks']}
        expected_owners=[owners.get(n)for n in parsed['rejects']]
        lines=body.decode().splitlines()
        marker=next(j for j,line in enumerate(lines[len(source.splitlines()):],len(source.splitlines())+1) if '__miragent_reject {}' in line)
        if failed and sorted(failed)==sorted(expected_owners) and panics.count(marker)==len(failed):
            obj['attributed']=list(map(key,failed))
    elif failed:
        # Only assertion sites inside the failing inherited test can establish a behavior failure.
        lines=body.decode().splitlines()
        start=len(source.splitlines())
        for name in failed:
            fn=name.split('::')[-1]
            starts=[j for j,line in enumerate(lines,1) if j>start and re.search(r'\bfn\s+'+re.escape(fn)+r'\s*\(',line)]
            if len(starts)!=1:continue
            end=next((j for j,line in enumerate(lines,1)if j>starts[0] and '#[test]'in line),len(lines)+1)
            if any(starts[0]<=j<end and re.search(r'\bassert(?:_eq|_ne)?!',lines[j-1])for j in panics):
                obj['attributed'].append(key(name))
    return obj


def compose(t,source,config):
    probe=config['probe'];client=probe.get('client')
    if probe.get('scalar'):
        import v2scalar
        need(not client and probe['kind']=='behavior','expression probe scope')
        return v2scalar.adjusted(source,probe['scalar'],t.runtime,t.identity)
    if client:
        need(probe['kind']=='behavior' and client in config['files'],'unexpected driver')
        body=read(t.pkg/client).decode()
        need(sha(body.encode())==config['files'][client],'changed client')
        target=co.fn_bodies(source,'main')
        need(len(target)==1,'client cannot isolate main')
        a,b,_=target[0]
        indices,code,_=co.code_index(source[a:b])
        match=re.search(r'\bfn\s+(main)\b',code)
        need(match and '__miragent_original_main'not in source,'client main conflict')
        j=a+indices[match.start(1)];need(source[j:j+4]=='main','ambiguous main')
        return source[:j]+'__miragent_original_main'+source[j+4:]+'\n'+body+'\n'
    return source

def assemble(t,c,plan,source,entry):
    config,args=t.observation[plan['slot']]
    need(plan['argv']==mark(cat.norm_args(args,t,entry)) and plan['client']==mark(config),'unbound observer configuration')
    return compose(t,source,config).encode(),args,config

def project_observation(t,c,p,r,source,folder,obj):
    proof=load(folder/'prepared.json');config=proof['expected']
    need(mark(config)==p['client'] and proof['mode']==r['mode'],'unbound assertion')
    if r['timed_out'] or r['memory_waited']:return obj
    result=v2driver.verify_observation(folder,r,proof,t.runtime,t.identity)
    if result is None:
        need(r['code']==1 and obj['diagnostic'],'instrumented execution failed without attribution')
        return obj
    test=p['tests'][0]
    key=lambda k:cat.token(t.id,p['kind'],k)
    expect={o['id']:v2driver.data(o['expected'])for o in config['probe']['points']}
    need(r['test_order']==['instrumented'] and set(r['tests'])=={'instrumented'},'missing observer test')
    obj.update(tests={test:r['tests']['instrumented']},order=[test],summary=r['summary'],
               events=[[key(n),value==expect[n]] for n,value in r['observations']],rejects=list(map(key,r['rejects'])))
    if r['rejects']:
        site=v2driver.check_point.__code__.co_firstlineno+1
        proof='assertion v2driver.py:'+str(site)+' check_point '+r['rejects'][0]
        need(len(r['rejects'])==1 and proof in r['stderr'].splitlines(),'independent assertion site')
        obj['attributed']=[test]
    return obj


def pending(row, trial, cver, reason='invalid_measurement'):
    reports = {'infra_error': 'Evaluator resources unavailable.',
               'invalid_measurement': 'Incomplete or inconsistent measurement.',
               'evaluator_timeout': 'Evaluator time limit exceeded.'}
    need(reason in reports, 'unexpected pending reason')
    return dict(id=row['id'], trial=trial, source=row['source_sha256'], contract=cver['sha'], binding=row['binding'],
                measurement=dict(state=reason, report=reports[reason]))


def evaluate(row,task,held,t,source,nonce,folder):
    c=t.cfg; trial=row['trial']; plans=held['plans']
    commits={mark(p):prepared(t,c,p,source,task,trial)for p in plans}
    put(folder/'builds.json',dict(trial=trial,nonce=nonce,builds=commits))
    guard=co.entry_guard(source,held['entry']['calls'],held['entry']['helpers'],held['entry']['calls_any'])
    put(folder/'guard.json',guard)
    m=dict(state='observed',engine='miri',guard=dict(ok=guard['ok']),targets={},semantic={},prepared=commits)
    for n,p in enumerate(plans):
        items=[]
        for ordinal in range(p['repeat']):
            dest=folder/('%02d-%d'%(n,ordinal))
            r=run(t,c,p,source,task,trial,ordinal,nonce,dest,commits[mark(p)])
            items.append(project(t,c,p,r,source,dest))
        if p['kind']=='target':m['targets'][p['slot']]=items[0]
        else:m['semantic'].setdefault(p['kind'],{})[p['slot']]=items
    # Static checks are diagnostic hints when all required paths have an operational witness.
    runtime=[p for p in plans if p['kind']=='entry']
    if runtime and all(scoring.run_state(a,p)==scoring.PASS for p in runtime for a in scoring.get_runs(m,p)):
        m['guard']['ok']=True
    scoring.bind(m,task,row,held,nonce,set())
    put(folder/'projected.json',m)
    status=scoring.reduce_checks(scoring.check_states(task,held,m).values())
    if status in scoring.UNRESOLVED:
        return pending(row,trial,dict(sha=task['contract']),status if status in scoring.PENDING else 'invalid_measurement')
    return dict(id=t.id,trial=trial,source=row['source_sha256'],contract=task['contract'],binding=row['binding'],measurement=m)
