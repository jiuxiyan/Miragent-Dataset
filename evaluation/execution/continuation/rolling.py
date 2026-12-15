"""Recount a live intake from its inputs before comparing with the two-build publisher. No signature generation."""
from core import *
import argparse, csv, io, json
from datetime import datetime
from intake import RECORDS, inputs, gate, scan, platform
import release

TRACKS=('compile','runtime')
AUTHOR_FILES={'decisions':'decision.bulk.json','usage':'usage.bulk.json','handoffs':'handoff.mac.json'}

def readfile(path):
    require(path.is_file() and path.resolve()==path,'unreadable or redirected evidence')
    return path.read_bytes()

def authenticated(root,i,kind,authority,scope):
    auth=authority.get(kind,{}).get(i)
    if not auth or auth['sha256']in authority['revoked']:return None
    raw=readfile(root/i/AUTHOR_FILES[kind])
    require(sha(raw)==auth['sha256'],'authorization no longer matches input')
    d=json.loads(raw,object_pairs_hook=gate.unique_json)
    require((d['a_id'],d['scope'])==(i,scope),'foreign credential')
    if kind!='decisions':
        gate.review.artifact(root/i,d['evidence'])
        require(gate.text(d['basis']),'missing basis')
    return d

def technical_records(root,series,scope):
    tasks,scenes,matrix,sources=series
    by=keyed(tasks)
    local={i:{} for i in by}
    fixed=defaultdict(set)
    for m in matrix:fixed[m['a_id']].add((m['scenario_id'],m['configuration']))
    for i in by:
        extra=root/i/'scenarios.bulk.json'
        require(not extra.is_symlink(),'indirect scenario file')
        ext=load(extra) if extra.exists() else []
        local[i]=keyed([s for s in scenes if s['a_id']==i]+ext,'scenario_id')
        require(all(sid.startswith(i+'-') and s['a_id']==i for sid,s in local[i].items()),'wrong local scenarios')
    inventory=gate.review.sums() if scope==SCOPE else None
    records={}
    taken=defaultdict(set)
    for i,t in by.items():
        prefix=root/i
        identity={k:t[k]for k in gate.FIELDS}
        idx=readfile(prefix/'index.json')
        identity.update(index=sha(idx),scope=scope,scenarios=fingerprint(local[i]))
        ix=json.loads(idx,object_pairs_hook=gate.unique_json)
        require(all((ix[k] or '')==t[k] for k in ('case_id','source_sha256','reference_sha256')),'wrong archive identity')
        records[i]=dict(identity=identity,technical=False,packet='',pairs=[])
        docfile=prefix/'packet.bulk.json'
        require(not docfile.is_symlink(),'indirect packet')
        if not docfile.exists():continue
        try:
            doc=load(docfile)
            _,claims=gate.technical(prefix,sources[i],identity,local[i],fixed[i],doc,inventory)
        except (ValueError, KeyError, TypeError, AttributeError, OSError, IndexError):
            continue
        pairs=sorted([sid,name]for name,p in doc['profiles'].items()for sid in p['checks'])
        target=gate.TARGET[t['track']]
        require({sid for sid,v in local[i].items() if v['role']==target}<={sid for sid,cfg in pairs}
                and fixed[i]<={tuple(v) for v in pairs},'missing required scope')
        for name,p in doc['profiles'].items():
            require({local[i][k]['role']for k in p['checks']}=={target,'private_regression','legal_control'}
                and all(p['environment'].get(k)==v for k,v in platform().items()),'wrong check set or platform')
        records[i].update(technical=True,packet=fingerprint(doc),pairs=pairs)
        for h in claims:taken[h].add(i)
    for owners in taken.values():
        if len(owners)>1:
            for i in owners:records[i]['technical']=False
    return records,fingerprint([tasks,local,matrix]),sum(len(v)for v in local.values())

