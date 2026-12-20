"""Miragent Miri 409 正式评测集：规范编码与严格的相对路径读取。只需 Python 3.9+ 标准库。"""
import csv
import hashlib
import io
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
MIRI = HERE.parent
ROOT = MIRI.parents[1]
UPSTREAM = ROOT / 'Miragent-Miri/upstream'
V1 = MIRI / 'v1'
QUEUE = MIRI / 'plan-409/queue.csv'
ENVIRONMENT = MIRI / 'replay/environment.json'
SCHEMA_SUITE = 'miragent-miri-409-suite/1'
SCHEMA_HISTORY = 'miragent-miri-409-histories/1'
SCHEMA_REQUEST = 'miragent-miri-409-request/1'
SCHEMA_STORE = 'miragent-miri-409-store/1'
QUEUE_SHA = '0fa552b86413209ebed6b29c76d5d55632921ac191683d68ceeedecd3530344b'
PLAN_COMMIT = '43c81786e5326f3604841f51a7fbb1da0994937b'
REPLAY_BASELINE = '333cf8a3d1aa496abe10dbce26ff53a17addacff'
UPSTREAM_COMMIT = '2cab98f640cf916892286079ba58949d71fc639b'
COUNTS = dict(tasks=409, ui=457, groups=408, batches=22, inherited_profiles=585, inherited_tests=1227)
STATES = ('queued', 'specified', 'paired', 'calibrated', 'rebuilt', 'accepted', 'blocked')
SCOPES = ('direct', 'structural')
DRILL_ROLES = ('equiv', 'omit', 'wrong')
ENTRY = 'src/main.rs'
SUPPORT = ('mod.rs', 'macros.rs', 'fs.rs', 'io.rs', 'miri_extern.rs')
LICENSES = {'LICENSE-MIT': '31aa79387f27e730e33d871925e152e35e428031',
            'LICENSE-APACHE': '1b5ec8b78e237b5c3b3d812a7c0a6589d0f7161d'}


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


def csvbytes(rows, header=None):
    """rows 为字典列表；header 缺省取首行的键。空表必须给出 header。"""
    header = list(header or rows[0])
    buf = io.StringIO(newline='')
    writer = csv.DictWriter(buf, fieldnames=header, lineterminator='\n')
    writer.writeheader()
    for row in rows:
        writer.writerow({k: ('' if row.get(k) is None else row.get(k)) for k in header})
    return buf.getvalue().encode()


def _unique(pairs):
    obj = dict(pairs)
    check(len(obj) == len(pairs), 'duplicate object key')
    return obj


def _invalid(_):
    raise ValueError('non-finite number')


def parse(raw):
    """规范解析：拒绝重复键与非有限数。"""
    return json.loads(raw, object_pairs_hook=_unique, parse_constant=_invalid)


def text(data):
    """解析为文本；拒绝畸形输入。"""
    out = data.decode('utf-8')
    check(not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', out) and '\r' not in out, 'control characters in text')
    return out


def read(path):
    path = Path(path)
    check(path.is_file() and not path.is_symlink() and path.resolve() == path.absolute(), 'missing or redirected file ' + path.name)
    return path.read_bytes()


def load(path):
    return parse(read(path))


def records(path):
    return [parse(line) for line in read(path).splitlines()]


def table(path):
    reader = csv.DictReader(io.StringIO(read(path).decode('utf-8-sig')))
    rows = list(reader)
    check(len(set(reader.fieldnames)) == len(reader.fieldnames) and reader.fieldnames[0] is not None
          and all(None not in r and None not in r.values() for r in rows), Path(path).name + ' columns')
    return rows


def index(rows, key='id'):
    result = {x[key]: x for x in rows}
    check(len(result) == len(rows), 'duplicate ' + key)
    return result


def masked(source):
    """方法可见输入：删除全部行注释。与 v1 的 corpus.masked 相同。"""
    check('/*' not in source, 'source needs a full Rust lexer')
    return ''.join(line.partition('//')[0].rstrip() + '\n' for line in source.splitlines())


def queue():
    """409 题初始计划，只读基线。"""
    check(sha(read(QUEUE)) == QUEUE_SHA, 'queue.csv digest changed')
    rows = table(QUEUE)
    check(len(rows) == COUNTS['tasks'] and len(index(rows)) == COUNTS['tasks']
          and sum(int(r['ui_count']) for r in rows) == COUNTS['ui']
          and len({r['input_group'] for r in rows}) == COUNTS['groups']
          and {r['batch'] for r in rows} == {'B%02d' % i for i in range(COUNTS['batches'])}, 'queue membership')
    return rows
