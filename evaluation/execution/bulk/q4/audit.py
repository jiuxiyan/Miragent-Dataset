"""P5.19. Check a redacted control inventory, optionally against the sealed objects."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re

BASE = Path(__file__).resolve().parent
EX = BASE.parents[1]
EMPTY = hashlib.sha256(b'').hexdigest()


def require(flag, why):
    if not flag:
        raise ValueError(why)


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def table(data):
    out = io.StringIO(newline='')
    w = csv.DictWriter(out, fieldnames=list(data[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(data)
    return out.getvalue().encode('utf-8-sig')


def verify_object(root, digest):
    require(re.fullmatch('[0-9a-f]{64}', digest), 'invalid object key')
    path = root / 'objects' / digest[:2] / digest
    require(path.is_file() and not path.is_symlink(), 'missing private object')
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == digest, 'changed object')
    return data


def inventory(private, ids):
    """Never open a harness. Count surface markers on distinct functional objects only."""
    endpoints = {r['a_id']: r for r in rows(EX.parent / 'data/endpoints.csv')}
    results = []
    for a in ids:
        idx = json.loads((private / 'cases' / a / 'index.json').read_bytes())
        require(all(idx[k] == endpoints[a][k] for k in ('case_id', 'source_sha256', 'reference_sha256')), a)
        members = [m for m in idx['members'] if m['sha256'] != EMPTY]
        entries = {m['sha256'] for m in members if 'harness_entry' in m['roles']}
        functional = [m for m in members if 'functional_test' in m['roles']]
        digests = {m['sha256'] for m in functional}
        separate = digests - entries
        hints = []
        for key in sorted(separate):
            raw = verify_object(private, key).decode('utf-8')
            # Lexical clues only. No Rust parsing, expansion, compilation or execution.
            cleaned = re.sub(r'//[^\n]*|/\*.*?\*/|"(?:[^"\\]|\\.)*"', ' ', raw, flags=re.S)
            assertions = len(re.findall(r'\bassert(?:_eq|_ne)?\s*!', cleaned))
            hints.append((assertions, bool(re.search(r'\bunsafe\b', cleaned))))
        eligible_rows = [m for m in functional if m['sha256'] in separate]
        results.append(dict(a_id=a, functional_rows=len(functional), entry_overlap=len(digests & entries),
                            separate_rows=len(eligible_rows), distinct_objects=len(separate),
                            repeated_rows=len(eligible_rows)-len(separate),
                            with_assert_marker=sum(n > 0 for n, _ in hints),
                            without_assert_marker=sum(n == 0 for n, _ in hints),
                            with_unsafe_marker=sum(flag for _, flag in hints),
                            reference_role_objects=len({m['sha256'] for m in eligible_rows
                                                        if 'reference_fix_source' in m['roles']})))
    return results


def check():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private', type=Path)
    p.add_argument('--write', action='store_true')
    args = p.parse_args()
    require(not args.write or args.private, '--write requires --private')
    q = [r for r in rows(BASE.parent / 'queue.csv') if r['stage'] == 'P5.19']
    ids = [r['a_id'] for r in q]
    require(len(set(ids)) == len(q) == 8 and len({r['isolation_group'] for r in q}) == 7, 'Q4 scope')
    target = BASE / 'inventory.csv'
    if args.private:
        data = table(inventory(args.private, ids))
        if args.write:
            target.write_bytes(data)
        require(target.read_bytes() == data, 'private inventory mismatch')
    prior = {r['a_id']: r for r in rows(EX / 'p4/scope/cases.csv')}
    actual = rows(target)
    for records in (actual, rows(BASE / 'findings.csv'), rows(BASE / 'behavior.csv')):
        require([r['a_id'] for r in records] == ids and all(v.strip() for r in records for v in r.values()),
                'incomplete or reordered Q4 report')
    for r in actual:
        a = r['a_id']
        d = {k: int(v) for k, v in r.items() if k != 'a_id'}
        require(min(d.values()) >= 0 and d['entry_overlap'] == int(prior[a]['exclude_overlapping'])
                and d['distinct_objects'] == int(prior[a]['distinct_to_audit'])
                and d['distinct_objects'] + d['repeated_rows'] == d['separate_rows']
                and d['separate_rows'] + d['entry_overlap'] <= d['functional_rows']
                and d['with_assert_marker'] + d['without_assert_marker'] == d['distinct_objects']
                and max(d['reference_role_objects'], d['with_unsafe_marker']) <= d['distinct_objects'], a)
    print('Q4', 'private + public' if args.private else 'public only', '8 IDs',
          {k: sum(int(r[k]) for r in actual) for k in actual[0] if k != 'a_id'})


if __name__ == '__main__':
    check()
