"""Q6/Q7 evidence review, using inert content-addressed objects only."""
import csv
import io
import json
import re
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath

BULK = Path(__file__).resolve().parents[1]
EX = BULK.parent
ROOT = EX.parents[1]
DATA = ROOT / 'evaluation/data'
REC = DATA / 'recovered'
sys.path.insert(0, str(EX/'admission'))
from common import load, keyed, table, compare, encoded, fingerprint, sha, require, IDS

EMPTY = sha(b'')
SCOPE = ['a_id', 'checked', 'finding', 'primary_gap', 'next_step']
INPUTS = ['bulk/queue.csv', 'bulk/group-review.csv', 'p4/materials/cases.csv',
          'p4/materials/receipts.csv', 'admission/v1-candidate.3/held.csv',
          'admission/v1-candidate.3/scenarios.csv', 'p5/compile/cases.csv',
          'next/remaining/groups/comparisons.csv', 'next/remaining/groups/cases.csv',
          'next/remaining/dependencies/views.csv', 'next/remaining/dependencies/cases.csv',
          'next/remaining/dependencies/paths.csv', 'next/remaining/missing-union.csv',
          'next/remaining/recovery/builder.csv', 'next/remaining/recovery/snapshot.json',
          'next/remaining/recovery/observation.json', 'admission/extension/coverage/bindings.csv',
          'admission/extension/coverage/logging.csv', 'admission/extension/behavior/cases.csv',
          'p4/projects/views.csv', 'p4/scope/cases.csv', 'bulk/deps/views.csv', 'bulk/deps/summary.json']
SOURCES = [EX/p for p in INPUTS] + [DATA/'endpoints.csv', REC/'cases.csv', REC/'volumes.csv',
                                   REC/'project-views.csv', REC/'summary.json', REC/'reference-archives.csv',
                                   DATA.parent/'project_audit.py', EX/'next/remaining/recovery/inputs.json']


def select(path, i):
    return [r for r in load(EX / path) if r['a_id'] == i]


def cohort(n):
    q = keyed(BULK/'queue.csv', ids=IDS)
    return {i: r for i, r in q.items() if r['batch'].startswith('Q%d-' % n)}


def catalog():
    """Check the outer directory and the checksum-pinned archive index, not 700k inner members."""
    materials = ROOT/'Miragent-Recovered-All-Materials'
    path = materials/'inventory-and-report'/'Miragent-Recovery-Inventory-and-Audit.zip'
    require(path.is_file() and not path.is_symlink() and sha(path.read_bytes()) ==
            load(REC/'summary.json')['audit_sha256'], 'inventory audit identity')
    with zipfile.ZipFile(path) as z:
        raw = z.read('recovery/Miragent-Recovery-Archive-Index.csv')
    require(raw == (path.parent/'Miragent-Recovery-Archive-Index.csv').read_bytes(), 'inventory not identical')
    artifacts = keyed(list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))), 'artifact_id')
    volumes = keyed(REC/'volumes.csv', 'name')
    recorded = keyed(load(materials/'MATERIAL-VOLUME-SHA256.json'), 'name')
    require(len(artifacts) == len({x['sha256'] for x in artifacts.values()}) == 431 and
            len(volumes) == 19 and set(volumes) == set(recorded), 'archive baseline')
    src = materials/'materials'
    require({p.name for p in src.glob('*.zip')} == set(volumes), 'changed volume collection, recheck inputs')
    entries = []
    for name, old in volumes.items():
        v = recorded[name]
        require(Path(name).name == name and old['sha256'] == v['sha256'] and
                int(old['bytes']) == v['bytes'], 'volume version')
        p = src/name
        require(p.is_file() and not p.is_symlink() and p.stat().st_size == v['bytes'], 'volume size')
        art = {a: r for a, r in artifacts.items() if r['delivery_volume'] == name}
        require(set(art) == set(v['artifacts']) and len(art) == int(old['originals']), 'volume membership')
        with zipfile.ZipFile(p) as z:
            require(len(set(z.namelist())) == len(z.namelist()), 'duplicate name')
            require({x for x in z.namelist() if x.startswith('originals/')} ==
                    {r['delivery_member'] for r in art.values()}, 'changed member set')
            for a, r in art.items():
                o = z.getinfo(r['delivery_member'])
                require(o.file_size == int(r['file_size']), 'original size')
                entries.append((name, a, o.CRC, o.file_size, r['sha256']))
    return artifacts, {'volumes':len(volumes), 'originals':len(entries), 'archive_index_sha256':sha(raw),
                       'central_directory_projection':fingerprint(sorted(entries)),
                       'new_volume_names':0, 'new_original_names':0, 'whole_volume_rehashed':False}


