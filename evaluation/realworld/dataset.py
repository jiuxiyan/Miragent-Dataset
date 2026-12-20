#!/usr/bin/env python3
"""Miragent Real-world Dataset. Verify, inspect and export data only. No crate or model execution."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rw119.common import (RW, ROOT, RR, DELIVERY, Snapshot, check, load, packed, read)
from rw119 import delivery, splits


def historical(controlled):
    for script in (RW / 'verify.py', RR / 'verify.py'):
        cmd = [sys.executable, '-I', '-B', str(script)]
        if script.parent == RW:
            cmd.append('--deep')
        if controlled:
            cmd += ['--controlled', str(controlled)]
        subprocess.run(cmd, cwd=ROOT, stdout=subprocess.DEVNULL, check=True)


def main():
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest='cmd', required=True)
    verify = sub.add_parser('verify', help='check artifacts, input trees, scoring and split identities')
    verify.add_argument('--controlled', type=Path, help='optional local Miragent-A120-private root')
    verify.add_argument('--deep', action='store_true', help='include P5.127 and P5.123 verifiers')
    sub.add_parser('summary')
    sub.add_parser('suite')
    export = sub.add_parser('export', help='write only projected method inputs into a NEW external directory')
    export.add_argument('--out', type=Path, required=True)
    export.add_argument('--id', action='append', dest='selected', help='repeat to restrict to specific tasks')
    audit = sub.add_parser('check-split', help='validate an external a_id,split CSV')
    audit.add_argument('csv', type=Path)
    audit.add_argument('--policy', choices=['source', 'crate'], default='crate')
    a = cli.parse_args()
    if a.cmd == 'verify':
        result = delivery.verify(a.controlled)
        if a.deep:
            historical(a.controlled)
        result['historical_verifiers'] = a.deep
    elif a.cmd == 'export':
        result = delivery.export(a.out, a.selected)
    elif a.cmd == 'check-split':
        result = dict(policy=a.policy, assignments=splits.external(Snapshot(), a.csv.resolve(), a.policy))
    elif a.cmd == 'suite':
        raw = read(DELIVERY / 'suite.json')
        check(raw == read(delivery.SCORING / 'suite.json'), 'suite copy')
        delivery.score.suite()
        sys.stdout.buffer.write(raw)
        return
    else:
        result = load(DELIVERY / 'manifest.json')
    sys.stdout.buffer.write(packed(result))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit('Dataset validation failed: ' + str(exc)) from None
