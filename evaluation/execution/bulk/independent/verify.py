"""P5.23. Independent, read-only check of the public bulk cutoff. Standard library only."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re

EX = Path(__file__).resolve().parents[2]
V3 = 'admission/v1-candidate.3/'
PIN = {
    'bulk/queue.csv': '285ac720caa046f9eaeefc38445985f469efbe91e412c2d568a8668071693877',
    'bulk/group-review.csv': 'ec62adefea50d69ec9874815f34c1aa5b9fe618d0a841708605e373bbc47f787',
    'bulk/intake/checkpoint.json': 'c17b8ad4a883bcf2768842cc391bef3e2b553be8e945ad18e13161d522914958',
    V3+'tasks.csv': '7d0154b94fa996d7c1e4e51c7e8ed7edb4b9de86d766e8eaa917023b34e8e15f',
    V3+'scenarios.csv': '981e06cddd32b21e477e57754524214e90dd1ff913e25a7e9438bc6348da51bd',
    'admission/review/configurations.csv': 'b3e26e040e0f487a5b5bb046d7451dfc8dbec507c37ff140933766b4d93490a6',
}
ADDITIONS = (('q2',16),('q3a',17),('q3b',18))
TRACKS = ('runtime','compile')


def guard(value, message):
    if not value:
        raise ValueError(message)


def digest(value):
    b = json.dumps(value, sort_keys=True, separators=(',',':'), ensure_ascii=False, allow_nan=False).encode()
    return sha256(b).hexdigest()


def unique(pairs):
    result = dict(pairs)
    guard(len(result)==len(pairs), 'duplicate JSON key')
    return result


def tab(raw):
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''), strict=True)
    keys = reader.fieldnames
    guard(keys and all(keys) and len(keys)==len(set(keys)), 'invalid CSV header')
    rows = list(reader)
    guard(all(None not in x and None not in x.values() for x in rows), 'irregular CSV')
    return rows


def indexed(rows, name='a_id'):
    result = {}
    for x in rows:
        key = x.get(name)
        guard(key and key not in result, 'duplicate or missing '+name)
        result[key] = x
    return result


def read_inputs():
    data, hashes = {}, {}
    for path in list(PIN) + [f'bulk/{directory}/{name}.csv' for directory,_ in ADDITIONS
                             for name in ('new_scenarios','conflicts','history')]:
        f = EX/path
        guard(f.resolve()==f, 'indirect source')
        if path not in PIN and not f.exists():
            continue
        raw = f.read_bytes()
        hashes[path] = sha256(raw).hexdigest()
        guard(path not in PIN or hashes[path]==PIN[path], 'baseline drift '+path)
        data[path] = tab(raw) if path.endswith('.csv') else json.loads(raw, object_pairs_hook=unique)
    return data, hashes


def derive(data):
    """Independently generate a reference catalog, disposition rows and non-scoring decisions."""
    base = data[V3+'tasks.csv']
    prior = data[V3+'scenarios.csv']
    queue = indexed(data['bulk/queue.csv'])
    source = indexed(base)
    ids = sorted(source)
    guard(ids==sorted(queue)==[f'A-{n:03d}' for n in range(1,121)], 'task identity')
    guard(len({r['case_id'] for r in base})==len(ids), 'source identity')
    raw_groups = indexed(data['bulk/group-review.csv'],'isolation_group')
    groups, assigned = {}, {}
    for group,record in raw_groups.items():
        members = record['members'].split()
        guard(len(members)==int(record['member_count']) and members, 'group size')
        groups[group] = sorted(members)
        for i in members:
            guard(i in source and i not in assigned,'duplicate or foreign group member')
            assigned[i] = group
    guard(len(groups)==109 and sorted(assigned)==ids, 'group partition')
    for i,t in source.items():
        q = queue[i]
        guard(q['isolation_group']==assigned[i]==t['isolation_group'] and
              t['track']==q['track'] and t['track'] in TRACKS and t['status']==q['base_status'] and
              t['decision']==q['base_decision']=='hold' and not t['task_id'] and not t['review_digest'],
              'queue drift '+i)
    matrix = data['admission/review/configurations.csv']
    local = {i:{} for i in ids}
    scenes = indexed(prior,'scenario_id')
    for sid,x in scenes.items():
        local[x['a_id']][sid] = x
    guard(all(len(local[i])==int(source[i]['known_scenarios']) for i in ids), 'legacy scenario count')
    pilot = sorted([[x['scenario_id'],x['configuration']] for x in matrix])
    guard(len(pilot)==len({tuple(p) for p in pilot})==23 and len({p[0] for p in pilot})==15, 'pilot pairs')
    for entry in matrix:
        scene = scenes[entry['scenario_id']]
        guard(all(entry[k]==scene[k] for k in ('a_id','role')) and entry['approved']=='no', 'pilot mismatch')
    cutoff = data['bulk/intake/checkpoint.json']
    guard(cutoff['scope']=='p5-bulk-1' and cutoff['catalog_sha256']==digest([base,local,matrix]), 'checkpoint scope')
    conflicts = {}
    additions = {}
    for directory,number in ADDITIONS:
        prefix = 'bulk/'+directory+'/'
        delta = data.get(prefix+'new_scenarios.csv',[])
        eligible = {i for i,q in queue.items() if q['stage']=='P5.'+str(number)}
        archived = indexed(data.get(prefix+'history.csv', []), 'scenario_id')
        guard(set(archived)==set(indexed(delta,'scenario_id')), 'missing archived provenance')
        for x in delta:
            evidence = archived[x['scenario_id']]
            guard(all(evidence.get(k)==x[k] for k in ('a_id','scenario_id','role','configurations','observations','evidence'))
                  and evidence.get('decision')=='hold' and evidence.get('scoring')=='no'
                  and evidence.get('origin')=='archived_only', 'mismatched historical evidence')
            i,sid = x['a_id'],x['scenario_id']
            guard(i in eligible and sid not in scenes and sid.startswith(i+'-') and
                  re.fullmatch(r'[A-Za-z0-9_.-]+',sid) and x['role']=='target' and source[i]['track']=='runtime'
                  and x['observations'].strip() and x['configurations'].strip() and x['evidence']=='history.csv',
                  'unauthorized historical scenario '+sid)
            row = dict(a_id=i,scenario_id=sid,role=x['role'],origin='p5'+str(number)+'_history',
                       configurations=x['configurations'],observations=x['observations'],scoring='no',
                       evidence=prefix+'history.csv',task_id='')
            scenes[sid] = local[i][sid] = row
        additions[directory] = len(delta)
        for x in data.get(prefix+'conflicts.csv',[]):
            i = x['a_id']
            guard(i in eligible and i not in conflicts and x['reason'].strip() and x['next_step'].strip(),
                  'conflict coverage')
            conflicts[i] = x
    # The pinned, unsigned cutoff has neither a technical packet nor a recognized signatory.
    # If future decisions exist, stop here. A new verification cutoff must authenticate them.
    decisions = indexed(cutoff['rows'])
    guard(sorted(decisions)==ids, 'decision roster')
    tasks, outcomes, required, unsigned = {}, [], {}, []
    for i in ids:
        t,q,d = source[i],queue[i],decisions[i]
        guard(d['track']==t['track'] and d['isolation_group']==assigned[i] and
              d['usage']==q['method_tuning']=='unknown' and d['signed'] is False and
              d['technical'] is False and d['ready'] is False and
              set(d['findings'])=={'group_usage_unresolved_or_used','missing_technical_packet'},
              'new authentication or evidence requires a successor cutoff')
        # Independent reconstruction from the absence of valid signatures and packets.
        guard(d['decision']=='hold' and d['task_id']=='' and d['required']==[], 'unsigned eligibility')
        required[i] = []
        unsigned.append(i)
        outcomes.append([i,'hold',False,''])
        tasks[i] = dict(t, known_scenarios=str(len(local[i])), status='阻塞' if i in conflicts else t['status'])
    by_track = {k:sorted(i for i in unsigned if source[i]['track']==k) for k in TRACKS}
    scores = []
    totals = dict(held=len(unsigned),ready=0,signed=0,**{k:len([r for r in scores if r['track']==k]) for k in TRACKS})
    recount = dict(cases=len(tasks),groups=len(groups),scenarios=len(scenes),tasks=[],
                   summary=totals,required_pairs=sum(map(len,required.values())),score_sha256=digest(scores),
                   dispositions_sha256=digest(outcomes))
    guard(cutoff['summary']==totals and cutoff['scores']==scores and
          cutoff['independent']==dict(recount,scenarios=len(prior)), 'checkpoint score mismatch')
    report = dict(cutoff,catalog_sha256=digest([base,local,matrix]), independent=recount)
    receipt = dict(recount, scope=cutoff['scope'],catalog_sha256=report['catalog_sha256'],
                   task_rows_sha256=digest(tasks),scenario_rows_sha256=digest(scenes),
                   membership_sha256=digest(groups),required_by_case_sha256=digest(required),
                   proposed_pairs=pilot,conflicts=sorted(conflicts),additions=additions,
                   unapproved=by_track,scored_by_track={k:[] for k in TRACKS},
                   status_by_track={k:dict(Counter(tasks[i]['status'] for i in by_track[k])) for k in TRACKS},
                   human_signoff=False,official_denominator=None)
    return tasks, scenes, report, receipt


def verify(tasks, scenes, report):
    """Return a JSON-serializable receipt only after full per-ID and per-profile comparison."""
    inputs, hashes = read_inputs()
    expected, registered, checked, receipt = derive(inputs)
    actual = indexed(tasks)
    for i,row in actual.items():
        if type(row['known_scenarios']) is int:
            actual[i] = dict(row,known_scenarios=str(row['known_scenarios']))
    guard(actual==expected, 'task identity, status, group, source or disposition mismatch')
    guard(indexed(scenes,'scenario_id')==registered, 'scenario ownership, evidence, configuration or role mismatch')
    guard(digest(report)==digest(checked), 'submission, signed disposition, required pair or scoring drift')
    return dict(receipt, input_sha256=hashes)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--release', type=Path, help='directory containing tasks.csv and scenarios.csv')
    p.add_argument('--report', type=Path, help='rescan report corresponding to the release')
    opt = p.parse_args()
    guard(bool(opt.release)==bool(opt.report),'both release directory and rescan report are needed')
    if opt.release:
        tasks,scenes = (tab((opt.release/n).read_bytes()) for n in ('tasks.csv','scenarios.csv'))
        report = json.loads(opt.report.read_bytes(),object_pairs_hook=unique)
        receipt = verify(tasks, scenes, report)
    else:
        data, hashes = read_inputs()
        receipt = dict(derive(data)[3],input_sha256=hashes)
    print(json.dumps(receipt,ensure_ascii=False,indent=2,sort_keys=True))


if __name__=='__main__':
    main()