class Storage:
    def __init__(self, base):
        self.base = base
        self.found = {}

    def blob(self, h):
        require(re.fullmatch('[a-f0-9]{64}', h), 'invalid object key')
        f = self.base/'objects'/h[:2]/h
        require(f.resolve() == f and f.is_file(), 'missing local object')
        data = f.read_bytes()
        require(sha(data) == h, 'local byte mismatch')
        self.found[h] = len(data)
        return data


def inspect(store, i, ep, artifacts):
    """Rebuild same-container project associations, then examine all unclaimed manifests."""
    from project_audit import inspect_project
    p = store.base/'cases'/i/'index.json'
    require(p.resolve() == p, 'index location')
    d = load(p)
    require(all(ep[k] == d[k] for k in ('case_id','source_sha256','reference_sha256')), i+' endpoint')
    members = {}
    roles = defaultdict(set)
    ids = set()
    for m in d['members']:
        a, name, h = m['artifact_id'], m['member'], m['sha256']
        require(a in artifacts, i+' artifact not in inventory')
        ids.add(a)
        key = (a, name)
        require(members.setdefault(key,h) == h, i+' ambiguous object')
        if h != EMPTY:
            for r in m['roles']:
                roles[r].add(h)
    hs = set(members.values()) | {ep['source_sha256'], ep['reference_sha256']}
    for h in hs - store.found.keys():
        store.blob(h)
    associated = defaultdict(set)
    children = defaultdict(dict)
    for m in d['members']:
        if not m['member'].endswith('.rs') and 'harness_entry' not in m['roles']:
            continue
        a, name = m['artifact_id'], PurePosixPath(m['member'])
        for root in name.parents:
            if (a, str(root/'Cargo.toml')) in members:
                rel = str(name.relative_to(root))
                if 'harness_entry' in m['roles']:
                    associated[a,root].add((rel, m['sha256']))
                if name.suffix == '.rs' and m['sha256'] != EMPTY:
                    children[a,root][rel] = (m['sha256'], set(m['roles']))
                break
    found = defaultdict(set)
    candidates = defaultdict(set)
    same_entry = defaultdict(set)
    extra = []
    old = []
    for (a, name), manifest in members.items():
        if PurePosixPath(name).name != 'Cargo.toml':
            continue
        root = PurePosixPath(name).parent
        lock = members.get((a,str(root/'Cargo.lock')))
        meta = inspect_project(ep, store.blob(manifest), store.blob(lock) if lock else None, str(root))
        side = meta['binding']
        if (a,root) not in associated:
            candidates[side].add((manifest, lock, meta['layout']))
            if side == 'reference' and meta['layout'] == 'direct':
                extra.append((a,root,manifest,lock,meta['lock_state']))
            continue
        items = sorted(associated[a,root])
        h = sha(json.dumps([manifest, lock, items, meta],sort_keys=True).encode())
        if side == 'old' and meta['layout'] == 'direct' and meta['lock_state'] == 'linked':
            old.append((a, root, h, frozenset(items)))
        found[h].add((a,str(root)))
        same_entry[side].update(s for _,s in items if s != EMPTY)
    require(len(d['projects']) == len(found), i+' count of views')
    for v in d['projects']:
        require(v['a_id'] == i and set((x['artifact_id'],x['root']) for x in v['instances']) ==
                found[v['view_sha256']], i+' project occurrences')
    vrows = [x for x in load(REC/'project-views.csv') if x['a_id'] == i]
    require(len(vrows) == len(found) and all(v['view_sha256'] in found and
            len(found[v['view_sha256']]) == int(v['occurrences']) for v in vrows), i+' public view set')
    # Classification counts only. A matching source file does not establish a historical execution.
    matched, locked, within, distinct, whole = set(), set(), set(), set(), set()
    pairs = defaultdict(set)
    for a, root, manifest, lock, state in extra:
        fs = children[a, root]
        for other, prev, h, expected in old:
            if not expected or any(not rel.endswith('.rs') or key == EMPTY or
                                   rel not in fs or fs[rel][0] != key or
                                   'reference_fix_source' not in fs[rel][1] for rel,key in expected):
                continue
            matched.add(h)
            if state != 'linked':
                continue
            locked.add(h)
            if a != other:
                continue
            within.add(h)
            distinct.add((h,manifest,lock))
            left = {k: v[0] for k,v in children[other,prev].items()}
            right = {k: v[0] for k,v in fs.items()}
            if left == right:
                whole.add(h)
                pairs[h].add((manifest, lock))
    ref = candidates['reference']
    checks = {r['receipt_sha256'] for r in select('p4/materials/receipts.csv', i)}
    require(checks <= set(members.values()), i+' receipt not in case')
    row = dict(a_id=i, artifact_count=len(ids), member_rows=len(d['members']), verified_objects=len(hs),
               old_views=len([r for r in vrows if r['binding']=='old']),
               reference_views=len([r for r in vrows if r['binding']=='reference']),
               other_views=sum(r['binding'] not in ('old','reference') for r in vrows),
               instances=len(associated), entry_ids=len(roles['harness_entry']),
               same_entry_across_sides=len(same_entry['old'] & same_entry['reference']),
               different_controls=len(roles['functional_test']-roles['harness_entry']),
               overlapping_controls=len(roles['functional_test'] & roles['harness_entry']),
               p4_receipt_objects=len(checks), extra_manifest_sets=sum(map(len, candidates.values())),
               extra_ref_direct=sum(z=='direct' for x,y,z in ref), extra_ref_inline=sum(z=='inline' for x,y,z in ref),
               extra_ref_with_lock=sum(bool(y) for x,y,z in ref),
               extra_ref_hint=len(candidates['reference_hint']),
               entry_matches=len(matched), both_linked=len(locked), same_artifact=len(within),
               same_indexed_rs=len(whole), distinct_manifest_pairs=len(distinct),
               exact_manifest_pairs=sum(len(v) for v in pairs.values()),
               unique_projection=sum(len(v)==1 for v in pairs.values()))
    return row


