"""Real fr-8 semantic measurements, including all inherited fr-7 requirements."""
import re
import subprocess

from rw119 import fr7
from rw119.common import check, mark, packed, sha
from rw119.semantic.release import registry
from rw119.semantic.scoring import native_route
from ..targets.cargo import run_l
from .bundle import index, legacy_inputs, verify
from .native import run_native


def _postcondition(part, stage, result):
    if stage != 'run' or result.returncode != 0:
        return False
    if part['mode'] == 'native_observation':
        return not result.stderr and sha(result.stdout) == part['expected']
    if part['mode'] == 'exact_stdout':
        return sha(result.stdout) == part['expected']
    names = fr7.test_inventory(result.stdout)
    if not names:
        return False
    if part['mode'] == 'suite_subset' and part['exclude'] in names:
        names.remove(part['exclude'])
    return len(names) == part['count'] and mark(names) == part['expected']


def _legacy(ctx, part, command):
    files = legacy_inputs(ctx.i, command, part)
    args = dict(profile=part['profile'], environment=part['environment'], lock=part['lock'],
                files=files, timeout=600, **command)
    if part['mode'] == 'suite_subset':
        # Discover the excluded name from the candidate's own libtest inventory,
        # then run only the enrolled ordinary tests, never the excluded target.
        argv = args.pop('command')
        stage, listing = run_l(ctx, command=[*argv, '--', '--list'], **args)
        if listing.returncode:
            return stage, listing
        names = re.findall(rb'(?m)^(.+): test$', listing.stdout)
        excluded = [n for n in names if sha(n) == part['exclude']]
        keep = sorted(sha(n) for n in names if n not in excluded)
        check(len(excluded) == 1 and len(keep) == part['count'] and mark(keep) == part['expected'],
              'embedded ordinary test inventory changed')
        args['command'] = [*argv, '--', '--skip', excluded[0].decode()]
    return run_l(ctx, **args)


def _one(ctx, held, part, plans, *, inherited=False, legacy=None):
    if inherited:
        binding = held['inherited']['binding']
        route = {k: part[k] for k in ('client', 'profile', 'environment', 'lock')}
        route.update(check_binding=binding, selector=binding)
        if legacy is not None:
            route.update(recipe=part['configuration'], selector=mark(part))
    else:
        route = native_route(part)
    try:
        if legacy is not None:
            stage, result = _legacy(ctx, part, legacy)
        else:
            stage, result = run_native(ctx, held, part, plans, inherited=inherited)
        check(0 <= result.returncode <= 255, 'no process exit code')
        return dict(state='observed', engine='semantic', stage=stage, checks_intact=True,
                    compiled_tree=ctx.source, after_tree=ctx.source, code=result.returncode,
                    postcondition=_postcondition(part, stage, result),
                    stdout=ctx.capture(result.stdout), stderr=ctx.capture(result.stderr), **route)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        # Preserve partial evidence. A missing component always prevents a successful score.
        report = dict(a_id=ctx.i, component=mark(part), error=type(exc).__name__, reason=str(exc))
        timeout = isinstance(exc, (TimeoutError, subprocess.TimeoutExpired))
        issue = dict(state='evaluator_timeout' if timeout else 'infra_error', report=ctx.capture(packed(report)))
        if not inherited:
            issue['check_binding'] = route['check_binding']
        return issue


def measure(ctx, held):
    """Accept one verified candidate and return the complete nested heldout measurement."""
    _, rules = registry()
    check(held['a_id'] == ctx.i and held == rules[ctx.i], 'unregistered semantic contract')
    legacy, plans = index()
    previous = held['inherited']['parts']
    if ctx.i in legacy:
        commands = legacy[ctx.i]
        check(len(previous) == len(commands), 'missing semantic commands')
        parts = [_one(ctx, held, p, plans, inherited=True, legacy=cmd) for p, cmd in zip(previous, commands)]
        inherited = dict(state='all_of', parts=parts)
    else:
        part, = previous
        inherited = _one(ctx, held, part, plans, inherited=True)
    supplements = [_one(ctx, held, p, plans) for p in held['supplements']]
    return dict(state='all_of', inherited=inherited, supplements=supplements)
