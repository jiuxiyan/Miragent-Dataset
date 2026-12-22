"""Run the upstream crate's existing test only when it matches the frozen check."""
from collections import Counter
from pathlib import Path
import re
import subprocess

from rw119 import fr7
from rw119.common import series, check, mark, packed, read, sha
from rw119.projection import package
from .cargo import registered, run_l

# R-105 ships this test in its own crate. The semantic check uses the same
# dependency lock but runs a different test selection with a different engine.
_EMBEDDED = 'R-105'
_LIB = 'src/compact1/number.rs'
_LOCK = Path(__file__).resolve().parents[1] / 'semantic/cases' / _EMBEDDED / 'inherited/Cargo.lock'
_COMMAND = ['miri', 'test', '--offline', '--locked', '--release', '--lib', '--',
            'compact1::number::tests::integer', '--exact', '--test-threads=1', '--nocapture']


def _enrolled(i, q):
    check(type(q) is dict and q.get('kind') == 'target' and type(q.get('slot')) is str
          and type(q.get('binding')) is str, 'invalid target identity')
    expected = dict(binding=q['binding'], kind='target', slot=q['slot'])
    try:
        expected.update(fr7.target(i, q))
    except KeyError as exc:
        raise ValueError('unknown target binding') from exc
    check(expected == q, 'target metadata changed')


def available(i, q):
    _enrolled(i, q)
    return i == _EMBEDDED


def _materials(q):
    registered(q['profile'], q['environment'])
    mode = re.fullmatch(r'release-(SB|TB)-seed([012])', q['profile'])
    check(mode and q['slot'] == 'crate_integer/' + q['profile'], 'unknown crate test')
    flags = ('-Zmiri-tree-borrows ' if mode[1] == 'TB' else '') + '-Zmiri-seed=' + mode[2]
    check(mark([_COMMAND, flags, '', q['environment'], q['profile'], q['client']]) == q['recipe'],
          'crate test recipe differs')
    lock = read(_LOCK)
    check(sha(lock) == q['lock'], 'crate test lock differs')
    mask = fr7.masks(_EMBEDDED)
    _, source = package(_EMBEDDED, mask['archive'], mask['old'])
    body = source[_LIB]
    at = body.rfind(b'#[cfg(test)]')
    check(sha(body) == q['client'] and at > 0, 'unrecognized embedded client')
    return flags, lock, body[at:]


def verify():
    """Availability is measured separately from task and target enrollment."""
    status = Counter()
    completed = set()
    for task in fr7.tasks():
        i = task['a_id']
        slots = [q for q in fr7.checks(task) if q['kind'] == 'target']
        local = 0
        for q in slots:
            if available(i, q):
                _materials(q)
                local += 1
            status[series(i)] += 1
        if local == len(slots) and slots:
            completed.add(i)
        status['local'] += local
    check(completed == {_EMBEDDED} and status == dict(A=256, L=200, local=6),
          'target roster changed')
    return dict(configurations=456, local=status['local'], external=456 - status['local'],
                local_tasks=sorted(completed), external_by_series={'A': 256, 'L': 194})


def _issue(ctx, q, state, reason):
    report = packed(dict(a_id=ctx.i, binding=q['binding'], reason=reason))
    return dict(state=state, report=ctx.capture(report))


def measure(ctx, q):
    """Unbundled clients require the evaluator's independent evidence."""
    if not available(ctx.i, q):
        return _issue(ctx, q, 'not_run', 'This target requires a separate registered test client.')
    try:
        flags, lock, suite = _materials(q)
        check(read(ctx.src / _LIB).endswith(suite), 'protected test module changed')
        stage, proc = run_l(ctx, profile=q['profile'], environment=q['environment'], lock=q['lock'],
                            command=_COMMAND, files={'subject/Cargo.lock': lock}, miriflags=flags)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        late = isinstance(exc, (TimeoutError, subprocess.TimeoutExpired))
        return _issue(ctx, q, 'evaluator_timeout' if late else 'infra_error',
                      'Could not verify or execute the registered test: ' + type(exc).__name__)
    tests = fr7.test_inventory(proc.stdout)
    ok = (stage == 'run' and proc.returncode == 0 and tests is not None
          and len(tests) == q['count'] and mark(tests) == q['inventory'])
    return dict(state='observed', engine='miri', stage=stage, checks_intact=True,
                compiled_tree=ctx.source, after_tree=ctx.source, check_binding=q['binding'],
                code=proc.returncode, stdout=ctx.capture(proc.stdout), stderr=ctx.capture(proc.stderr),
                postcondition=ok, **{k: q[k] for k in
                                    ('profile', 'environment', 'client', 'selector', 'lock', 'recipe')})
