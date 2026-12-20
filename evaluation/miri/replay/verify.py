"""Reconcile the frozen 409-case selection and public receipts, optionally with private originals."""
import argparse
import collections
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import dataset as v1
from calibration import require, sha

TARGET = {'host': 'aarch64-apple-darwin', 'i686': 'i686-unknown-linux-gnu'}
ROUNDS = ('r1', 'r2', 'r3', 'rebuild')
TC = 'nightly-2026-03-02'


def selection():
    data, rows, _, content = v1.load()
    v1.check(content)
    cases = {r['id']: r for r in v1.select(rows, 'semantic', True)}
    variants = [json.loads(s) for s in content['variants.jsonl'].splitlines()]
    variants = [v for v in variants if v['id'] in cases]
    require((len(cases), len(variants)) == (409, 457), 'unexpected scope')
    return data, cases, variants


def read(p):
    return json.loads(p.read_bytes())


def digest(p):
    return sha(p.read_bytes())


def identity(v):
    return v['id'] + '.' + (v['revision'] or 'default')


def diagnostic(err):
    msgs = [json.loads(s) for s in err.splitlines() if s.startswith(b'{')]
    errors = [m for m in msgs if m.get('level') == 'error']
    require(len(errors) == 2 and errors[0]['message'].startswith('Undefined Behavior:') and
            errors[1]['message'].startswith('aborting due to 1 previous error'), 'unexpected diagnostic')
    return [errors[0]['message'], [(s['line_start'], s['column_start'])
                                   for s in errors[0]['spans'] if s['is_primary']]]


def arguments(args):
    result = args.copy()
    result[result.index('--out-dir') + 1] = 'OUT'
    for i, value in enumerate(result):
        if value.startswith('--sysroot='):
            result[i] = '--sysroot=SYSROOT'
    return result


def private_row(base, data, c, v, logs):
    key = identity(v)
    target = 'i686' if v['id'] == 'M-055' else 'host'
    rev = v['revision']
    code = c['source']
    name = v['case_id'] + '.' + (rev or 'default')
    bindings, starts, outputs = [], set(), set()
    flag_set = ['--error-format=json', '--sysroot=SYSROOT', '-Dwarnings', '-Dunused',
                '-Ainternal_features', '-Zui-testing', '--out-dir', 'OUT', code, '--edition', '2021']
    flag_set.extend(v['flags'])
    if rev:
        flag_set.extend(['--cfg=' + rev, '-Cextra-filename=' + rev])
    if target == 'i686':
        flag_set.extend(['--target', TARGET[target]])
    for tag in ROUNDS:
        root = base / 'runs' / tag / target
        path = root / 'raw' / (name + '.json')
        r = read(path)
        err = path.with_suffix('.err').read_bytes()
        lines = logs[tag, target]
        label = code + (' (revision `' + rev + '`)' if rev else '') + ' ... ok'
        require(lines.count(label) == 1 and (root / 'work' / code).read_bytes() == data[code]
                and (root / 'work' / v['stderr']).read_bytes() == data[v['stderr']], key)
        require(r['source'] == code and r['source_sha'] == c['sha256'] and r['tc'] == TC
                and r['code'] == 1 and r['revision'] == (rev or 'default') and
                r['start_ns'] < r['end_ns'] and r['stderr'] == sha(err)
                and r['stdout'] == digest(path.with_suffix('.out')) == sha(b''), key)
        require(collections.Counter(arguments(r['args'])) == collections.Counter(flag_set), key)
        starts.add(r['start_ns'])
        outputs.add(sha(err))
        bindings.append(digest(path))
    require(len(starts) == len(set(bindings)) == 4 and len(outputs) == 1, key)
    signature = diagnostic(err)
    projection = base / 'runs' / 'input' / (key + '.json')
    p = read(projection)
    require(p['id'] == c['id'] and p['variant'] == key and p['code'] == 1 and
            p['sha256'] == digest(projection.parent / 'work' / key / code) == c['input_sha256']
            and p['cmd'][1:4] == ['run', TC, 'miri'] and arguments(p['cmd'][4:]) == arguments(r['args'])
            and signature == diagnostic(p['stderr'].encode()), key)
    return dict(id=c['id'], case_id=c['case_id'], configuration=key, target=TARGET[target],
                source_sha256=c['sha256'], expected_sha256=v['sha256'], arguments_sha256=sha(v1.packed(arguments(r['args']))),
                ui_receipts=bindings, stderr_sha256=sha(err), first_error_sha256=sha(v1.packed(signature)),
                input_receipt=digest(projection), input_sha256=c['input_sha256'])


def rebuild(base, data, cases, variants):
    env = read(base / 'inputs/environment.json')
    for path, hashed in env['programs'].items():
        require(digest(base / path) == hashed, path)
    logs = {}
    for tag in ROUNDS:
        for target, n in [('host', 456), ('i686', 1)]:
            folder = base / 'runs' / tag / target
            log = (folder / 'ui.log').read_text(encoding='utf-8').splitlines()
            require(f'test result: ok. {n} passed' in log and
                    len(list((folder / 'raw').glob('*.json'))) == n, tag)
            logs[tag, target] = log
            env.setdefault('logs', {})[tag + '/' + target] = digest(folder / 'ui.log')
    rows = [private_row(base, data, cases[v['id']], v, logs) for v in variants]
    return {'receipts.jsonl': v1.lines(rows), 'environment.json': v1.packed(env)}


def verify(base=None):
    data, cases, variants = selection()
    if base:
        for name, payload in rebuild(base, data, cases, variants).items():
            require((HERE / name).read_bytes() == payload, name)
    env = read(HERE / 'environment.json')
    require(env['toolchain'] == TC and set(env['sysroots']) == set(TARGET.values()), TC)
    receipts = [json.loads(s) for s in (HERE / 'receipts.jsonl').read_bytes().splitlines()]
    require(len(receipts) == len(variants), 'configuration count')
    seen = set()
    for v, row in zip(variants, receipts):
        c = cases[v['id']]
        require(row['id'] == c['id'] and row['case_id'] == c['case_id'] and row['configuration'] == identity(v)
                and row['source_sha256'] == c['sha256'] and row['input_sha256'] == c['input_sha256']
                and row['expected_sha256'] == v['sha256'] and v['expected'] == 'ub'
                and row['target'] == TARGET['i686' if c['id'] == 'M-055' else 'host'], identity(v))
        require(len(row['ui_receipts']) == 4, identity(v))
        for h in row['ui_receipts'] + [row['input_receipt']]:
            require(re.fullmatch('[0-9a-f]{64}', h) and h not in seen, identity(v))
            seen.add(h)
    checks = ''.join(f'{digest(HERE / f)}  {f}\n' for f in ('environment.json', 'receipts.jsonl'))
    require((HERE / 'SHA256SUMS').read_bytes() == checks.encode(), 'changed receipt file')
    return cases, variants, receipts


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--controlled', type=Path)
    a = p.parse_args()
    cases, variants, receipts = verify(a.controlled)
    print('Verified', len(cases), 'cases,', len(variants), 'configurations,',
          len(receipts) * 4, 'official UI observations and', len(receipts), 'masked inputs.',
          'Private records checked.' if a.controlled else 'Public records only.')
