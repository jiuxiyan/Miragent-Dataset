#!/usr/bin/env python3
"""Miragent Miri 407: offline verification, input export, handoff and scoring.
Run with Python 3.9+ from the repository root. Never executes submitted Rust.
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import HERE, ROOT, check, load, packed, read, records, index, sha
from release import checksums, method_files, release, tree
from scoring import Round


def input_path(raw):
    """Accept ordinary relative paths without following redirected inputs."""
    path = Path(os.path.abspath(raw))
    if path != Path(raw).resolve():
        raise argparse.ArgumentTypeError('use the physical input path')
    return path


def external_directory(path):
    target = path.resolve()
    check(not path.is_symlink() and target != ROOT and ROOT not in target.parents
          and not target.exists() and target.parent.is_dir(), 'use a new directory outside the checkout')
    return target


def write_tree(target, files):
    target.mkdir(mode=0o700)
    for key, raw in files.items():
        path = target / key
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as f:
            f.write(raw)
    check(tree(target) == {k: sha(v) for k, v in files.items()}, 'failed to reproduce the expected tree')


def handoff(trial, request, inputs, out):
    check(request == trial.request, 'request does not match submissions')
    audit = trial.audit()
    chosen = set(audit['candidates'])
    exported = index(records(inputs / 'inputs.jsonl'))
    check(chosen <= exported.keys(), 'export does not cover every delivered submission')
    files = method_files(set(exported))
    check(tree(inputs) == {k: sha(v) for k, v in files.items()}, 'unexpected or modified input')
    payload = {'request.json': packed(request), 'audit.json': packed(audit)}
    for i in sorted(chosen):
        entry, = trial.tasks[i]['editable']
        base = 'candidates/' + i + '/'
        payload[base + entry] = trial.submissions[i]['source'].encode()
        for name in ['REQUIREMENTS.md', *trial.tasks[i]['support']]:
            payload[base + name] = files[i + '/' + name]
    target = external_directory(out)
    write_tree(target, payload)
    (target / 'candidates').mkdir(exist_ok=True)
    return dict(directory=str(target), **audit)


def verify(deep):
    check(read(HERE / 'SHA256SUMS') == checksums(), 'public checksum list or file content changed')
    result = dict(public=load(HERE / 'manifest.json'), checksums='ok')
    if deep:
        test = subprocess.run([sys.executable, '-I', '-B', str(HERE / 'test_scoring.py')],
                              stderr=subprocess.STDOUT, stdout=subprocess.PIPE, text=True)
        check(test.returncode == 0, test.stdout)
        result['regression'] = int(re.search(r'Ran (\d+) tests', test.stdout).group(1))
    return result


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    sub.add_parser('summary')
    sub.add_parser('suite')
    sub.add_parser('verify').add_argument('--deep', action='store_true')
    exp = sub.add_parser('export')
    exp.add_argument('--id', action='append', dest='ids', help='repeat to select specific tasks')
    exp.add_argument('--out', type=Path, required=True)
    for command in ('prepare', 'handoff', 'score'):
        p = sub.add_parser(command)
        p.add_argument('--histories', type=input_path, required=True)
        p.add_argument('--out', type=Path, required=command != 'score')
        if command == 'handoff':
            p.add_argument('--request', type=input_path, required=True)
            p.add_argument('--inputs', type=input_path, required=True)
        if command == 'score':
            p.add_argument('--evaluator', type=input_path)
            p.add_argument('--pin', help='independently delivered digest of the evaluator manifest')
    a = parser.parse_args()
    suite, held = release()
    if a.action == 'summary':
        return load(HERE / 'manifest.json')
    if a.action == 'suite':
        return suite
    if a.action == 'verify':
        return verify(a.deep)
    if a.action == 'export':
        selected = set(a.ids) if a.ids else None
        check(not selected or len(selected) == len(a.ids), 'duplicate ID')
        files = method_files(selected)
        destination = external_directory(a.out)
        write_tree(destination, files)
        return dict(cases=len(selected or suite['tasks']), directory=str(destination), files=len(files),
                    inventory_sha256=sha(files['inputs.jsonl']))
    trial = Round(load(a.histories), suite, held)
    if a.action == 'handoff':
        return handoff(trial, load(a.request), a.inputs, a.out)
    data = trial.request if a.action == 'prepare' else trial.score(a.evaluator, a.pin)
    if a.out:
        with a.out.open('xb') as f:
            f.write(packed(data))
        return {k: v for k, v in data.items() if k not in ('results', 'requests')}
    return data


if __name__ == '__main__':
    try:
        sys.stdout.buffer.write(packed(main()))
    except (ValueError, OSError, TypeError, KeyError, AttributeError) as exc:
        raise SystemExit('Miri validation failed: ' + str(exc)) from None
