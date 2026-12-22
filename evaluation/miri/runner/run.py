#!/usr/bin/env python3
"""Execute a sealed Miri history or independently score its local evaluator receipt."""
import argparse
import collections
from concurrent.futures import ThreadPoolExecutor
import os
import secrets
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import toolchain as tc
import catalog
import execution
import native
import release
import scoring
from common import (ROOT, SCHEMA_STORE, check, digest, load, mark, packed, read, sha)
from toolchain import BASE


def source_id():
    files = list(BASE.glob('*.py')) + [BASE / 'probes.jsonl']
    for name in ('observer', 'spans', 'fixtures', 'rules'):
        files.extend(p for p in (BASE / name).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    return mark({p.relative_to(BASE).as_posix(): sha(read(p)) for p in files})


def reporting_trial(history, suite, held, identity):
    # Authenticate the submitted public history first. A separate namespace binds new
    # tool builds to every trial, request, execution and score. No legacy store is reused.
    scoring.Round(history, suite, held)
    tc.validate_identity(identity)
    tools = mark(dict(schema='miragent-miri-runner/1', code=source_id(), runtime=identity))
    measurement = mark(['miragent-miri-execution/1', suite['suite'], tools])
    derived = dict(suite, tools=tools, measurement_suite=measurement)
    derived['suite'] = scoring.unseal(derived, 'suite')
    check(measurement != suite['measurement_suite'] and tools != suite['tools']
          and derived['suite'] != suite['suite'], 'measurement identity collision')
    return scoring.Round(dict(history, suite=derived['suite']), derived, held)


def metadata(trial, suite, identity):
    return dict(schema='miragent-miri-local/1', release=suite['suite'], runtime=identity,
                runner=source_id(), tools=trial.suite['tools'], measurement=trial.measurement_suite,
                report=trial.suite['suite'])


def rescore(out, history, suite, held, pin):
    check(digest(pin) and sha(read(out / 'store/manifest.json')) == pin, 'incorrect independent pin')
    meta = load(out / 'measurement.json')
    trial = reporting_trial(history, suite, held, meta['runtime'])
    check(metadata(trial, suite, meta['runtime']) == meta, 'changed runtime or version')
    check(trial.request == load(out / 'request.json') and trial.audit() == load(out / 'audit.json'),
          'submitted history has changed')
    return trial.score(out / 'store', pin)


def measure(out, history, suite, held, tasks, runtime, identity, jobs):
    trial = reporting_trial(history, suite, held, identity)
    meta = metadata(trial, suite, identity)
    check(out != ROOT and ROOT not in out.parents and not out.exists() and out.parent.is_dir(),
          'supply a new output directory outside the checkout')
    check(out != runtime and runtime not in out.parents, 'use separate runtime and result directories')
    out.mkdir(mode=0o700)
    put = execution.put
    put(out / 'measurement.json', meta)
    put(out / 'request.json', trial.request)
    put(out / 'audit.json', trial.audit())
    nonce = secrets.token_hex(32)
    put(out / 'schedule.json', dict(jobs=jobs, nonce=nonce, request=mark(trial.request)))

    def execute(row):
        i = row['id']
        task = tasks[i]
        task.runtime, task.identity, task.tools = runtime, identity, meta['tools']
        source = trial.submissions[i]['source']
        folder = out / 'runs' / i
        try:
            result = execution.evaluate(row, trial.tasks[i], task.held, task, source, nonce, folder)
        except Exception as exc:
            # Unknown tool failures and incomplete traces are unresolved. Never count them as rejections.
            put(folder / 'exception.json', dict(traceback=traceback.format_exc()))
            reason = 'infra_error' if isinstance(exc, OSError) else 'invalid_measurement'
            result = execution.pending(row, row['trial'], dict(sha=row['contract']), reason)
        print(i, result['measurement']['state'], file=sys.stderr, flush=True)
        return result

    # Concurrency is between tasks only. Each run retains its own working tree,
    # and the manifest follows request order regardless of worker completion order.
    submitted = [row for row in trial.request['requests'] if row['state'] == 'delivered']
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        observations = list(pool.map(execute, submitted))
    check(source_id() == meta['runner'] and tc.doctor(runtime) == identity
          and release.release() == (suite, held), 'runtime, release or runner changed')
    store = dict(schema=SCHEMA_STORE, suite=trial.measurement_suite, run=trial.run,
                 tools=meta['tools'], request=mark(trial.request), observations=observations, nonce=nonce)
    path = out / 'store/manifest.json'
    put(path, store)
    pin = sha(read(path))
    score = rescore(out, history, suite, held, pin)
    put(out / 'score.json', score)
    return dict(pin=pin, run=trial.run, release=meta['release'], measurement=meta['measurement'],
                tools=meta['tools'], suite=meta['report'], measured=len(observations),
                **{k: score[k] for k in ['denominator', 'group_count', 'fixed', 'failed',
                                         'unresolved', 'rate', 'group_macro_rate']})


def main():
    check(__debug__ and sys.flags.isolated and sys.dont_write_bytecode, 'use python3 -I -B')
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action', required=True)
    actions.add_parser('verify')
    doctor = actions.add_parser('doctor')
    fresh = actions.add_parser('measure')
    rerun = actions.add_parser('score')
    for command in (doctor, fresh):
        command.add_argument('--runtime', type=Path, required=True)
    for command in (fresh, rerun):
        command.add_argument('--histories', type=Path, required=True)
    fresh.add_argument('--out', type=Path, required=True)
    fresh.add_argument('--jobs', type=int, choices=range(1, 5), default=1,
                       help='maximum simultaneous tasks (default: 1)')
    rerun.add_argument('--run', type=Path, required=True)
    rerun.add_argument('--pin', required=True, help='digest received separately from the measuring operator')
    args = parser.parse_args()

    suite, held = release.release()
    if args.action in ('doctor', 'measure'):
        runtime = args.runtime.resolve(strict=True)
        identity = tc.doctor(runtime)
        native.SYSROOT = runtime / 'sysroot'
    tasks = catalog.verify(held)
    if args.action == 'verify':
        counts = collections.Counter()
        for h in held:
            for p in h['plans']:
                counts[p['kind']] += p['repeat']
        return dict(release=suite['suite'], runner=source_id(), tasks=len(tasks),
                    executions_per_full_submission=sum(counts.values()), scheduled=counts)
    if args.action == 'doctor':
        return dict(runtime=identity, runner=source_id(), tasks=len(tasks),
                    matches_archived_sysroots=identity['sysroots'] == tc.ENV['sysroots'])
    history = load(args.histories.resolve(strict=True))
    if args.action == 'score':
        return rescore(args.run.resolve(strict=True), history, suite, held, args.pin)
    check(not args.out.is_symlink(), 'redirected output')
    return measure(args.out.resolve(), history, suite, held, tasks, runtime, identity, args.jobs)


if __name__ == '__main__':
    sys.stdout.buffer.write(packed(main()))
