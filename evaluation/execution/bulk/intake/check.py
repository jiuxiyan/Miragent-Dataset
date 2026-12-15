"""P5.12. Read-only evaluator intake. No executions, generated decisions or implicit trust."""
import argparse
import json
from collections import defaultdict
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
EX = HERE.parents[1]
AD = EX / 'admission'
sys.path[:0] = [str(AD), str(AD/'review'), str(EX.parent)]
from common import encoded, fingerprint, keyed, load, require, sha, unique_json, SIX
from engine import configuration, valid_hash
import review
from recount import recount

SCOPE = 'p5-bulk-1'
PRIVATE = EX.parents[2] / 'Miragent-A120-private/cases'
SCORE = {'admit','merge'}
TARGET = {'compile':'compile_target','runtime':'target'}
FIELDS = ('a_id','case_id','source_sha256','reference_sha256','track','isolation_group')
PINS = {
    'v1-candidate.3/tasks.csv':'7d0154b94fa996d7c1e4e51c7e8ed7edb4b9de86d766e8eaa917023b34e8e15f',
    'v1-candidate.3/scenarios.csv':'981e06cddd32b21e477e57754524214e90dd1ff913e25a7e9438bc6348da51bd',
    'review/configurations.csv':'b3e26e040e0f487a5b5bb046d7451dfc8dbec507c37ff140933766b4d93490a6'
}


def baseline():
    tables = []
    for path,h in PINS.items():
        require(sha((AD/path).read_bytes()) == h, 'catalog drift')
        tables.append(load(AD/path))
    return tables


def production():
    tasks, scenes, matrix = baseline()
    sources = keyed(review.rows('cases.jsonl'))
    for r in tasks:
        source = sources[r['a_id']]
        require(all(source[k] == r[k] for k in ('case_id','source_sha256','track')), 'source index drift')
    return tasks, scenes, matrix, sources


def checked(root, ref, as_json=False):
    raw = review.private_file(root,ref['file']).read_bytes()
    require(sha(raw) == ref['sha256'] and raw.strip() and
            not raw.startswith(b'version https://git-lfs.github.com/spec/v1'), 'missing or modified artifact')
    return json.loads(raw,object_pairs_hook=unique_json) if as_json else raw


def present(root, name):
    p = root/name
    require(not p.is_symlink() and (not p.exists() or p.is_file()), 'indirect or invalid record')
    return p.exists()


def text(s):
    return review.nonempty(s) and not review.EXIT_ONLY.fullmatch(s)


