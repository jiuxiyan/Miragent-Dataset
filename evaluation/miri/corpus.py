"""Frozen Miragent Miri v1: verify the upstream trees and derive input metadata."""
import csv
import hashlib
import re
import shlex
from collections import Counter
from pathlib import Path, PurePosixPath

from calibration import FIELDS, REJECTIONS, RUNS, require, sha

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / 'Miragent-Miri' / 'upstream'
EVIDENCE = HERE / 'evidence'
RELEASE = HERE / 'v1'
UPSTREAM = 'https://github.com/rust-lang/miri'
PIN = '2cab98f640cf916892286079ba58949d71fc639b'
FAIL_TREE = '3c92e798d8478346b796d82e69c100cb84f13776'
UTILS_TREE = 'ecd875e34cc2ee8cc7367ad57a58a17a823626bd'
LATER = '4914956fcc9f1e0f1965e4b1ef79b757d40a1152'
LATER_TREE = 'f756a6a09d3f8dac0f0723708846787a4e86d09d'
LICENSES = {'LICENSE-MIT': '31aa79387f27e730e33d871925e152e35e428031',
            'LICENSE-APACHE': '1b5ec8b78e237b5c3b3d812a7c0a6589d0f7161d'}
EVIDENCE_SHA = {
    'calibration.csv': '79390bc52ea0161975d0af0d5ae15b6516bf645bc51015e904f3bf4da5d7a633',
    'semantic-exclusions.csv': '90620e75465be92d53b1dabd2f2f76caf860c552567eb9f858bdfd61c6095f64',
    'upstream-20261219.ls-tree': '40e940e9d7927127a854b3c28484d6745c421942c5b70942a0602e209f6d1e6d',
}
SUPPORT = ('mod.rs', 'macros.rs', 'fs.rs', 'io.rs', 'miri_extern.rs')
SKIP_FILES = set("""
no_main.rs miri_start_wrong_sig.rs rustc-error.rs rustc-error2.rs type-too-large.rs
deny_lint.rs unsupported_foreign_function.rs extern-type-field-offset.rs extern_static.rs
extern_static_in_const.rs extern_static_wrong_size.rs intrinsic_fallback_is_spec.rs
""".split())
SKIP_DIRS = {'fail-dep', 'shims', 'native-lib', 'tls', 'panic'}
PATTERNS = {
    'no_main': r'#!\s*\[\s*no_main\s*\]',
    'no_std': r'#!\s*\[\s*no_std\s*\]',
    'extern_block': r'^\s*extern\s+"[A-Za-z0-9-]+"\s*\{',
    'lang_item': r'#\[lang\s*=',
    'panic_handler': r'#\[panic_handler\]',
    'build_helper': r'build_helper',
}
REASONS = {
    'directory': '历史规则排除该目录', 'filename': '历史规则按文件名排除',
    'missing_main': '未匹配到 main 函数', 'no_main': '声明 no_main',
    'no_std': '声明 no_std', 'extern_block': '匹配到外部声明块',
    'lang_item': '需要语言项', 'panic_handler': '自定义 panic 处理', 'build_helper': '依赖构建助手',
}
DIAG = {'ub': '未定义行为', 'leak': '内存泄漏', 'abort': '异常终止', 'rustc': '编译期错误',
        'unsupported': '不支持的操作', 'deadlock': '死锁', 'mixed': '配置间不同'}
STATUS = {'semantic': '语义子集', 'historical_only': '仅历史集', 'filtered': '初筛排除'}
DRIFT = {'same': '一致', 'changed': '同路径有改动', 'absent': '原路径已不在', 'added': '后续新增路径'}


def git_hash(kind, data):
    return hashlib.sha1(f'{kind} {len(data)}\0'.encode() + data).hexdigest()


def tree_id(blobs):
    """Recreate a Git tree of 100644 blobs, including Git's directory sort order."""
    files, directories = {}, {}
    for path, digest in blobs.items():
        name, sep, tail = path.partition('/')
        require(name not in ('', '.', '..') and name not in files, path)
        if sep:
            directories.setdefault(name, {})[tail] = digest
        else:
            require(name not in directories, path)
            files[name] = b'100644 ' + name.encode() + b'\0' + bytes.fromhex(digest)
    for name, children in directories.items():
        files[name + '/'] = b'40000 ' + name.encode() + b'\0' + bytes.fromhex(tree_id(children))
    return git_hash('tree', b''.join(files[k] for k in sorted(files)))


