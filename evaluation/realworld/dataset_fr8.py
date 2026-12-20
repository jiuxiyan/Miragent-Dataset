#!/usr/bin/env python3
"""Explicit fr-8 review, input export and offline measurement intake. Does not execute any submitted code."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dataset import historical
from rw119 import delivery, splits
from rw119.common import Snapshot, load, packed, verify_files
from rw119.semantic import acceptance
from rw119.semantic.release import RELEASE, catalog, registry, sc
from rw119.semantic.scoring import Round


def main():
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest='command', required=True)
    verify = sub.add_parser('verify')
    verify.add_argument('--deep', action='store_true', help='also replay historical validators')
    verify.add_argument('--controlled', type=Path, help='optional local evaluator root with semantic119')
    out = sub.add_parser('export', help='export only the masked input to a new external directory')
    out.add_argument('--out', type=Path, required=True)
    out.add_argument('--id', action='append', dest='chosen')
    split = sub.add_parser('check-split')
    split.add_argument('csv', type=Path)
    split.add_argument('--policy', choices=('source', 'crate'), default='crate')
    for command in ['summary', 'suite', 'prepare', 'handoff', 'score']:
        p = sub.add_parser(command)
        p.add_argument('--out', type=Path, help='new absolute file path')
        if command in ('prepare', 'score'):
            p.add_argument('--histories', type=Path, required=True)
        if command == 'handoff':
            p.add_argument('--submissions', type=Path, required=True)
            p.add_argument('--request', type=Path, required=True)
        if command == 'score':
            p.add_argument('--evaluator', type=Path)
            p.add_argument('--pin')
    a = cli.parse_args()
    if a.command == 'verify':
        root = a.controlled.resolve(strict=True) if a.controlled else None
        result = acceptance.verify(root)
        if a.deep:
            historical(root)
        result['historical_verifiers'] = a.deep
        if root and a.deep:
            verify_files(RELEASE, {'acceptance.json': packed(result)})
        return sc.save(result, None)
    if a.command == 'check-split':
        registry()
        return sc.save(dict(policy=a.policy, assignments=splits.external(Snapshot(), a.csv.resolve(), a.policy)), None)
    if a.command == 'export':
        registry()
        return sc.save(delivery.export(a.out, a.chosen), None)
    if a.command == 'suite':
        return sc.save(registry()[0], a.out)
    if a.command == 'summary':
        verify_files(RELEASE, catalog())
        return sc.save(load(RELEASE / 'manifest.json'), a.out)
    source = a.submissions if a.command == 'handoff' else a.histories
    trial = Round(sc.read_json(sc.input_bytes(source)))
    if a.command == 'handoff':
        return sc.save(trial.audit(sc.read_json(sc.input_bytes(a.request))), a.out)
    if a.command == 'prepare':
        return sc.save(trial.request, a.out)
    return sc.save(trial.score(a.evaluator, a.pin), a.out)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError, AttributeError, subprocess.CalledProcessError) as exc:
        raise SystemExit('fr-8 validation failed: ' + str(exc)) from None
