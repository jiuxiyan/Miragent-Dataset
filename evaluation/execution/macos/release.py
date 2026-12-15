"""Build a versioned manifest twice from live, independently authorized evaluator material."""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from catalog import (EX, HERE, IDS, ROOT, SCOPE, V4, compare, encoded, fingerprint, keyed, load,
                     require, sha, table)
from intake import scan, gate, platform

TRACKS=('runtime','compile')
FIELDS='a_id track isolation_group usage technical ready handoff signed decision task_id decision_sha256 handoff_sha256 objective_sha256 scope_sha256'
SCORE='task_id track isolation_group members objective_sha256 required_pairs scope_sha256'


def validate(report):
    """Recompute the roster from admissible rows, independent of any proposed total."""
    ids=keyed(report['rows'])
    if report['scope']==SCOPE:
        expected=keyed(V4/'tasks.csv',ids=IDS)
        require(set(ids)==IDS and all((r['track'],r['isolation_group'])==
                (expected[i]['track'],expected[i]['isolation_group']) for i,r in ids.items()),'production identities')
    else:
        require(report['scope']=='demo' and ids and all(re.fullmatch('DEMO[0-9]+',i) for i in ids),'mixed demo')
    require(report['platform_sha256']==platform()['platform_sha256'],'profile drift')
    members=defaultdict(list)
    groups=defaultdict(list)
    for i,r in ids.items():
        require(r['track'] in TRACKS and r['decision'] in ('admit','merge','hold','development','exclude'),'bad disposition')
        require(r['signed']==bool(r['decision_sha256']) and (r['signed'] or r['decision']=='hold'),'unsigned decision')
        require(r['handoff'] in ('none','submitted','returned') and
                (r['handoff']=='none')==(not r['handoff_sha256']),'handoff mismatch')
        groups[r['isolation_group']].append(i)
        if r['decision'] in ('admit','merge'):
            require(r['technical'] and r['signed'] and r['handoff']=='submitted' and r['required']
                    and gate.valid_hash(r['objective_sha256']),'incomplete approval')
            require((r['decision']=='admit')==(r['task_id']==i),'representative mismatch')
            members[r['task_id']].append(i)
        else:
            require(not r['task_id'] and not r['objective_sha256'],'ineligible identity')
    objectives=set()
    rebuilt=[]
    for tid,keys in sorted(members.items()):
        require(tid in keys,'missing representative')
        rep=ids[tid]
        goal=rep['objective_sha256']
        require(goal not in objectives,'objective counted twice')
        objectives.add(goal)
        group=rep['isolation_group']
        require(all(ids[j]['usage']=='unused' and ids[j]['signed'] and ids[j]['decision']!='development'
                    for j in groups[group]),'group waiting or ineligible')
        pairs=[]
        for i in keys:
            r=ids[i]
            require((group,rep['track'],goal)==(r['isolation_group'],r['track'],r['objective_sha256']),
                    'cross-group, cross-track or mixed objective')
            pairs.extend(r['required'])
        require(len(set(tuple(p) for p in pairs))==len(pairs),'duplicate configuration')
        rebuilt.append(dict(task_id=tid,track=rep['track'],isolation_group=group,members=sorted(keys),required=sorted(pairs)))
    audit=report['independent']
    require(rebuilt==report['scores'] and fingerprint(rebuilt)==audit['score_sha256'] and
            sorted(members)==audit['tasks'] and len(groups)==audit['groups'] and len(ids)==audit['cases'],
            'independent roster mismatch')
    require(report['summary']==audit['summary'] and
            audit['summary']['signed']==sum(bool(r['signed']) for r in ids.values()) and
            audit['summary']['ready']==sum(bool(r['ready']) for r in ids.values()) and
            audit['summary']['held']==sum(r['decision']=='hold' for r in ids.values()) and
            audit['required_pairs']==sum(len(s['required']) for s in rebuilt),'independent state mismatch')
    for track in TRACKS:
        require(sum(x['track']==track for x in rebuilt)==audit['summary'][track],'track mismatch')
    require(fingerprint([[i,r['decision'],r['signed'],r['task_id']] for i,r in sorted(ids.items())])
            ==audit['dispositions_sha256'],'disposition drift')
    return ids


def version_check(report,version,freeze):
    if report['scope']=='demo':
        require(re.fullmatch('demo-[0-9]+',version),'demo release only')
    else:
        pattern=r'v[1-9][0-9]*\.[0-9]+' if freeze else r'v[1-9][0-9]*-candidate\.[1-9][0-9]*'
        require(re.fullmatch(pattern,version),'incorrect release name')
    if freeze:
        require(report['scores'] and report['authority_sha256'],'cannot freeze empty or unauthorized cohort')