def source_files():
    require(not SOURCE.is_symlink(), 'source symlink')
    data = {}
    for path in SOURCE.rglob('*'):
        require(not path.is_symlink(), path)
        if path.is_dir():
            continue
        require(path.is_file(), path)
        data[path.relative_to(SOURCE).as_posix()] = path.read_bytes()
    require(len(data) == 1071, 'unexpected upstream file count')
    for name, digest in LICENSES.items():
        require(git_hash('blob', data[name]) == digest, name)
    for name, expected in [('fail', FAIL_TREE), ('utils', UTILS_TREE)]:
        prefix = f'tests/{name}/'
        hashes = {p[len(prefix):]: git_hash('blob', b) for p, b in data.items() if p.startswith(prefix)}
        require(tree_id(hashes) == expected, f'upstream tests/{name} tree mismatch')
    return data


def comparison():
    blobs = {}
    for line in (EVIDENCE / 'upstream-20261219.ls-tree').read_text(encoding='utf-8').splitlines():
        meta, path = line.split('\t')
        mode, kind, oid = meta.split()
        require((mode, kind) == ('100644', 'blob') and path not in blobs, path)
        blobs[path] = oid
    require(tree_id(blobs) == LATER_TREE, 'upstream comparison mismatch')
    return {p: oid for p, oid in blobs.items() if p.endswith('.rs')}


def read_evidence():
    require({p.name for p in EVIDENCE.iterdir()} == set(EVIDENCE_SHA), 'unexpected evidence files')
    for name, digest in EVIDENCE_SHA.items():
        path = EVIDENCE / name
        require(not path.is_symlink() and sha(path.read_bytes()) == digest, name)
    result = {}
    with (EVIDENCE / 'calibration.csv').open(encoding='utf-8', newline='') as f:
        reader = csv.DictReader(f)
        require(reader.fieldnames == list(FIELDS), 'calibration columns')
        for row in reader:
            cid = row.pop('case_id')
            source_sha = row.pop('sha256')
            counts = {k: int(v) for k, v in row.items()}
            require(cid not in result and min(counts.values()) >= 0, cid)
            require(counts['profiles'] == counts['passed_profiles'] > 0 and counts['tests'] > 0, cid)
            require(sum(counts[k] for k in REJECTIONS) == 4, cid)
            require(sum(counts[k] for k in RUNS) == 4 * counts['profiles'], cid)
            result[cid] = dict(sha256=source_sha, **counts)
    with (EVIDENCE / 'semantic-exclusions.csv').open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
        exclusions = {r['case_id']: (r['reason'], r['研判依据']) for r in rows}
    require(len(result) == 423 and len(rows) == len(exclusions) == 15 and not result.keys() & exclusions.keys(),
            'invalid semantic split')
    return result, exclusions


def filtered(rel, text):
    """Preserve the historical lexical rule. It never promised standalone compilation."""
    path = PurePosixPath(rel)
    if set(path.parts[:-1]) & SKIP_DIRS:
        return 'directory'
    if path.name in SKIP_FILES:
        return 'filename'
    if not re.search(r'\bfn\s+main\s*\(', text):
        return 'missing_main'
    return next((name for name, pattern in PATTERNS.items() if re.search(pattern, text, re.M)), None)


def directives(text):
    # Only execution directives are exposed. No expected errors or normalization regexes.
    result = {k: [] for k in ('revisions', 'compile_flags', 'only_target', 'ignore_target', 'ignore_bitwidth')}
    scoped = {}
    for line in text.splitlines():
        if not re.match(r'^\s*//\s*@', line):
            continue
        match = re.fullmatch(r'\s*//\s*@(?:\[([\w_]+)\])?\s*([\w-]+):\s*(.*)', line)
        require(match, 'unknown directive syntax')
        rev, name, value = match.groups()
        if name in ('normalize-stderr-test', 'error-in-other-file'):
            continue
        key = name.replace('-', '_')
        require(key in result and (not rev or name == 'compile-flags'), 'unknown directive ' + name)
        target = scoped.setdefault(rev, []) if rev else result[key]
        target.extend(shlex.split(value, comments=True))
    require(set(scoped) <= set(result['revisions']), 'dangling revision')
    result['revision_flags'] = scoped
    return result