def technical(root, source, identity, local, fixed, doc, inventory):
    """G1-G5 are checked before there is any reviewer, signature or approval."""
    i = identity['a_id']
    require(doc['identity'] == identity and not {'review','approved','reviewer','signature','signed_off',
            'decision','decision_digest','gates'} & set(doc), 'unsigned technical record only')
    require(doc['provenance'] in ('original','independent_reviewed') and
            doc['api_policy'] in ('preserve','reviewed_change') and text(doc['goal']), 'scope')
    paths = doc['editable_paths']
    require(isinstance(paths,list) and paths and len(set(paths))==len(paths), 'edit scope')
    for path in paths:
        require(review.relative_file(path).parts[0]=='src', 'edit path')
        if inventory is not None:
            review.verified(source['source_tree']+'/'+path,inventory)
    view = doc['visibility']
    require(view['isolated'] is True and text(view['redactions']) and text(view['retrieval_policy'])
            and set(paths) <= set(view['files']), 'missing reviewed view')
    visible = [doc['goal'],view['retrieval_policy']]
    require(isinstance(view['retrieval'],list),'explicit retrieval list')
    refs = [view['diagnostic'],*view['files'].values(),*view['retrieval']]
    for path in view['files']:
        review.relative_file(path)
        visible.append(path)
    for ref in refs:
        visible.append(checked(root,ref).decode('utf-8-sig'))
    require(all(review.nonempty(x) and '\x00' not in x for x in visible),'invalid visible text')
    review.check_visibility(source,'\n'.join(visible))
    hidden = {review.artifact(root,doc[key]) for key in ('witness','original_report','change_origin')}
    require(len(hidden)==3 and not hidden.intersection(x['sha256'] for x in refs),'evidence overlap')
    target = TARGET[identity['track']]
    require(text(doc['regression_value']) and text(doc['exceptions']) and doc['profiles'], 'behavior scope')
    patch = doc['change']
    delta = {}
    require(isinstance(patch,dict) and patch and set(patch) <= set(paths),'patch scope')
    for path,after in patch.items():
        new = checked(root,after)
        if inventory is not None:
            old = review.verified(source['source_tree']+'/'+path,inventory)
            require(new != old,'no change')
        delta[path] = sha(new)
    change = fingerprint(delta)
    seen, required, envs = set(), [], set()
    def unique(ref):
        h = ref['sha256']
        require(h not in seen,'duplicate receipt')
        seen.add(h)
        return checked(root,ref,True)
    for cfg, profile in doc['profiles'].items():
        require(re.fullmatch('[A-Za-z0-9_.-]+',cfg),'configuration name')
        env = profile['environment']
        configuration(i,cfg,env)
        require(all(review.nonempty(env[k]) for k in ('profile','target','toolchain','mode'))
                and all(isinstance(env[k],list) and all(map(review.nonempty,env[k])) for k in ('features','flags','seeds'))
                and type(env['repetitions']) is int and env['repetitions'] > 0, 'environment')
        e = fingerprint(env)
        require(e not in envs, 'configuration reuse')
        envs.add(e)
        graph = review.artifact(root,profile['dependencies'])
        binding = unique(profile['calibration'])
        base = dict(identity=identity,configuration=cfg,environment=e,graph=graph,change=change)
        require(all(binding[k]==v for k,v in base.items()) and binding['read_files']==delta
                and binding['outcomes']=={'wrong_tree':'reject','unchanged':'reject','regression':'reject',
                                         'maintenance':'accept'}, 'invalid calibration')
        review.artifact(root,binding['read_trace'])
        required_roles = {target,'legal_control','private_regression'}
        checks = profile['checks']
        require({local[s]['role'] for s in checks} == required_roles, 'role or profile incomplete')
        assertions, clients = set(), set()
        for sid,entry in checks.items():
            role = local[sid]['role']
            rule = entry['rule']
            require(text(rule) and rule.strip() not in assertions,'empty, exit-only or identical rule')
            assertions.add(rule.strip())
            client = review.artifact(root,entry['client'])
            require(client not in clients,'reused check')
            clients.add(client)
            if role=='private_regression':
                require(client not in {x['sha256'] for x in refs}, 'hidden client exposed')
            expected = {'old':'normal','reference':'normal'}
            if role==target:
                expected['old'] = 'compile_accepted' if target=='compile_target' else 'target_ub'
                expected['reference'] = entry['allowed_reference']
                review.check_oracle(source,dict(allowed_outcomes=[expected['reference']],
                    reference={'observed':expected['reference']},rejection_rule=rule,
                    outcome_rules={expected['reference']:rule}))
            for side,key in [('old','source_sha256'),('reference','reference_sha256')]:
                arm = unique(entry[side])
                match = dict(base,scenario_id=sid,role=role,side=side,archive=identity[key],
                             contract=fingerprint(rule),client=client,observed=expected[side])
                require(all(arm[k]==v for k,v in match.items()) and arm['verified'] is True
                        and arm['infrastructure_failure'] is False, 'mismatched endpoint')
                h = review.artifact(root,arm['evidence'])
                require(h not in seen,'duplicate original')
                seen.add(h)
            required.append([sid,cfg])
    require(all(any(sid==s for s,c in required) for sid,r in local.items() if r['role']==target),
            'missing target')
    require(fixed <= {(s,c) for s,c in required}, 'missing pilot configuration')
    return sorted(required), seen