def products(report,version,freeze=False,prior=None):
    ids=validate(report)
    version_check(report,version,freeze)
    fields=FIELDS.split()
    rows=[{k:r[k] for k in fields} for i,r in sorted(ids.items())]
    items=[]
    for row in report['scores']:
        i=row['task_id']
        seal=fingerprint([[j,ids[j]['scope_sha256']] for j in row['members']])
        items.append(dict(task_id=i,track=row['track'],isolation_group=row['isolation_group'],
                          members=' '.join(row['members']),objective_sha256=ids[i]['objective_sha256'],
                          required_pairs=len(row['required']),scope_sha256=seal))
    frozen=items if freeze else []
    prev=prior or {}
    current=keyed(frozen,key='task_id')
    delta=[]
    if freeze:
        for name in sorted(set(current)|set(prev)):
            a,b=prev.get(name),current.get(name)
            kind='added' if not a else 'removed' if not b else 'revised' if any(str(b[k])!=str(a[k]) for k in b) else 'unchanged'
            delta.append(dict(task_id=name,change=kind,old_scope=a['scope_sha256'] if a else '',
                              new_scope=b['scope_sha256'] if b else ''))
    summary=dict(version=version,scope=report['scope'],state='frozen' if freeze else 'candidate_only',
                 applied_authority=report['authority_sha256'],environment=report['platform_sha256'],
                 catalog=report['catalog_sha256'],track_counts={},cases=len(ids),groups=report['independent']['groups'],
                 authorized_tasks=len(items),frozen_tasks=len(frozen),repair_rate=None,
                 gap_to_114=max(0,114-len(frozen)),gap_to_120=max(0,120-len(frozen)),
                 changes=dict(Counter(x['change'] for x in delta)),
                 net_change=len(current)-len(prev) if freeze else None)
    for track in TRACKS:
        part=[r for r in rows if r['track']==track]
        num=sum(r['track']==track for r in frozen)
        summary['track_counts'][track]=dict(candidates=len(part),technical=sum(r['technical'] for r in part),
               ready_awaiting_handoff=sum(r['ready'] and r['handoff']=='none' for r in part),
               submitted_awaiting_decision=sum(r['handoff']=='submitted' and not r['signed'] for r in part),
               returned=sum(r['handoff']=='returned' and not r['signed'] for r in part),
               signed=sum(r['signed'] for r in part),admitted=sum(t['track']==track for t in items),
               frozen=num,official_denominator=num if freeze else None,repair_rate=None)
    out={'decisions.csv':table(rows,fields),'approved.csv':table(items,SCORE.split()),
         'scored.csv':table(frozen,SCORE.split()),'checks.json':encoded(report['scores']),
         'independent.json':encoded(report['independent']),'summary.json':encoded(summary),
         'changes.csv':table(delta,['task_id','change','old_scope','new_scope'])}
    for k in ('hold','merge','exclude','development'):
        subset=[r for r in rows if r['decision']==k]
        out[k+'.csv']=table(subset,fields)
    out['digests.json']=encoded({k:sha(b) for k,b in out.items()})
    return out


def previous(path):
    if not path:return {}
    sums=load(path/'digests.json')
    require(set(sums)=={'decisions.csv','approved.csv','scored.csv','checks.json','independent.json',
        'summary.json','changes.csv','hold.csv','merge.csv','exclude.csv','development.csv'},'prior manifest files')
    require(all((path/n).resolve()==path.absolute()/n and sha((path/n).read_bytes())==digest
                for n,digest in sums.items()),'changed previous version')
    summary=load(path/'summary.json')
    require(summary['state']=='frozen' and summary['version']==path.name and summary['scope']==SCOPE,
            'not a previous frozen version')
    return keyed(path/'scored.csv','task_id')


def twice(get_report,version,freeze,prior=None):
    with tempfile.TemporaryDirectory() as tmp:
        copies=[]
        for index in (1,2):
            folder=Path(tmp).resolve()/str(index)
            folder.mkdir()
            require(not list(folder.iterdir()),'not empty')
            raw=products(get_report(),version,freeze,prior)
            compare({folder/key:b for key,b in raw.items()},True)
            copies.append({f.name:f.read_bytes() for f in folder.iterdir()})
        require(copies[0]==copies[1],'inconsistent builds')
        return copies[0]


def publish(version,authority=None,pin=None,freeze=False,prior=None,create=False):
    # A frozen bundle can only be issued by a controlled rescan, never from a supplied summary.
    require(not freeze or (authority and pin),'missing independent authority')
    if freeze:
        require(bool(prior)==(version!='v1.0'),'link to the preceding frozen release')
        if prior:
            require(tuple(map(int,prior.name[1:].split('.')))<tuple(map(int,version[1:].split('.'))),'release order')
        subprocess.run([sys.executable,'-B',str(EX/'bulk/private_check/verify_private.py'),
                        '--release',str(V4)],check=True)
    require(not prior or freeze,'candidate cannot change a frozen baseline')
    result=twice(lambda:scan(authority,pin),version,freeze,previous(prior))
    dest=HERE/version
    require(dest.resolve()==dest and (not create or not dest.exists()),'new immutable version required')
    compare({dest/k:v for k,v in result.items()},create)
    print(version,len(result),'matching artifacts per rebuild, frozen',json.loads(result['summary.json'])['frozen_tasks'])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--version',required=True)
    ap.add_argument('--authority',type=Path)
    ap.add_argument('--authority-sha256')
    ap.add_argument('--previous',type=Path)
    ap.add_argument('--freeze',action='store_true')
    ap.add_argument('--create',action='store_true')
    a=ap.parse_args()
    publish(a.version,a.authority,a.authority_sha256,a.freeze,a.previous,a.create)
