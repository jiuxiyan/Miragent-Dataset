"""Identity of accepted data and applicable risks. This module never runs a historical input."""
from pathlib import Path, PurePosixPath
import argparse, csv, json, os, sys
from collections import Counter, defaultdict
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'accession'))
from register import (MAC, EX, STORE, CONTROL, PRIVATE, PLAN, BASE, TASKS, OLD, IDS, EMPTY, V5,
                      require, keyed, table, compare, encoded, sha, fingerprint, load, original, blob,
                      cohort, view, original_bytes, batch)
from catalog import archives, HOST
from projects import WORK

SCOPE = 'miragent-realworld-1'
STORE_ROOT = STORE / 'realworld'
PRIOR = keyed(view(66, 'cases.csv'), ids=IDS)
REGISTER = keyed(EX.parent / 'data/recovered/cases.csv', ids=IDS)
PINS = {(r['a_id'], r['side']): r for r in load(MAC / 'dependencies/endpoints.csv')}
COMPILER = {(r['a_id'], r['side']): r for r in load(MAC / 'provenance/compiler.csv')}
SCORES = set(cohort(50))
SIDES = ('old', 'reference')
RISK = set(view(65, 'summary.json')['members'])
PREVIEWS = keyed(view(60, 'effective-views.csv'))
BEHAVIOR = set(keyed(view(55, 'review.csv')))
ENV = load(MAC / 'baseline.json')['environment']
ORDER = tuple(PLAN)
STEPS = (4, 30, 60, 90, 114)
GIT_PARENT = 'e5376c5d2627ed0f72e7e8c363545da3ab3c7a2b'
def serialize(rows):
    return b''.join((json.dumps(d, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()
                    for d in rows)

def digest_rows(rows):
    return fingerprint(sorted(rows, key=fingerprint))

def read_evidence(i):
    t, old = TASKS[i], REGISTER[i]
    index = original(i)
    require(all(t[k] == old[k] for k in ('case_id','version','crate','track')) and
            t['isolation_group'] == BASE[i]['group'] == PRIOR[i]['group'] and
            index['reference_sha256'] != index['source_sha256'], 'identity mismatch '+i)
    m = [a for a in index['members'] if a['sha256'] != EMPTY]
    entry = [a for a in m if 'harness_entry' in a['roles']]
    ids = {a['sha256'] for a in entry}
    require(len(ids) == int(old['entry_hashes']), 'changed entry set '+i)
    for h in ids:
        raw = blob(h)
        require(raw.strip() and not raw.startswith(b'version https://git-lfs.github.com/spec/v1'), 'empty entry '+i)
    projects = index['projects']
    links = set()
    covered = set()
    for v in projects:
        for loc in v['instances']:
            root = PurePosixPath(loc['root'])
            in_folder = [a for a in m if a['artifact_id'] == loc['artifact_id']
                         and root in PurePosixPath(a['member']).parents]
            exact = {a['sha256'] for a in in_folder if PurePosixPath(a['member']) == root/'Cargo.toml'}
            focus = {a['sha256'] for a in in_folder if 'harness_entry' in a['roles']}
            if v['manifest_sha256'] in exact and focus:
                require(blob(v['manifest_sha256']).strip(), 'empty manifest')
                links.add((v['view_sha256'], v['manifest_sha256'], tuple(sorted(focus))))
                covered.update(focus)
    builder = set()
    if i == 'A-045':
        proofs = [a for a in m if a['binding'] == 'builder_receipts']
        builder = {(a['artifact_id'], a['sha256']) for a in proofs if 'builder_record' in a['roles']}
        backed = {h for _,h in builder}
        require(len([a for a in proofs if 'builder_record' in a['roles']]) == 12 and
                all(blob(h).strip() for h in backed) and not projects, 'builder records')
        receipt = load(EX/'next/remaining/recovery/builder.csv')
        require(len(receipt) == 4 and {r['arm'] for r in receipt} == set(SIDES) and all(
            r['a_id'] == i and int(r['matching_step_receipts']) == 3 and int(r['checked_inputs']) == 3
            and r['consumer_verified'] == 'no' for r in receipt), 'unverified historical builder scope')
        covered.update(a['sha256'] for a in proofs if 'harness_entry' in a['roles'])
    require(covered <= ids and len(projects) == int(old['project_views']), 'source mismatch '+i)
    available = bool(covered and (links or builder))
    kind = 'project' if links else 'builder_only' if builder else 'no_binding'
    origins = [a for a in m if 'environment' in a['roles']]
    require(origins and any(blob(x['sha256']).strip() for x in origins), 'missing environment')
    sources = {}
    for side,p,h in archives(t):
        key = (i,side)
        require(h == PINS[key]['archive_sha256'] == COMPILER[key]['archive'] == sha(original_bytes(p)),
                'wrong release '+i)
        spec = load(WORK/i/side/'result.json')
        require(spec['archive'] == h and spec['tree'] == PINS[key]['source_tree']
                and spec['graph'] == PINS[key]['graph_sha256'] and spec['locked'] == PINS[key]['lock_sha256'],
                'wrong dependency profile')
        sources[side] = (h,spec['tree'],spec['graph'],spec['locked'])
    require(set(sources) == set(SIDES), 'missing release')
    r = dict(a_id=i, track=t['track'], isolation_group=t['isolation_group'], collection=batch(i),
             source_kind=kind, unique_entries=len(ids), bound_entries=len(covered), original_projects=len(projects),
             entry_set=digest_rows(ids), binding_set=digest_rows(links|builder),
             index_digest=sha(original_bytes(STORE/'cases'/i/'index.json')),
             pair_digest=fingerprint(sources), source_valid=available,
             reason='ok' if available else 'unbound_entry' if ids else 'no_original_entry')
    return r,ids

def source_scan():
    seen, rows = {}, []
    for i in ORDER:
        r, keys = read_evidence(i)
        for key in keys:
            require(key not in seen, 'shared original entry requires reconciliation')
            seen[key] = i
        rows.append(r)
    return rows

def flag(x):
    require(str(x) in ('True','False'), 'invalid truth value')
    return str(x)=='True'

def schedule(rows):
    incoming = keyed(rows, ids=IDS)
    require(tuple(incoming)==ORDER and len(ORDER)==120, 'all original ids required')
    ready = [k for k in ORDER if flag(incoming[k]['source_valid'])]
    held = [k for k in ORDER if k not in ready]
    require(len({TASKS[k]['case_id'] for k in ORDER}) == len(ORDER), 'duplicate source case')
    require(set(ready[:4]) == SCORES, 'compilation cohort')
    for i,r in incoming.items():
        require(r['track']==TASKS[i]['track'] and r['isolation_group']==PRIOR[i]['group']
                and r['collection']==batch(i) and int(r['unique_entries']) == int(REGISTER[i]['entry_hashes'])
                and 0 <= int(r['bound_entries']) <= int(r['unique_entries'])
                and flag(r['source_valid']) == (r['reason']=='ok') == bool(int(r['bound_entries']))
                and (not flag(r['source_valid']) or (r['source_kind']=='builder_only' if i=='A-045'
                     else r['source_kind']=='project'and int(r['original_projects'])>0)), 'invalid provenance')
    upcoming = []
    for pos,i in enumerate(ready+held,1):
        r=incoming[i]
        step=next((n for n in STEPS if n>=pos),120)
        upcoming.append(dict(a_id=i, order=pos, batch=str(step) if i in ready else 'origin_hold',
            isolation_group=r['isolation_group'], source_valid=flag(r['source_valid']), reason=r['reason']))
    summary = dict(all_cases=len(rows), unique_entry_digests=sum(int(r['unique_entries']) for r in rows),
       bound_digests=sum(int(r['bound_entries']) for r in rows),
       backed=len(ready), source_kinds=dict(Counter(r['source_kind'] for r in rows)), missing=held,
       backed_groups=len(set(incoming[i]['isolation_group'] for i in ready)),
       no_formal_credit_from_inventory=True, old_scope='a120-macos-1', scope=SCOPE)
    return {'sources.csv':table(rows),'schedule.csv':table(upcoming),'summary.json':encoded(summary)}

def inventory():
    return keyed(ROOT/'P5.67/sources.csv', ids=IDS)

def ordered():
    return [v['a_id'] for v in load(ROOT/'P5.67/schedule.csv') if flag(v['source_valid'])]

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',action='store_true')
    p.add_argument('--create',action='store_true')
    a=p.parse_args()
    require(not a.create or a.private, 'creation requires actual sources')
    rows=source_scan()if a.private else load(ROOT/'P5.67/sources.csv')
    compare({ROOT/'P5.67'/k:b for k,b in schedule(rows).items()},a.create)
    print(load(ROOT/'P5.67/summary.json'))
