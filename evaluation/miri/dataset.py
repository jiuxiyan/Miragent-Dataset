#!/usr/bin/env python3
"""Offline verification and input export for Miragent Miri v1. Never runs test code."""
import argparse
from collections import Counter
import csv
import io
import json
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calibration
import corpus as c
from calibration import require, sha


def packed(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode()


def lines(rows):
    return b''.join((json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n').encode()
                    for r in rows)


def table(header, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator='\n')
    w.writerow(header)
    w.writerows(rows)
    return buf.getvalue().encode()


def summary(rows, profiles, drift):
    def stats(items):
        ids = {x['id'] for x in items}
        variants = [p for p in profiles if p['id'] in ids]
        return dict(cases=len(items), ui_variants=len(variants),
                    input_groups=len({x['input_group'] for x in items}),
                    multirevision=sum(x['variants'] > 1 for x in items),
                    with_helpers=sum(x['needs_utils'] for x in items),
                    target_limited=sum(any(x['directives'][k] for k in
                                           ('only_target', 'ignore_target', 'ignore_bitwidth')) for x in items),
                    categories=Counter(x['category'] for x in items),
                    case_expectations=Counter(x['expected'] for x in items),
                    ui_expectations=Counter(x['expected'] for x in variants),
                    upstream_change=Counter(x['upstream_change'] for x in items))

    history = [x for x in rows if 'id' in x]
    semantic = [x for x in history if x['status'] == 'semantic']
    cal = Counter()
    for x in semantic:
        cal.update({k: v for k, v in x['semantic'].items() if k != 'level'})
    require((cal['tests'], cal['profiles'], cal['passed_profiles']) == (1269, 601, 601), 'control totals')
    return {
        'dataset': 'Miragent Miri v1', 'release_date': '2026-12-20',
        'upstream': dict(repository=c.UPSTREAM, commit=c.PIN, fail_tree=c.FAIL_TREE,
                         utils_tree=c.UTILS_TREE, rust_edition='2021', license='MIT OR Apache-2.0',
                         raw_sources=len(rows), expected_stderr=558, support_sources=8),
        'comparison': dict(commit=c.LATER, fail_tree=c.LATER_TREE, sources=566,
                           same=sum(r['upstream_change'] == 'same' for r in rows),
                           **Counter(d[1] for d in drift)),
        'filtered': Counter(x['reason'] for x in rows if x['status'] == 'filtered'),
        'historical_only': Counter(x['reason'] for x in history if x['status'] == 'historical_only'),
        'historical': stats(history), 'semantic': stats(semantic),
        'semantic_calibration': dict(
            level='P', reference_cases=len(semantic), controls=len(semantic)*4,
            cases_by_test_failed=Counter(str(x['semantic']['test_failed']) for x in semantic),
            platform='aarch64-apple-darwin', rustc_commit='4f14395c37db4c1be874e6b0ace6721674223c22',
            cargo='1.94.0-nightly (3861f60f6 2025-12-19)', miri='0.1.0 (4f14395c37 2025-12-22)',
            runner_sha256=calibration.RUNNER, frozen_manifest_sha256=calibration.FROZEN, **cal),
    }


def render(rows, profiles, drift, stats):
    tasks = [r for r in rows if 'id' in r]
    index = []
    for r in rows:
        s = r.get('semantic', {})
        index.append([r.get('id', ''), r['case_id'], c.STATUS[r['status']], r['category'],
                      c.DIAG.get(r.get('expected'), ''), r.get('variants'), int(r['needs_utils']) if 'id' in r else '',
                      s.get('tests'), s.get('profiles'), c.DRIFT[r['upstream_change']],
                      r.get('detail', ''), r['source'], r['sha256'], r.get('input_group', ''),
                      s.get('test_failed')])
    header = ['编号', 'case_id', '范围', '目录分类', '首条错误类型', 'UI配置数', '需要utils',
              '留出测试数', '语义配置数', '上游对照', '排除说明', '源码路径', 'SHA-256', '输入组', '全部配置测试失败的错误对照数']
    template = (c.HERE / 'viewer.html.in').read_text(encoding='utf-8')
    require(template.count('@@ROWS@@') == 1, 'viewer template')
    payload = json.dumps(index, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    content = {
        'summary.json': packed(stats),
        'cases.jsonl': lines(tasks),
        'semantic.jsonl': lines(dict(id=r['id'], case_id=r['case_id'], sha256=r['sha256'],
                                     **r['semantic']) for r in tasks if r['status'] == 'semantic'),
        'variants.jsonl': lines(profiles),
        'groups.csv': table(['id', 'case_id', 'input_group', 'input_sha256', 'scope'],
                            ((r['id'], r['case_id'], r['input_group'], r['input_sha256'], r['status'])
                             for r in tasks)),
        'index.zh.csv': table(header, index),
        'exclusions.csv': table(['case_id', 'stage', 'reason', '说明', 'source', 'sha256'],
                                ((r['case_id'], 'initial' if r['status'] == 'filtered' else 'semantic',
                                  r['reason'], r['detail'], r['source'], r['sha256'])
                                 for r in rows if 'reason' in r)),
        'upstream-diff.csv': table(['relative_path', 'change', 'frozen_blob', 'later_blob'], drift),
        'index.html': template.replace('@@ROWS@@', payload).encode(),
    }
    content['SHA256SUMS'] = ''.join(f'{sha(value)}  {name}\n' for name, value in sorted(content.items())).encode()
    return content


def load():
    data = c.source_files()
    rows, profiles, drift = c.collect(data)
    stats = summary(rows, profiles, drift)
    return data, rows, stats, render(rows, profiles, drift, stats)


def check(content, write=False):
    require(not c.RELEASE.is_symlink(), 'invalid release directory')
    if write:
        c.RELEASE.mkdir(exist_ok=True)
    for name, data in content.items():
        dest = c.RELEASE / name
        require(not dest.is_symlink(), name)
        if write:
            dest.write_bytes(data)
        require(dest.read_bytes() == data, 'stale or changed artifact: ' + name)
    require({f.name for f in c.RELEASE.iterdir()} == set(content), 'unexpected release files')


def select(rows, scope, only_ub=False, ids=None):
    chosen = [r for r in rows if 'id' in r and (scope == 'historical' or r['status'] == 'semantic')
              and (not only_ub or r['expected'] == 'ub')]
    if ids:
        wanted = set(ids)
        chosen = [r for r in chosen if r['id'] in wanted]
        require(len(chosen) == len(ids), 'duplicate, unknown or out-of-scope ID')
    require(chosen, 'empty selection')
    return chosen


def export(out, data, chosen):
    """Send the method only its masked input tree, never metadata or expected errors."""
    target = out.resolve()
    require(target != c.ROOT and c.ROOT not in target.parents, 'export outside the repository')
    require(not out.is_symlink() and not target.exists(), 'destination already exists')
    require(target.parent.is_dir(), 'missing parent directory')
    inputs = []
    files = {}
    for r in chosen:
        ident = r['id']
        text = data[r['source']].decode()
        entry = 'src/main.rs'
        if r['needs_utils']:
            match = re.search(r'#\[path = "((?:\.\./)+)utils/mod.rs"\]', text)
            require(match, ident)
            entry = 'src/' + 'nested/' * (match[1].count('../') - 1) + 'main.rs'
            for name in c.SUPPORT:
                files[f'{ident}/utils/{name}'] = data['tests/utils/' + name]
        path = ident + '/' + entry
        files[path] = c.masked(text)
        require(sha(files[path]) == r['input_sha256'], ident)
        inputs.append(dict(id=ident, entry=path, edition='2021', sha256=r['input_sha256']))
    for name in c.LICENSES:
        files[name] = data[name]
    files['inputs.jsonl'] = lines(inputs)
    target.mkdir(mode=0o700)
    for name, payload in files.items():
        dest = target / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open('xb') as f:
            f.write(payload)
        require(dest.read_bytes() == payload, 'export mismatch: ' + name)
    return dict(cases=len(inputs), directory=str(target), inventory_sha256=sha(files['inputs.jsonl']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    sub.add_parser('summary')
    sub.add_parser('build', help='rebuild generated v1 files from the pinned inputs')
    verify = sub.add_parser('verify')
    verify.add_argument('--controlled', type=Path, help='optional private suite directory')
    verify.add_argument('--receipts', type=Path, help='existing private calibration results')
    exp = sub.add_parser('export')
    exp.add_argument('--scope', choices=['historical', 'semantic'], required=True)
    exp.add_argument('--only-ub', action='store_true', help='all upstream revisions must expect UB')
    exp.add_argument('--id', action='append', help='M-001 etc., repeatable')
    exp.add_argument('--out', type=Path, required=True, help='new directory outside the checkout')
    args = parser.parse_args()
    data, rows, stats, content = load()
    check(content, args.action == 'build')
    if args.action == 'summary':
        print(packed(stats).decode(), end='')
    elif args.action == 'export':
        print(json.dumps(export(args.out, data, select(rows, args.scope, args.only_ub, args.id))))
    else:
        if args.action == 'verify':
            require(bool(args.controlled) == bool(args.receipts), 'provide both private paths or neither')
            if args.controlled:
                require(calibration.controlled(args.controlled, args.receipts) ==
                        (c.EVIDENCE / 'calibration.csv').read_bytes(), 'calibration mismatch')
                print('Private calibration receipts match the public counts.')
        print('Verified upstream trees and v1 files: 503 sources, 438 historical cases, '
              '489 UI variants, 423 semantic cases.')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, StopIteration) as exc:
        raise SystemExit(f'Miri dataset: {exc}') from None