def independent(report,root,series,authority):
    scope=report['scope']
    ids=keyed(series[0])
    if scope==SCOPE:
        require(root==RECORDS and set(ids)==IDS and all(all(t[k]==TASKS[i][k] for k in gate.FIELDS)
            for i,t in ids.items()),'incorrect production membership')
    else:
        require(scope=='demo' and ids and all(re.fullmatch(r'DEMO[0-9]+',i)for i in ids)
                and STORE not in root.parents and root!=RECORDS,'scope isolation')
    require(authority.get('scope',scope)==scope and all(set(authority.get(k,{}))<=set(ids)for k in AUTHOR_FILES)
            and all(gate.valid_hash(h) for h in authority['revoked']),'foreign or invalid authorization entries')
    auth_digest=fingerprint(authority) if any(authority.get(k)for k in (*AUTHOR_FILES,'revoked'))else None
    tech,catalog,scenario_count=technical_records(root,series,scope)
    require(report['platform_sha256']==platform()['platform_sha256'] and report['catalog_sha256']==catalog and
            report['authority_sha256']==auth_digest and report['index_sha256']==fingerprint(
            {i:x['identity']['index']for i,x in tech.items()}),'input fingerprint mismatch')
    data=keyed(report['rows'],ids=set(ids))
    groups=defaultdict(set)
    usage={}
    for i,t in ids.items():
        groups[t['isolation_group']].add(i)
        u=authenticated(root,i,'usage',authority,scope)
        if u:
            require(u['state'] in {'unused','used','unknown'} and u['group']==t['isolation_group'] and
                    gate.text(u['author'])and u['author']==authority['usage'][i]['author'],'usage mismatch')
            usage[i]=dict(state=u['state'],author=u['author'],digest=authority['usage'][i]['sha256'])
        else:usage[i]=dict(state='unknown',digest='',author='')
    seals={i:fingerprint([t['identity'],t['packet'],
           {j:usage[j] for j in groups[ids[i]['isolation_group']]}])for i,t in tech.items()}
    cleared={g for g,s in groups.items() if all(usage[j]['state']=='unused'for j in s)}
    decisions={}
    deliveries={}
    receipts=set()
    for i,t in ids.items():
        h=authenticated(root,i,'handoffs',authority,scope)
        if h and h['seal']==seals[i]:
            digest=authority['handoffs'][i]['sha256']
            require(tech[i]['technical']and t['isolation_group'] in cleared and h['state'] in {'submitted','returned'}
                    and datetime.fromisoformat(h['at'].replace('Z','+00:00')).tzinfo is not None
                    and digest not in receipts,'handoff not current or not unique')
            receipts.add(digest)
            deliveries[i]=(h['state'],digest)
        d=authenticated(root,i,'decisions',authority,scope)
        if not d or d['seal']!=seals[i]or d.get('catalog_sha256',catalog)!=catalog:continue
        link=authority['decisions'][i]
        require(link['independent'] is True and d['signed_off']is True and gate.text(d['reason']) and
            gate.text(link['reviewer']) and link['reviewer']==d['reviewer'] and
            d['reviewer']not in {usage[j]['author']for j in groups[t['isolation_group']]} and
            d['decision']in {'admit','merge','development','exclude','hold'},'invalid or conflicted reviewer')
        if d['decision']in gate.SCORE:
            require(t['isolation_group'] in cleared and tech[i]['technical'] and set(d['gates'])==set(gate.SIX)
                    and all(gate.text(v) for v in d['gates'].values())and gate.valid_hash(d['objective_sha256']),
                    'missing approval facts')
        else:require(not d.get('members')and not d.get('task_id'),'non-scoring disposition claimed a task')
        decisions[i]=d
    complete={g for g,s in groups.items() if g in cleared and
              all(j in decisions and decisions[j]['decision']!='development' for j in s)}
    eligible={i:d for i,d in decisions.items() if d['decision'] not in gate.SCORE or ids[i]['isolation_group']in complete}
    expected={}
    roles=defaultdict(set)
    for i,t in ids.items():
        d=eligible.get(i)
        handoff,h=deliveries.get(i,('none',''))
        group=t['isolation_group']
        disposition=d['decision']if d else 'hold'
        owner=(d.get('task_id') or '') if d else ''
        scoring=disposition in gate.SCORE
        if scoring:
            require(handoff=='submitted' and owner in ids and (owner==i)==(disposition=='admit'),'approval chain')
            roles[owner].add(i)
        row=dict(a_id=i,track=t['track'],isolation_group=group,usage=usage[i]['state'],technical=tech[i]['technical'],
                 ready=tech[i]['technical'] and group in cleared and not d,signed=bool(d),decision=disposition,task_id=owner,
                 decision_sha256=authority['decisions'][i]['sha256']if d else '',handoff=handoff,handoff_sha256=h,
                 scope_sha256=seals[i],objective_sha256=d['objective_sha256']if scoring else '',
                 required=tech[i]['pairs'])
        require(all(data[i][k]==v for k,v in row.items()),'independent row mismatch '+i)
        expected[i]=row
    scores=[]
    seen_goals=set()
    seen_pairs=set()
    for owner,part in sorted(roles.items()):
        require(owner in part,'absent representative')
        r=expected[owner]
        goal=r['objective_sha256']
        require(goal not in seen_goals,'repeated objective')
        seen_goals.add(goal)
        pairs=[]
        for j in sorted(part):
            d=eligible[j]
            require(d['members']==sorted(part) and d['member_seals']=={k:seals[k] for k in part}and
                    all(expected[j][k]==r[k]for k in ('objective_sha256','isolation_group','track')),'invalid merged scope')
            for sid,cfg in expected[j]['required']:
                require((sid,cfg) not in seen_pairs and sid.startswith(j+'-'),'duplicate obligation')
                pairs.append([sid,cfg])
                seen_pairs.add((sid,cfg))
        require(pairs,'unverified task')
        scores.append(dict(task_id=owner,track=r['track'],isolation_group=r['isolation_group'],
                           members=sorted(part),required=sorted(pairs)))
    tally=dict(signed=len(eligible),ready=sum(v['ready'] for v in expected.values()),
               held=sum(v['decision']=='hold'for v in expected.values()),
               **{k:sum(a['track']==k for a in scores)for k in TRACKS})
    cross=dict(cases=len(ids),groups=len(groups),scenarios=scenario_count,required_pairs=len(seen_pairs),
        score_sha256=fingerprint(scores),tasks=sorted(roles),summary=tally,dispositions_sha256=fingerprint(
        [[i,r['decision'],r['signed'],r['task_id']]for i,r in sorted(expected.items())]))
    require(scores==report['scores'] and report['summary']==tally and report['independent']==cross,
            'unreconciled counts, scenarios or approvals')
    return dict(independent=cross,scope=scope,groups_cleared=len(cleared),completed_groups=len(complete),
            technical=sum(x['technical']for x in expected.values()),
            technical_pairs=sum(len(x['required'])for x in expected.values() if x['technical']),
            seals=fingerprint(seals),obligations=fingerprint({i:t['pairs']for i,t in tech.items()}),
            handoff_count=len(deliveries),catalog=catalog,authority=auth_digest)

