"""Recompute eligible representatives and required checks from authenticated input, not score rows."""
from collections import defaultdict
import hashlib
import json


def ensure(ok):
    if not ok:
        raise ValueError('inconsistent independent admission result')


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,
        separators=(',',':'),allow_nan=False).encode()).hexdigest()


def recount(tasks, local, matrix, usage, evidence, decisions, output, scores):
    source = {t['a_id']:t for t in tasks}
    reported = {t['a_id']:t for t in output}
    ensure(len(source)==len(tasks)==len(reported)==len(output) and source.keys()==reported.keys())
    groups = defaultdict(set)
    for i,t in source.items():
        groups[t['isolation_group']].add(i)
    members = defaultdict(set)
    effective = {}
    pairs = defaultdict(list)
    for i,t in source.items():
        group = groups[t['isolation_group']]
        clean = all(usage[j]['state']=='unused' for j in group)
        permitted = clean and group <= decisions.keys() and all(decisions[j]['decision']!='development' for j in group)
        r = reported[i]
        record = decisions.get(i)
        e = evidence[i]
        if record:
            ensure(record['seal']==digest([e['identity'],e['packet'],{j:usage[j] for j in group}]))
            ensure(record['signed_off'] is True and record['reviewer'] and record['reason'])
            if record['decision'] in ('admit','merge') and not permitted:
                record=None
        d = record['decision'] if record else 'hold'
        if record:
            effective[i]=record
        ensure(r['decision']==d and r['signed']==bool(record) and r['usage']==usage[i]['state'])
        ensure(r['technical']==e['technical'] and r['ready']==(clean and not record and e['technical']))
        ensure(r['track']==t['track'] and r['isolation_group']==t['isolation_group'] and r['required']==e['required'])
        if d not in ('admit','merge'):
            ensure(not r['task_id'])
            continue
        ensure(permitted and e['technical'] and len(record['gates'])==6)
        master = record['task_id']
        ensure(master in group and r['task_id']==master and (d=='admit')==(master==i))
        members[master].add(i)
        required = {(s,c) for s,c in e['required']}
        ensure(len(required)==len(e['required']) and required)
        for item in matrix:
            if item['a_id']==i:
                ensure((item['scenario_id'],item['configuration']) in required)
        target = 'target' if t['track']=='runtime' else 'compile_target'
        ensure({s for s,r in local[i].items() if r['role']==target}<={s for s,c in required})
        by_profile = defaultdict(set)
        for s,c in required:
            by_profile[c].add(local[i][s]['role'])
            pairs[master].append([s,c])
        ensure(all(v=={target,'legal_control','private_regression'} for v in by_profile.values()))
    reconstructed = []
    goals = set()
    tracks = {'runtime':0,'compile':0}
    for master,ids in sorted(members.items()):
        ensure(master in ids)
        goal = effective[master]['objective_sha256']
        ensure(goal not in goals)
        goals.add(goal)
        track = source[master]['track']
        tracks[track]+=1
        for i in ids:
            ensure(effective[i]['member_seals']=={j:evidence[j]['seal'] for j in ids})
            ensure(source[i]['track']==track and effective[i]['members']==sorted(ids) and
                   effective[i]['objective_sha256']==goal)
        reconstructed.append(dict(task_id=master,track=track,members=sorted(ids),
            isolation_group=source[master]['isolation_group'],required=sorted(pairs[master])))
    ensure(scores==reconstructed)
    totals=dict(signed=len(effective),ready=sum(r['ready'] for r in output),
        held=sum(r['decision']=='hold' for r in output),**tracks)
    return dict(summary=totals,groups=len(groups),cases=len(source),scenarios=sum(map(len,local.values())),
                tasks=[x['task_id'] for x in reconstructed],required_pairs=sum(map(len,pairs.values())),
                score_sha256=digest(reconstructed),dispositions_sha256=digest(
                    [[i,r['decision'],r['signed'],r['task_id']] for i,r in sorted(reported.items())]))
