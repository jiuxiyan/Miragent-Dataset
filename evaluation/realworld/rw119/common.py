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
DELIVERY = RW / 'P5.139'
RELEASE = RW / 'P5.145'
SCORING = BEHAVIOR = EVIDENCE = DELIVERY
DATA = ROOT / 'Miragent-RealWorld'
INPUTS = DATA / 'inputs'
SOURCES = DATA / 'sources'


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


def series(task_id):
    """Source cohort for each contiguous Real-world ID, independent of the scoring group."""
    check(isinstance(task_id, str) and re.fullmatch(r'R-[0-9]{3}', task_id)
          and 'R-001' <= task_id <= 'R-119', 'unknown Real-world ID')
    return 'A' if task_id <= 'R-090' else 'L'
