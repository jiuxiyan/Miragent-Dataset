"""Verify, measure, and re-score the public Real-world fr-8 evaluator."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rw119 import delivery, fr7, score
from rw119.common import ROOT, check, load, mark, packed, read, sha
from rw119.semantic.release import PIN, registry
from rw119.semantic.scoring import Round, status
from runner import provision, semantic, targets
from runner.evaluate import components, materialize, measure, put, reports, summary
from runner.runtime import Context, HERE


def version():
    return mark({p.relative_to(HERE.parent).as_posix(): sha(read(p))
                 for p in HERE.parent.rglob('*') if p.is_file() and '__pycache__' not in p.parts
                 and p.suffix not in ('.md', '.html') and p.name != 'SHA256SUMS'})


def calibrate(args, runtime, identity, implementation):
    """Run the normal behavior clients on the shipped original packages. No method trials."""
    folder = args.out.resolve()
    check(not args.out.is_symlink() and not folder.exists() and folder.parent.is_dir()
          and folder != ROOT and ROOT not in folder.parents and runtime not in folder.parents,
          'use a new external calibration directory')
    _, rules = registry()
    chosen = args.ids or sorted(rules)
    check(len(set(chosen)) == len(chosen) and set(chosen) <= rules.keys(), 'invalid calibration IDs')
    parents = {t['a_id']: t for t in fr7.tasks()}
    folder.mkdir(mode=0o700)
    catalog = argparse.Namespace(held=rules, parents=parents)

    def test(i):
        held = rules[i]
        source = fr7.masks(i)['old']
        route = dict(a_id=i, source=source, archive=fr7.masks(i)['archive'], changed={})
        with tempfile.TemporaryDirectory(prefix='rw-calibration-') as tmp:
            root = Path(tmp).resolve()
            materialize(root/'subject', route, {}, original=True)
            ctx = Context(i, root/'subject', root/'work', source, folder, runtime, args.strict)
            row = dict(a_id=i, source=source, binding=held['binding'], slot='heldout',
                       measurement=semantic.measure(ctx, held))
            put(folder/(i + '.json'), row)
            parts = components(catalog, i, row, folder)
            result = status(parents[i], held, row, folder)
            checks = held['inherited']['parts'] + held['supplements']
            # On the original package, preservation checks should pass. Corrections
            # must identify the specific pre-existing divergence.
            expected = {}
            for p in checks:
                if p.get('rule') == 'correct' and p['mode'] == 'native_observation':
                    expected[mark(p)] = 'behavior_changed'
                elif p.get('rule') == 'correct':
                    expected[mark(p)] = 'wrong_result'
                else:
                    expected[mark(p)] = 'pass'
            actual = {x['binding']: x['verdict'] for x in parts}
            ok = actual == expected and len(parts) == len(checks)
            print(i, result, 'expected' if ok else 'review', file=sys.stderr, flush=True)
            return dict(a_id=i, outcome=result, expected=ok, parts=parts)

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        rows = list(pool.map(test, chosen))
    counts = Counter(p['verdict'] for row in rows for p in row['parts'])
    info = dict(schema='miragent-fr8-calibration/1', suite=PIN, runtime=mark(identity),
                evaluator=implementation, tasks=len(rows), model_runs=0, components=sum(counts.values()),
                outcomes=dict(counts), unexpected=[x['a_id'] for x in rows if not x['expected']])
    put(folder/'calibration.json', dict(info, results=rows))
    check(not info['unexpected'], 'review calibration.json for ' + ', '.join(info['unexpected']))
    return info


def main():
    check(__debug__ and sys.flags.isolated and sys.dont_write_bytecode, 'use python3 -IB')
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = cli.add_subparsers(dest='action', required=True)
    sub.add_parser('verify')
    doctor = sub.add_parser('doctor')
    demo = sub.add_parser('calibrate', help='run original-package functional checks, without model submissions')
    demo.add_argument('--id', action='append', dest='ids', help='optional calibration subset')
    fresh = sub.add_parser('measure', help='run the full semantic checks and available target configurations')
    fresh.add_argument('--targets', type=Path, help='independent fr-8 target-only evaluator store')
    fresh.add_argument('--targets-pin', help='separately trusted target manifest SHA-256')
    fresh.add_argument('--semantic-only', action='store_true', help='do not run or import any target measurements')
    replay = sub.add_parser('score', help='verify and recompute a report without executing any Rust')
    replay.add_argument('--run', type=Path, required=True)
    replay.add_argument('--pin', required=True, help='independent store manifest SHA-256')
    replay.add_argument('--audit-pin', help='also check the separate measurement identity and original reports')
    for p in (fresh, replay):
        p.add_argument('--histories', type=Path, required=True)
    for p in (doctor, demo, fresh):
        p.add_argument('--runtime', type=Path, required=True)
    for p in (demo, fresh):
        p.add_argument('--out', type=Path, required=True)
        p.add_argument('--jobs', type=int, choices=range(1,5), default=1)
        p.add_argument('--strict', action='store_true', help='add checks against the historical host and SDK')
    args = cli.parse_args()
    delivery.verify_files()
    delivery.check_release()
    runner = version()
    if args.action == 'verify':
        return dict(suite=PIN, runner=runner, semantic=semantic.verify(), targets=targets.verify(),
                    packages=len(provision.packages()))
    if args.action in ('score','measure'):
        history = score.read_json(score.input_bytes(args.histories.resolve(strict=True)))
        trial = Round(history)
    if args.action == 'score':
        run = args.run.resolve(strict=True)
        check(trial.request == load(run/'request.json'), 'different prepared request')
        full, sem = reports(trial, run/'store', args.pin)
        check(full == load(run/'score.json') and sem == load(run/'semantics.json'), 'changed result')
        if args.audit_pin:
            audit = load(run/'measurement.json')
            check(sha(read(run/'measurement.json')) == args.audit_pin and audit['evaluator'] == runner
                  and audit['request'] == mark(trial.request) and audit['pin'] == args.pin
                  and audit['score'] == mark(full) and audit['semantics'] == mark(sem), 'wrong measurement pin')
        return summary(full, sem)
    runtime = args.runtime.resolve(strict=True)
    identity = provision.doctor(runtime)
    if args.action == 'doctor':
        return dict(runtime=mark(identity), runner=runner, host=identity['host'], packages=identity['packages'])
    semantic.verify()
    targets.verify()
    if args.action == 'calibrate':
        result = calibrate(args, runtime, identity, runner)
    else:
        result = measure(trial, args, runtime, identity, runner)
    check(version() == runner and provision.doctor(runtime) == identity,
          'runner or environment changed during execution, discard this run')
    return result


if __name__ == '__main__':
    try:
        sys.stdout.buffer.write(packed(main()))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        raise SystemExit('Real-world validation failed: ' + str(exc)) from None