def csv_rows(data):
    reader=csv.DictReader(io.StringIO(data.decode('utf-8-sig')),strict=True)
    require(reader.fieldnames and len(set(reader.fieldnames))==len(reader.fieldnames),'invalid header')
    rows=list(reader)
    require(all(None not in r and None not in r.values()for r in rows),'invalid row')
    return rows

def json_bytes(data):
    return json.loads(data,object_pairs_hook=gate.unique_json)

def check_files(files,report,version,freeze,prior):
    names={'decisions.csv','hold.csv','development.csv','merge.csv','exclude.csv','approved.csv','scored.csv',
        'changes.csv','summary.json','independent.json','checks.json','digests.json'}
    require(set(files)==names and json_bytes(files['digests.json'])==
            {k:sha(b)for k,b in files.items()if k!='digests.json'},'manifest checksum difference')
    require(json_bytes(files['checks.json'])==report['scores'] and
            json_bytes(files['independent.json'])==report['independent'],'scope or checks changed')
    rows=keyed(report['rows'])
    cases=csv_rows(files['decisions.csv'])
    expect=[{k:str(rows[i][k])for k in release.FIELDS.split()}for i in sorted(rows)]
    require(cases==expect,'manifest disposition difference')
    for choice in ('development','hold','merge','exclude'):
        require(csv_rows(files[choice+'.csv'])==[x for x in cases if x['decision']==choice],'changed subset')
    approved={}
    for s in report['scores']:
        t=s['task_id']
        approved[t]=dict(task_id=t,track=rows[t]['track'],isolation_group=rows[t]['isolation_group'],
            members=' '.join(s['members']),objective_sha256=rows[t]['objective_sha256'],
            required_pairs=str(len(s['required'])),scope_sha256=fingerprint([[j,rows[j]['scope_sha256']]for j in s['members']]))
    active=approved if freeze else {}
    require((not freeze or bool(active and report['authority_sha256'])) and (not prior or freeze)
         and keyed(csv_rows(files['approved.csv']),'task_id')==approved and
         keyed(csv_rows(files['scored.csv']),'task_id')==active,'unreconciled approval or frozen set')
    changes=[]
    for i in sorted(set(prior)|set(active)):
        before=prior.get(i,{})
        now=active.get(i,{})
        tag=('removed' if not now else 'added' if not before else 'unchanged' if before==now else 'revised')
        changes.append(dict(task_id=i,change=tag,old_scope=before.get('scope_sha256',''),new_scope=now.get('scope_sha256','')))
    require(csv_rows(files['changes.csv'])==changes,'incorrect membership delta')
    changeset=dict(Counter(k['change']for k in changes))
    delta=changeset.get('added',0)-changeset.get('removed',0)
    track_counts={}
    for track in TRACKS:
        part=[v for v in rows.values() if v['track']==track]
        count=sum(r['track']==track for r in active.values())
        track_counts[track]=dict(candidates=len(part),technical=sum(v['technical']for v in part),
            ready_awaiting_handoff=sum(x['ready']and x['handoff']=='none' for x in part),
            submitted_awaiting_decision=sum(x['handoff']=='submitted'and not x['signed']for x in part),
            returned=sum(x['handoff']=='returned'and not x['signed'] for x in part),
            signed=sum(x['signed']for x in part),admitted=sum(r['track']==track for r in approved.values()),
            frozen=count,official_denominator=count if freeze else None,repair_rate=None)
    summary=json_bytes(files['summary.json'])
    require(summary==dict(version=version,scope=report['scope'],state='frozen' if freeze else 'candidate_only',
        applied_authority=report['authority_sha256'],environment=report['platform_sha256'],
        catalog=report['catalog_sha256'],track_counts=track_counts,cases=len(rows),
        groups=len({r['isolation_group']for r in rows.values()}),authorized_tasks=len(approved),
        frozen_tasks=len(active),repair_rate=None,gap_to_114=max(0,114-len(active)),gap_to_120=max(0,120-len(active)),
        changes=changeset,net_change=delta if freeze else None),'different counts or version state')
    return summary

