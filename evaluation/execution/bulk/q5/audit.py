"""P5.20. Reconcile legal pointers, entry roles, receipt classes and unbound bytes."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import importlib.util
import io
import json
from pathlib import Path
from zipfile import ZipFile

BASE = Path(__file__).resolve().parent
EX = BASE.parents[1]
P4 = EX / 'p4/materials'
ART = 'ART-0129'


def require(ok, why):
    if not ok:
        raise ValueError(why)


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def regular_volume(path, volume):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size == volume['bytes'], 'volume size')
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1048576), b''):
            digest.update(chunk)
    require(digest.hexdigest() == volume['sha256'], 'volume identity')


def read_unique(archive, names, name, size, key):
    require(names[name] == 1 and 0 < size <= 650000000 and archive.getinfo(name).file_size == size,
            'missing, duplicate or oversized member')
    data = archive.read(name)
    require(hashlib.sha256(data).hexdigest() == key, 'member digest')
    return data


def unbound_bytes(materials, inventory, archive, volume, candidates):
    # All member names are opaque ZIP keys. No extraction, decoding, or execution.
    specs = {}
    roles = defaultdict(set)
    for row in csv.DictReader(io.TextIOWrapper(io.BytesIO(inventory), encoding='utf-8-sig', newline='')):
        h = row['sha256']
        if row['artifact_id'] != ART or h not in candidates:
            continue
        require(not row['case_id'] and row['recovery_status'] == 'recovered_unbound_member', 'binding changed')
        name = row['recovered_path'].split('::')[-1]
        spec = (int(row['file_size']), h)
        require(specs.setdefault(name, spec) == spec, 'member collision')
        roles[h].update(filter(None, row['artifact_type'].split('|')))
    require(set(roles) == candidates, 'incomplete inventory')
    path = materials / 'materials' / volume['name']
    regular_volume(path, volume)
    with ZipFile(path) as outer:
        blob = read_unique(outer, Counter(outer.namelist()), archive['delivery_member'],
                           int(archive['file_size']), archive['sha256'])
    with ZipFile(io.BytesIO(blob)) as inner:
        names = Counter(inner.namelist())
        for name, (size, h) in specs.items():
            read_unique(inner, names, name, size, h)
    return roles, Counter(h for _, h in specs.values())


def rebuild(materials, private, ids):
    spec = importlib.util.spec_from_file_location('p4_metadata', P4 / 'audit.py')
    p4 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(p4)
    endpoints = {r['a_id']: r for r in p4.table(EX.parent / 'data/endpoints.csv', p4.EP)}
    d = materials / 'inventory-and-report'
    with ZipFile(io.BytesIO(p4.checked(d/'Miragent-Recovery-Inventory-and-Audit.zip', p4.ZIP, 'report'))) as z:
        history = {x['case_id']: x for x in map(json.loads, z.read('historical-source/original-a120.jsonl').splitlines())}
        archives = csv.DictReader(io.StringIO(z.read('recovery/Miragent-Recovery-Archive-Index.csv').decode('utf-8-sig')))
        archive, = [x for x in archives if x['artifact_id'] == ART]
        volume, = [x for x in json.loads(z.read('audit/delivery-final-integrity.json'))
                   if x['name'] == archive['delivery_volume']]
    require(set(history) == {r['case_id'] for r in endpoints.values()}, 'history scope')
    raw = p4.checked(d / 'Miragent-Recovery-Inventory.csv', p4.INV, 'inventory')
    links, seen, locations, _ = p4.candidates(raw, history, {endpoints[a]['case_id'] for a in ids})
    receipts = Counter()
    work = {}
    for a in ids:
        ep = endpoints[a]
        cid = ep['case_id']
        idx = json.loads((private / 'cases' / a / 'index.json').read_bytes())
        require(all(idx[k] == ep[k] for k in ('case_id', 'source_sha256', 'reference_sha256')), a)
        members = [r for r in idx['members'] if r['sha256'] != p4.EMPTY]
        entries = {r['sha256'] for r in members if 'harness_entry' in r['roles']}
        target = {h for role, h, _, _ in links[cid] if role == 'target'}
        anchors = {aid for role, h, aid, owner in links[cid] if role == 'target'
                   and h in entries and seen[h] == {cid} and owner in ('', cid)}
        local = {(r['artifact_id'], r['sha256']) for r in members}
        keep = {(h, aid, owner) for role, h, aid, owner in links[cid] if role == 'legal'
                and aid in anchors and owner in ('', cid) and seen[h] == {cid} and h not in target}
        bound = {h for h, aid, owner in keep if owner == cid and (aid, h) in local}
        leads = {h for h, _, _ in keep} - bound
        require(leads <= {h for h, aid, owner in keep if aid == ART and not owner}, a+' lead scope')
        for h in bound:
            p4.checked(private / 'objects' / h[:2] / h, h, a)
        _, _, audit_flags = p4.metadata(private, idx, ep, locations, receipts)
        counts = Counter()
        for (i, _, end, kind, outcome), count in receipts.items():
            if a == i:
                counts[end, kind, outcome] += count
        previous = next(r for r in rows(P4 / 'cases.csv') if r['a_id'] == a)
        level = p4.classify(a, previous['batch'], counts, audit_flags, len(bound), len(leads), 0, 0, 0)['level']
        require(level == previous['level'], a+' disposition')
        work[a] = bound, entries, leads
    raw_rows = Counter({(r['a_id'], r['receipt_sha256'], r['endpoint'], r['scope'], r['observation']): int(r['rows'])
                        for r in rows(P4 / 'receipts.csv') if r['a_id'] in ids})
    require(receipts == raw_rows, 'structured receipt drift')
    roles, copies = unbound_bytes(materials, raw, archive, volume, set().union(*(x[2] for x in work.values())))
    output = []
    for a, (bound, entries, leads) in work.items():
        counts = Counter()
        for (i, _, end, kind, outcome), n in receipts.items():
            if i == a:
                counts[(end, kind)] += n
        output.append(dict(a_id=a, bound_pointers=len(bound), bound_entry_overlap=len(bound & entries),
                           unbound_objects=len(leads), verified_unbound_members=sum(copies[h] for h in leads),
                           unbound_entry_role=sum('harness_entry' in roles[h] for h in leads),
                           unbound_functional_only=sum(roles[h] == {'functional_test'} for h in leads),
                           old_control_records=counts['old', 'control_label'],
                           reference_control_records=counts['reference', 'control_label'],
                           receipt_rows=sum(counts.values())))
    return p4.as_csv(output)


def check():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private', type=Path)
    p.add_argument('--materials', type=Path)
    p.add_argument('--write', action='store_true')
    args = p.parse_args()
    require(bool(args.private) == bool(args.materials) and (not args.write or args.private),
            'provide both --private and --materials for a controlled audit')
    q = [r for r in rows(BASE.parent/'queue.csv') if r['stage'] == 'P5.20']
    ids = [r['a_id'] for r in q]
    require(len(set(ids)) == 14 and Counter(r['batch'] for r in q) == {'Q5-1':5, 'Q5-2':5, 'Q5-3':4},
            'Q5 scope')
    target = BASE / 'inventory.csv'
    if args.private:
        data = rebuild(args.materials, args.private, ids)
        if args.write:
            target.write_bytes(data)
        require(data == target.read_bytes(), 'private object mismatch')
    actual = rows(target)
    for records in (actual, rows(BASE / 'findings.csv'), rows(BASE / 'roles.csv')):
        require([r['a_id'] for r in records] == ids and all(v.strip() for r in records for v in r.values()),
                'incomplete or reordered Q5 report')
    prev = {r['a_id']: r for r in rows(P4/'cases.csv')}
    rc = Counter()
    for r in rows(P4/'receipts.csv'):
        if r['scope'] == 'control_label':
            rc[r['a_id'], r['endpoint']] += int(r['rows'])
    for r in actual:
        a = r['a_id']
        d = {k:int(v) for k,v in r.items() if k != 'a_id'}
        require(min(d.values()) >= 0 and d['bound_pointers'] == int(prev[a]['control_pointer_hashes'])
                and d['unbound_objects'] == int(prev[a]['unconfirmed_control_hashes'])
                and d['bound_entry_overlap'] == d['bound_pointers']
                and d['unbound_objects'] == d['unbound_entry_role'] + d['unbound_functional_only']
                and d['verified_unbound_members'] >= d['unbound_objects']
                and d['old_control_records'] == rc[a, 'old']
                and d['reference_control_records'] == rc[a, 'reference']
                and d['receipt_rows'] == int(prev[a]['receipt_rows']), a)
    print('Q5', 'private + public' if args.private else 'public only', '14 IDs',
          {k:sum(int(r[k]) for r in actual) for k in actual[0] if k != 'a_id'})


if __name__ == '__main__':
    check()
