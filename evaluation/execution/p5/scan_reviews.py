"""Read the configured evaluator records. Never copy a diagnostic or reviewer identity."""
from pathlib import Path
from collections import Counter
import sys
import argparse
import json
import hashlib

HERE = Path(__file__).resolve().parent
EVAL = HERE.parents[1]
sys.path.insert(0, str(EVAL))
import review


def scan(private):
    if private.is_symlink() or not private.is_dir() or EVAL.parent in private.resolve().parents:
        raise ValueError('expected external private case index')
    cases = review.rows("cases.jsonl")
    ids = {r['a_id'] for r in cases}
    if len(ids) != 120 or len(cases) != 120:
        raise ValueError('candidate identity')
    for case in cases:
        folder = private / case['a_id']
        if folder.is_symlink() or not (folder/'index.json').is_file():
            raise ValueError('missing case index')
    decision = review.check(cases, private)
    accepted = {row['case_id'] for row in decision['reviewed_candidates']}
    status = {}
    for case in cases:
        i = case['a_id']
        record = private / i / 'record.json'
        if record.is_symlink():
            raise ValueError('unexpected link')
        if case['case_id'] in accepted:
            status[i] = 'validated_record'
        elif i in decision['held']:
            status[i] = 'rejected_record' if record.exists() else 'no_record'
        else:
            raise ValueError('unaccounted record')
    return dict(schema=1, validator='evaluation/review.py', validator_sha256=hashlib.sha256(
        (EVAL/'review.py').read_bytes()).hexdigest(),counts=Counter(status.values()),cases=status)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private', type=Path, default=EVAL.parent.parent/'Miragent-A120-private/cases')
    p.add_argument('--create',action='store_true')
    args = p.parse_args()
    out = HERE/'review-scan.json'
    obj = scan(args.private)
    raw = (json.dumps(obj,indent=2,sort_keys=True)+'\n').encode()
    if args.create:
        with out.open('xb') as f:
            f.write(raw)
    if raw != out.read_bytes():
        raise ValueError('new or changed admission evidence, review in a new version')
    print(obj['counts'])