def snapshot(n, private):
    sys.path.insert(0, str(DATA.parent))
    queue = cohort(n)
    artifacts, meta = catalog()
    store = Storage(private.resolve())
    endpoints = keyed(DATA/'endpoints.csv', ids=IDS)
    rows = [inspect(store, i, endpoints[i], artifacts) for i in queue]
    meta.update(object_bytes=sum(store.found.values()), object_count=len(store.found),
                object_set_digest=fingerprint(sorted(store.found)), case_count=len(rows))
    return rows, meta


def public(n, rows, meta):
    q = cohort(n)
    require(list(q) == [r['a_id'] for r in rows] and len(rows) == meta['case_count'] == {6:8,7:50}[n],
            'queue order or membership')
    require(meta['originals'] == 431 and meta['volumes'] == 19 and not meta['new_volume_names']
            and not meta['new_original_names'] and meta['whole_volume_rehashed'] is False, 'material scope')
    require(0 < meta['object_count'] <= sum(int(r['verified_objects']) for r in rows), 'distinct object count')
    baseline = keyed(REC/'cases.csv', ids=IDS)
    pins = load(EX/'next/remaining/missing-union.csv')
    counts = Counter(a for r in pins for a in r['cases'].split())
    index = load(BULK/'deps/summary.json')
    require(index['pins'] == len(pins) == 147 and index['baseline_index']['indexed'] +
            index['added_index_records'] == len(pins) and index['exact_archives_added'] == 0,
            'dependency scan changed')
    groups = keyed(BULK/'group-review.csv', 'isolation_group')
    held = keyed(EX/'admission/v1-candidate.3/held.csv', ids=IDS)
    scopes = defaultdict(Counter)
    for v in load(REC/'project-views.csv'):
        scopes[v['a_id']]['instances'] += int(v['occurrences'])
        scopes[v['a_id']]['total'] += 1
    fields = {'old_views':'old_views', 'reference_views':'reference_views', 'entry_ids':'entry_hashes',
              'overlapping_controls':'overlaps_entry','different_controls':'distinct_from_entries'}
    for r in rows:
        i = r['a_id']
        a = {k:int(v) for k,v in r.items() if k != 'a_id'}
        require(all(v >= 0 for v in a.values()), i+' negative count')
        b, x = baseline[i], q[i]
        require(b['track'] == x['track'] == held[i]['track'] and
                x['base_status'] == held[i]['status'] == {6:'待复核',7:'阻塞'}[n] and
                x['base_decision'] == 'hold' and x['method_tuning'] == 'unknown', i+' state')
        require(counts[i] == int(x['listed_missing_pins']), i+' dependency count')
        require(set(groups[x['isolation_group']]['members'].split()) == {i, *x['also_check_usage'].split()},
                i+' group')
        require(all(a[k] == int(b[v]) for k,v in fields.items()) and
                a['old_views'] + a['reference_views'] + a['other_views'] ==
                scopes[i]['total'] == int(b['project_views']) and
                a['instances'] == scopes[i]['instances'], i+' historical evidence')
        require(a['old_views'] >= a['entry_matches'] >= a['both_linked'] >= a['same_artifact'] >=
                a['same_indexed_rs'] >= a['unique_projection'] and
                a['distinct_manifest_pairs'] >= a['exact_manifest_pairs'] >= a['same_indexed_rs'] and
                a['same_entry_across_sides'] <= a['entry_ids'], i+' match hierarchy')
        require(a['extra_ref_direct'] + a['extra_ref_inline'] <= a['extra_manifest_sets'] and
                a['extra_ref_with_lock'] <= a['extra_ref_direct'] + a['extra_ref_inline'] and
                (not a['same_artifact'] or a['extra_ref_direct'] and a['extra_ref_with_lock']),
                i+' absent manifest/lock')
        require(a['p4_receipt_objects'] == len({v['receipt_sha256'] for v in
                select('p4/materials/receipts.csv', i)}), i+' builder evidence')
    return q