def trust(path, pin, root):
    if path is None and pin is None:
        return {'usage':{},'decisions':{},'revoked':[]}
    require(path and valid_hash(pin) and path.resolve()==path.absolute() and
            root not in path.absolute().parents and EX.parents[1] not in path.absolute().parents, 'separate trust store required')
    raw = path.read_bytes()
    require(sha(raw)==pin, 'trust store pin')
    obj = json.loads(raw,object_pairs_hook=unique_json)
    require(obj['scope']==SCOPE and all(valid_hash(x) for x in obj['revoked']), 'authority version')
    return obj


def inspect(root, tasks, scenes, matrix, sources, authority, scope=SCOPE):
    """Caller supplies an independently authenticated, current authority snapshot."""
    rows = keyed(tasks)
    require(set(authority['usage']) | set(authority['decisions']) <= rows.keys(), 'foreign authority entry')
    if scope==SCOPE:
        require(set(rows)=={'A-%03d'%i for i in range(1,121)}, 'production roster')
        inventory = review.sums()
    else:
        require(scope=='demo' and all(re.fullmatch('DEMO[0-9]+',i) for i in rows),'isolated examples')
        inventory = None
    require(root.resolve()==root.absolute() and root.is_dir() and EX.parents[1] not in root.parents
            and root!=EX.parents[1], 'private root')
    groups, local, fixed = defaultdict(list), defaultdict(dict), defaultdict(set)
    for i,t in rows.items():
        groups[t['isolation_group']].append(i)
    for r in matrix:
        fixed[r['a_id']].add((r['scenario_id'],r['configuration']))
    for sid,s in keyed(scenes,'scenario_id').items():
        i=s['a_id']
        require(i in rows and sid.startswith(i+'-') and s['role'] in
                {TARGET[rows[i]['track']],'private_regression','legal_control','profile_probe','supplemental'},
                'invalid scenario')
        local[i][sid]=s
    usage, technicals, indexes, findings = {}, {}, {}, defaultdict(list)
    claims = defaultdict(set)
    for i,t in rows.items():
        d=root/i
        idx = review.private_file(d,'index.json')
        raw = idx.read_bytes()
        indexes[i] = sha(raw)
        obj = json.loads(raw,object_pairs_hook=unique_json)
        require(all((obj[k] or '')==t[k] for k in ('case_id','source_sha256','reference_sha256')), 'index drift')
        if present(d,'scenarios.bulk.json'):
            for sid,x in keyed(load(d/'scenarios.bulk.json'),'scenario_id').items():
                require(x['a_id']==i and sid.startswith(i+'-') and sid not in local[i]
                        and re.fullmatch(r'[A-Za-z0-9_.-]+',sid) and x['role'] in
                        {TARGET[t['track']],'private_regression','legal_control','profile_probe','supplemental'}
                        and text(x['origin']), 'unregistered scenario')
                review.artifact(d,x['basis'])
                local[i][sid]=x
        identity = {k:t[k] for k in FIELDS}
        identity.update(scope=scope,scenarios=fingerprint(local[i]),index=indexes[i])
        usage[i] = {'state':'unknown','digest':'','author':''}
        if i in authority['usage']:
            att = authority['usage'][i]
            h = att['sha256']
            if h not in authority['revoked']:
                u = checked(d,{'file':'usage.bulk.json','sha256':h},True)
                require(u['scope']==scope and u['a_id']==i and u['group']==t['isolation_group']
                        and text(att['author']) and att['author']==u['author'] and text(u['basis'])
                        and u['state'] in ('unused','unknown','used'), 'unbound usage')
                review.artifact(d,u['evidence'])
                usage[i] = dict(state=u['state'],digest=h,author=u['author'])
        record = dict(identity=identity,required=[],technical=False,packet='')
        if present(d,'packet.bulk.json'):
            try:
                doc = load(d/'packet.bulk.json')
                req,proofs = technical(d,sources[i],identity,local[i],fixed[i],doc,inventory)
                record.update(required=req,technical=True,packet=fingerprint(doc))
                for h in proofs:
                    claims[h].add(i)
            except (ValueError,KeyError,TypeError,AttributeError,OSError,IndexError):
                findings[i].append('invalid_technical_evidence')
        else:
            findings[i].append('missing_technical_packet')
        technicals[i] = record
    for owners in claims.values():
        if len(owners)>1:
            for i in owners:
                technicals[i]['technical']=False
                findings[i].append('reused_evidence')
    catalog = fingerprint([tasks,local,matrix])
    decisions = {}
    for i,x in technicals.items():
        group = groups[rows[i]['isolation_group']]
        cleared = all(usage[j]['state']=='unused' for j in group)
        if not cleared:
            findings[i].append('group_usage_unresolved_or_used')
        x['ready'] = x['technical'] and cleared
        x['seal'] = fingerprint([x['identity'],x['packet'],{j:usage[j] for j in group}])
        d=root/i
        if present(d,'decision.json') or present(d,'record.json'):
            findings[i].append('legacy_file_requires_reconciliation')
            require(i not in authority['decisions'], 'unresolved legacy scope')
        if not present(d,'decision.bulk.json'):
            require(i not in authority['decisions'] or authority['decisions'][i]['sha256'] in authority['revoked'],
                    'missing authenticated decision')
            continue
        h = sha((d/'decision.bulk.json').read_bytes())
        auth = authority['decisions'].get(i)
        if h in authority['revoked']:
            findings[i].append('revoked')
            continue
        if not auth:
            findings[i].append('no_independent_authority')
            continue
        require(h==auth['sha256'],'unverified decision bytes')
        o = checked(d,dict(file='decision.bulk.json',sha256=h),True)
        require(auth['independent'] is True and text(auth['reviewer']) and auth['reviewer']==o['reviewer']
                and auth['reviewer'] not in {usage[j]['author'] for j in group}
                and o['signed_off'] is True and text(o['reason']) and o['a_id']==i and o['scope']==scope
                and o['decision'] in SCORE | {'hold','development','exclude'}, 'decision authority')
        if o['seal']!=x['seal'] or o.get('catalog_sha256',catalog)!=catalog:
            findings[i].append('obsolete_scope')
            continue
        if o['decision'] in SCORE:
            require(x['ready'] and set(o['gates'])==set(SIX) and all(text(v) for v in o['gates'].values())
                    and valid_hash(o['objective_sha256']), 'ineligible approval')
        else:
            require(not o.get('task_id') and not o.get('members'), 'non-scoring task')
        decisions[i] = o
    # A group's active approvals require a current decision for each member.
    active = {}
    for i,o in decisions.items():
        if o['decision'] in SCORE and any(j not in decisions or decisions[j]['decision']=='development'
                for j in groups[rows[i]['isolation_group']]):
            findings[i].append('group_not_cleared')
        else:
            active[i]=o
    owners = defaultdict(list)
    for i,o in active.items():
        if o['decision'] in SCORE:
            owners[o['task_id']].append(i)
    scores = []
    goals = set()
    for owner,members in sorted(owners.items()):
        require(owner in members and active[owner]['decision']=='admit','representative')
        group=rows[owner]['isolation_group']
        track=rows[owner]['track']
        goal=active[owner]['objective_sha256']
        require(goal not in goals,'objective counted twice')
        goals.add(goal)
        for j in members:
            o=active[j]
            require(o['member_seals']=={k:technicals[k]['seal'] for k in members},'changed joint scope')
            require((o['decision']=='admit')==(j==owner) and o['objective_sha256']==goal and
                    o['members']==sorted(members) and rows[j]['track']==track and
                    rows[j]['isolation_group']==group,'invalid merge')
        scores.append(dict(task_id=owner,track=track,isolation_group=group,members=sorted(members),
                           required=sorted(p for j in members for p in technicals[j]['required'])))
    output=[]
    for i,x in sorted(technicals.items()):
        o=active.get(i,{})
        output.append(dict(a_id=i,track=rows[i]['track'],isolation_group=rows[i]['isolation_group'],
                    technical=x['technical'],usage=usage[i]['state'],ready=x['ready'] and not o,
                    signed=bool(o),decision=o.get('decision','hold'),task_id=o.get('task_id') or '',
                    required=x['required'],findings=sorted(set(findings[i]))))
    totals = dict(signed=len(active),ready=sum(x['ready'] for x in output),
                  held=sum(x['decision']=='hold' for x in output),
                  **{k:sum(s['track']==k for s in scores) for k in TARGET})
    independent = recount(tasks,local,matrix,usage,technicals,decisions,output,scores)
    require(independent['summary']==totals,'different totals')
    return dict(scope=scope,catalog_sha256=catalog,index_sha256=fingerprint(indexes),
                rows=output,scores=scores,summary=totals,independent=independent),technicals


