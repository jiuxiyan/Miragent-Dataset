"""Public Real-world 119 release. Read and score static files without running submitted code."""
import argparse
import os
from pathlib import Path

from . import delivery, handoff, score
from .common import DELIVERY, RELEASE, load
from .semantic.scoring import Round
from .splits import external


def parser(version):
    cli = argparse.ArgumentParser(description=f'{version} — {__doc__}', allow_abbrev=False)
    sub = cli.add_subparsers(dest='command', required=True)
    verify = sub.add_parser('verify', help='check both frozen suites, data and split identities')
    verify.add_argument('--deep', action='store_true', help='also run the public offline regressions')
    export = sub.add_parser('export', help='export only the masked inputs to a new external directory')
    export.add_argument('--out', type=Path, required=True)
    export.add_argument('--id', action='append', dest='chosen', help='repeat to select tasks')
    split = sub.add_parser('check-split', help='validate an a_id,split CSV')
    split.add_argument('csv', type=Path)
    split.add_argument('--policy', choices=('source', 'crate'), default='crate')
    for command in ('summary', 'suite', 'prepare', 'handoff', 'score'):
        p = sub.add_parser(command, allow_abbrev=False)
        if version == 'fr-7' and command != 'summary':
            p.add_argument('--release', choices=(version,), default=version)
        p.add_argument('--out', type=Path, help='new absolute file path (default stdout)')
        if command in ('prepare', 'score'):
            p.add_argument('--histories', type=Path, required=True)
        if command == 'handoff':
            p.add_argument('--submissions', type=Path, required=True)
            p.add_argument('--request', type=Path, required=True)
        if command == 'score':
            p.add_argument('--evaluator', type=Path, help='external evaluator response directory')
            p.add_argument('--pin', help='independently trusted SHA-256 of the response manifest')
    return cli


def execute(version, args):
    folder = {'fr-7': DELIVERY, 'fr-8': RELEASE}[version]
    if args.command == 'verify':
        return delivery.verify(folder, args.deep)
    delivery.check_release()
    if args.command == 'check-split':
        return dict(policy=args.policy, assignments=external(args.csv.resolve(), args.policy))
    if args.command == 'export':
        return delivery.export(args.out, args.chosen)
    if args.command == 'suite':
        return load(folder / 'suite.json')
    if args.command == 'summary':
        return load(folder / 'manifest.json')

    audit = args.command == 'handoff'
    source = args.submissions if audit else args.histories
    envelope = score.read_json(score.input_bytes(source))
    if audit:
        request = score.read_json(score.input_bytes(args.request))
    if version == 'fr-8':
        trial = Round(envelope)
        if audit:
            return trial.audit(request)
        if args.command == 'prepare':
            return trial.request
        return trial.score(args.evaluator, args.pin)
    if audit:
        return handoff.audit(envelope, request, version)
    tasks = score.suite()
    if args.command == 'prepare':
        return score.plan(tasks, *score.submit(tasks, envelope))
    return score.score(tasks, envelope, args.evaluator, args.pin)


def main(version, argv=None):
    os.umask(0o077)
    args = parser(version).parse_args(argv)
    try:
        result = execute(version, args)
        score.save(result, None if args.command == 'export' else getattr(args, 'out', None))
    except (ValueError, TypeError, KeyError, OSError, AttributeError) as exc:
        raise SystemExit(f'{version} validation failed: {exc}') from None


def default_main(argv=None):
    """Both command shapes support explicit legacy selection. Reject ambiguous flags."""
    import sys
    args = list(sys.argv[1:] if argv is None else argv)
    selector = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    selector.add_argument('--release', choices=['fr-7', 'fr-8'], action='append')
    selected, other = selector.parse_known_args(args)
    if selected.release and len(selected.release) != 1:
        selector.error('choose one scoring release')
    main((selected.release or ['fr-8'])[0], other)
