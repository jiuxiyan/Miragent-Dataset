"""Canonical encodings and strict readers for the Miri release."""
import csv
import hashlib
import io
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / 'Miragent-Miri'
INPUTS = DATA / 'inputs'
SCHEMA_HISTORY = 'miragent-miri-407-histories/1'
# Wire formats for requests and evidence in this release.
SCHEMA_REQUEST = 'miragent-miri-407-request/1'
SCHEMA_STORE = 'miragent-miri-407-store/1'
UPSTREAM_COMMIT = '2cab98f640cf916892286079ba58949d71fc639b'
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
    """Write rows in column order. The first row supplies the default header. Empty tables require an explicit header."""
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
    """Reject duplicate keys and non-finite numbers when parsing JSON."""
    return json.loads(raw, object_pairs_hook=_unique, parse_constant=_invalid)


def text(data):
    """Decode UTF-8 and reject malformed input or unexpected control characters."""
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
    """Remove all line comments to produce the same method input as corpus.masked."""
    check('/*' not in source, 'source needs a full Rust lexer')
    return ''.join(line.partition('//')[0].rstrip() + '\n' for line in source.splitlines())
