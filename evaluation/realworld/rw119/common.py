"""Canonical encodings and strict, path-relative readers for the 119-task release."""
import csv
import hashlib
import io
import json
import re
from collections import Counter
from pathlib import Path

RW = Path(__file__).resolve().parents[1]
ROOT = RW.parents[1]
EX = ROOT / 'evaluation/execution'
REPAIR = EX / 'repair'
RR = EX / 'regression_review/P5.123'
BASE = RW / 'P5.134'
EVIDENCE = RW / 'P5.135'
BEHAVIOR = RW / 'P5.136'
SCORING = RW / 'P5.137'
SPLIT = RW / 'P5.138'
DELIVERY = RW / 'P5.139'
PARENT = '63712ae5fdf3feb6d13da6d714d44e62595ef668'
DEFAULT_PRIVATE = ROOT.parent / 'Miragent-A120-private'


def check(ok, what):
    if not ok:
        raise ValueError(what)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(value):
    return type(value) is str and bool(re.fullmatch('[0-9a-f]{64}', value)) and value != '0' * 64


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(',', ':')).encode()


def mark(obj):
    return sha(canonical(obj))


def packed(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False, indent=2) + '\n').encode()


def jsonlines(seq):
    return b''.join(canonical(x) + b'\n' for x in seq)


def csvbytes(rows):
    s = io.StringIO(newline='')
    w = csv.DictWriter(s, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    return s.getvalue().encode()


def unique(pairs):
    obj = dict(pairs)
    check(len(obj) == len(pairs), 'duplicate object key')
    return obj


def invalid(_):
    raise ValueError('non-finite number')


def parse(raw):
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def read(p):
    check(p.is_file() and p.resolve() == p.absolute(), 'missing or redirected file ' + p.name)
    return p.read_bytes()


def load(p):
    return parse(read(p))


def records(p):
    return [parse(line) for line in read(p).splitlines()]


def table(p):
    reader = csv.DictReader(io.StringIO(read(p).decode('utf-8-sig')))
    rows = list(reader)
    check(len(set(reader.fieldnames)) == len(reader.fieldnames)
          and all(None not in r and None not in r.values() for r in rows), p.name + ' columns')
    return rows


def index(rows, key='a_id'):
    result = {x[key]: x for x in rows}
    check(len(result) == len(rows), 'duplicate ' + key)
    return result


def ids(path, key='a_id'):
    return index(records(path), key)


def verify_files(directory, data, create=False):
    """Never overwrite a published file. Creation is opt-in for the initial build only."""
    for name, raw in data.items():
        p = directory / name
        if create and not p.exists():
            directory.mkdir(exist_ok=True)
            with p.open('xb') as stream:
                stream.write(raw)
        check(read(p) == raw, 'rebuild mismatch ' + directory.name + '/' + name)


class Snapshot:
    def __init__(self):
        self.inputs, self.admitted, self.formal, self.freeze = [
            ids(BASE / (name + '.jsonl')) for name in ('input_manifest', 'admitted', 'formal', 'freeze')]
        self.status = ids(BASE / 'status.jsonl', 'id')
        self.reqs = table(BASE / 'requirements.csv')
        self.all = sorted(self.admitted)
        self.a = [i for i in self.all if i.startswith('A-')]
        self.l = [i for i in self.all if i.startswith('L-')]
        self.configs = {i: [x for x in self.reqs if x['a_id'] == i] for i in self.all}
        self.old_suite = index(load(REPAIR / 'P5.88/suite.json')['tasks'])
        check(len(self.all) == 119 and len(self.a) == 90 and len(self.l) == 29 and
              all(sorted(t) == self.all for t in (self.inputs, self.formal, self.freeze)), 'frozen members')
        check(len(index(self.reqs, 'binding')) == 456 and len(index(self.reqs, 'binding')) ==
              sum(map(len, self.configs.values())), 'configurations')
        check(len({x['group'] for x in self.admitted.values()}) == 111 and
              sum(len(set(x['selector'] for x in rows)) for rows in self.configs.values()) == 172, 'scope')
        check(Counter(x['status'] for x in self.status.values()) ==
              dict(admitted=29, blocked=16, duplicate_legacy=1, same_formal=9, same_excluded=5, excluded_std=2)
              and {i for i, x in self.status.items() if x['status'] == 'admitted'} == set(self.l), 'L62 census')
        for i in self.all:
            t, a, frozen = self.formal[i], self.admitted[i], self.freeze[i]
            rows = self.configs[i]
            check(frozen['in_freeze'] and a['contract'] == t['contract'] == frozen['contract']
                  and len(rows) == a['configurations'] == a['passed'] and
                  len({q['selector'] for q in rows}) == a['goals'] and
                  all(q['group'] == a['group'] == t['group'] and q['contract'] == a['contract']
                      for q in rows) and self.inputs[i]['source_sha256'] == t['original_archive'], i)
            if i in self.a:
                check(self.old_suite[i]['id'] == t['contract'], 'A contract ' + i)