def audit(get,version,freeze,prior):
    independent_checks=[]
    reports=[]
    def reviewed():
        report,root,series,auth=get()
        cross=independent(report,root,series,auth)
        independent_checks.append(cross)
        reports.append(report)
        return report
    files=release.twice(reviewed,version,freeze,prior)
    require(len(independent_checks)==2 and independent_checks[0]==independent_checks[1] and
            reports[0]==reports[1],'scope drift between reads')
    summary=check_files(files,reports[0],version,freeze,prior)
    result=dict(**independent_checks[0],version=version,clean_builds=2,compared_files=len(files),
         version_digest=sha(files['digests.json']),summary=summary)
    return result,files

def validate_destination(directory,files):
    require(directory.resolve()==directory and set(f.name for f in directory.iterdir())==set(files),
            'unexpected version directory')
    compare({directory/k:b for k,b in files.items()})

def live(version,authority=None,pin=None,freeze=False,previous=None):
    require(bool(authority)==bool(pin) and (not previous or freeze),'incomplete pin or bad previous release')
    if freeze:
        require(authority and pin and re.fullmatch(r'v[1-9][0-9]*\.[0-9]+',version) and
            bool(previous)==(version!='v1.0'),'invalid formal release chain')
        if previous:
            require(previous.resolve()==previous and re.fullmatch(r'v[1-9][0-9]*\.[0-9]+',previous.name)
                    and tuple(map(int,previous.name[1:].split('.')))<tuple(map(int,version[1:].split('.'))),
                    'invalid predecessor')
    def get():
        report=scan(authority,pin)
        return report,RECORDS,inputs(RECORDS),gate.trust(authority,pin,RECORDS)
    return audit(get,version,freeze,release.previous(previous))

def archived(create):
    result,files=live(V5.name)
    validate_destination(V5,files)
    output(48,{'double-build.json':encoded(result)},create)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--version',default=V5.name)
    p.add_argument('--authority',type=Path)
    p.add_argument('--authority-sha256')
    p.add_argument('--previous',type=Path)
    p.add_argument('--freeze',action='store_true',help='preview a formal comparison without publishing')
    p.add_argument('--compare-manifest',action='store_true')
    p.add_argument('--record-cut',action='store_true',help='record only this unsigned P5.48 audit')
    a=p.parse_args()
    if a.record_cut:
        require(a.version==V5.name and not any([a.authority,a.authority_sha256,a.freeze,a.previous]),
                'historical cut only')
        result=archived(True)
    else:
        result,files=live(a.version,a.authority,a.authority_sha256,a.freeze,a.previous)
        if a.compare_manifest:validate_destination(MAC/a.version,files)
    print(result['version'],result['version_digest'],result['summary']['state'],
          'approved',result['summary']['authorized_tasks'],'frozen',result['summary']['frozen_tasks'])