def diagnostic(stderr):
    # Classify first error, not incidental words in notes or source excerpts.
    first = next(s for s in stderr.decode().splitlines() if s.startswith('error'))
    for prefix, label in [('error: Undefined Behavior:', 'ub'), ('error: memory leaked:', 'leak'),
                          ('error: abnormal termination:', 'abort'), ('error[E', 'rustc'),
                          ('error: unsupported operation:', 'unsupported'),
                          ('error: the evaluated program deadlocked', 'deadlock')]:
        if first.startswith(prefix):
            return label
    raise ValueError('unrecognized first error: ' + first[:70])


def masked(text):
    """Specific to the pinned sources. No block comments or multiline literals in the 438."""
    result = []
    for line in text.splitlines():
        code = line.partition('//')[0]
        require(code.count('"') % 2 == 0 and '/*' not in code, 'source needs a full Rust lexer')
        result.append(code.rstrip())
    return ('\n'.join(result) + '\n').encode()


def profile_rows(case, data):
    d = case['directives']
    result = []
    for rev in d['revisions'] or [None]:
        suffix = f'.{rev}.stderr' if rev else '.stderr'
        errpath = case['source'][:-3] + suffix
        payload = data[errpath]
        flags = d['compile_flags'] + d['revision_flags'].get(rev, [])
        result.append(dict(id=case['id'], case_id=case['case_id'], revision=rev, flags=flags,
                           expected=diagnostic(payload), stderr=errpath, sha256=sha(payload)))
    return result


def collect(data):
    later = comparison()
    calibrated, excluded = read_evidence()
    rows, profiles, drift = [], [], []
    prefix = 'tests/fail/'
    raw = {p[len(prefix):]: b for p, b in data.items() if p.startswith(prefix) and p.endswith('.rs')}
    groups = {}
    number = 0
    for rel in sorted(raw.keys() | later.keys()):
        old = git_hash('blob', raw[rel]) if rel in raw else None
        new = later.get(rel)
        change = 'added' if not old else 'absent' if not new else 'same' if new == old else 'changed'
        if change != 'same':
            drift.append((rel, change, old, new))
        if not old:
            continue
        text = raw[rel].decode()
        cid = rel[:-3].replace('/', '__')
        category = rel.split('/')[0] if '/' in rel else '_root'
        entry = dict(case_id=cid, category=category, source=prefix + rel, sha256=sha(raw[rel]),
                     size_bytes=len(raw[rel]), upstream_change=change)
        rows.append(entry)
        reason = filtered(rel, text)
        if reason:
            entry.update(status='filtered', reason=reason, detail=REASONS[reason])
            continue
        number += 1
        ident = f'M-{number:03d}'
        detail = directives(text)
        support = bool(re.search(r'^mod utils;', text, re.M))
        source = masked(text)
        core = b'\n'.join(line.strip() for line in source.splitlines() if line.strip())
        group = groups.setdefault(sha(core), ident)
        entry.update(id=ident, directives=detail, needs_utils=support, input_sha256=sha(source),
                     input_group=group)
        if cid in calibrated:
            checks = calibrated[cid].copy()
            require(checks.pop('sha256') == entry['sha256'], cid)
            entry.update(status='semantic', semantic=dict(level='P', **checks))
        else:
            reason, explanation = excluded[cid]
            entry.update(status='historical_only', reason=reason, detail=explanation)
        variants = profile_rows(entry, data)
        profiles.extend(variants)
        kinds = {p['expected'] for p in variants}
        entry.update(variants=len(variants), expected=next(iter(kinds)) if len(kinds) == 1 else 'mixed')
    require(len(rows) == len({c['case_id'] for c in rows}) == len({c['sha256'] for c in rows}) == 503,
            'duplicate or missing cases')
    require(Counter(c['status'] for c in rows) == dict(filtered=65, historical_only=15, semantic=423),
            'wrong membership')
    require(len({p['stderr'] for p in profiles}) == len(profiles) == 489, 'unexpected UI revisions')
    return rows, profiles, drift