def rescan(scenes, tasks=None, root=None, authority=None):
    """Append-only public catalog. A public reconstruction never authenticates decisions."""
    base, old, matrix = baseline()
    ids = keyed(base)
    if tasks is not None:
        new = keyed(tasks,ids=ids)
        require(all(t[k]==new[i][k] for i,t in ids.items() for k in FIELDS+('version','reference_endpoint',
                'split_group','crate')), 'changed production identity')
    table = keyed(scenes,'scenario_id')
    local = {i:{} for i in ids}
    for x in old:
        require(table.get(x['scenario_id'])==x, 'changed historical scenario')
    for sid,x in table.items():
        i = x['a_id']
        require(i in ids and sid.startswith(i+'-') and re.fullmatch('[A-Za-z0-9_.-]+',sid)
                and x['role'] in {TARGET[ids[i]['track']],'legal_control','private_regression','profile_probe','supplemental'}
                and x.get('origin') and x.get('evidence') and x['scoring']=='no' and not x['task_id'],
                'invalid extension')
        local[i][sid] = x
    if root is not None:
        auth = authority if authority is not None else trust(None,None,root)
        return inspect(root,base,scenes,matrix,production()[3],auth)[0]
    require(authority is None, 'public mode has no authority')
    raw=(HERE/'checkpoint.json').read_bytes()
    require(sha(raw)=='c17b8ad4a883bcf2768842cc391bef3e2b553be8e945ad18e13161d522914958',
            'P5.12 snapshot changed')
    report=json.loads(raw,object_pairs_hook=unique_json)
    require(report['scope']==SCOPE and report['scores']==[], 'private authentication required')
    usage={i:dict(state='unknown') for i in ids}
    evidence={i:dict(technical=False,required=[]) for i in ids}
    audit=recount(base,local,matrix,usage,evidence,{},report['rows'],[])
    require(audit['summary']==report['summary'], 'public replay mismatch')
    return dict(report,catalog_sha256=fingerprint([base,local,matrix]),independent=audit)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',type=Path,default=PRIVATE)
    p.add_argument('--authority',type=Path)
    p.add_argument('--authority-sha256')
    p.add_argument('--scan',action='store_true',help='inspect a new cutoff without comparing the snapshot')
    p.add_argument('--seal',help='print a single private review scope for the evaluator')
    a=p.parse_args()
    root=a.private.absolute()
    report,private=inspect(root,*production(),trust(a.authority,a.authority_sha256,root))
    if a.seal:
        print(private[a.seal]['seal'])
        return
    raw=encoded(report)
    if not a.scan:
        require(raw==(HERE/'checkpoint.json').read_bytes(),'new cutoff required')
    sys.stdout.buffer.write(raw)


if __name__=='__main__':
    main()