def audit(n, site, prepare, further, create=False, private=None):
    sources = {str(p.relative_to(ROOT)):sha(p.read_bytes()) for p in SOURCES}
    if private:
        rows,meta = snapshot(n, private)
    else:
        require(not create, 'private materials required to originate a record')
        rows,meta = load(site/'evidence.csv'), load(site/'catalog.json')
    q = public(n,rows,meta)
    mapped = {r['a_id']:{k:int(v) for k,v in r.items() if k!='a_id'} for r in rows}
    further(mapped)
    results = prepare(mapped)
    require(set(results) == set(q) and all(len(v)==4 and all(v) for v in results.values()), 'findings')
    output = [dict(zip(SCOPE, (i,*results[i]))) for i in q]
    evidence = table(rows)
    claims = table(output)
    pins = {'inputs':sources, 'evidence_sha256':sha(evidence), 'catalog_sha256':sha(encoded(meta)),
            'findings_sha256':sha(claims)}
    compare({site/'findings.csv':claims, site/'evidence.csv':evidence,site/'catalog.json':encoded(meta),
             site/'checksums.json':encoded(pins)},create)
    print('Q%d: %d cases, %d indexed objects, %d candidate projections, no approvals (%s)' %
          (n,len(q),meta['object_count'],sum(v['unique_projection'] for v in mapped.values()),
           'private recomputation' if private else 'public verification'))


def run(n, site, prepare, further):
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('--private', action='store_true', help='verify indexed bytes and outer ZIP directory')
    p.add_argument('--create', action='store_true', help='write new records only if absent')
    args = p.parse_args()
    audit(n,site,prepare,further,args.create,ROOT.parent/'Miragent-A120-private' if args.private else None)
