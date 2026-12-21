#!/usr/bin/env python3
"""Miragent Miri 409 正式评测集的公开入口。核验、导出与离线评分；不执行任何提交的代码。

    python3 -I -B evaluation/miri/dataset_409.py summary
    python3 -I -B evaluation/miri/dataset_409.py verify [--deep] [--controlled "$MIRI_VAULT" --legacy "$PRIVATE_SUITE"]
    python3 -I -B evaluation/miri/dataset_409.py export --out ../miri409-inputs [--id M-019 ...]
    python3 -I -B evaluation/miri/dataset_409.py prepare --histories "$HISTORY" --out "$REQUEST"
    python3 -I -B evaluation/miri/dataset_409.py handoff --histories "$HISTORY" --request "$REQUEST" --inputs "$INPUTS" --out "$BUNDLE"
    python3 -I -B evaluation/miri/dataset_409.py score --histories "$HISTORY" [--evaluator "$STORE" --pin "$DIGEST"] [--out "$REPORT"]

正式评分默认使用新版准入。校准时在 prepare、handoff、score 同时指定 --calibration。
只需 Python 3.9+ 标准库。在仓库根目录运行。维护端另有 `publish --controlled "$MIRI_VAULT"` 重建公开发布表。
"""
import argparse
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / 'formal-409'))
import build
import common
import verify
from common import check, packed, parse, read
import release as release_tables
from scoring import Round


from release import ROOT as REVIEW, release


def save(path, obj):
    """规范 JSON 输出到尚不存在的文件。标准输出只留给命令的汇总。"""
    raw = packed(obj)
    path = Path(path)
    check(not path.exists() and path.parent.is_dir(), 'output file must not exist: ' + str(path))
    with path.open('xb') as f:
        f.write(raw)
    return raw


def histories(path):
    doc = parse(read(path))
    check(type(doc) is dict, 'history envelope must be an object')
    return doc


def deliver(destination, trial, request, audit, inputs=None):
    """交接目录：请求、已交付候选的源码文件与核对结果。必须是仓库外尚不存在的新目录。"""
    out = Path(destination)
    target = out.resolve()
    check(not out.is_symlink() and target != common.ROOT and common.ROOT not in target.parents
          and not target.exists() and target.parent.is_dir(), 'handoff needs a new directory outside the checkout')
    chosen = {i for i, sub in trial.submissions.items() if sub['state'] == 'delivered'}
    visible = {}
    if chosen:
        tasks = release_tables.visible_tasks()
        if inputs is None:
            visible, _ = build.method_files(tasks, chosen)
        else:
            exported = common.records(inputs / 'inputs.jsonl')
            ids = set(common.index(exported))
            check(chosen <= ids, 'export missing submitted task')
            visible, _ = build.method_files(tasks, ids)
            build.check_tree(inputs, {k: common.sha(v) for k, v in visible.items()})
    target.mkdir(mode=0o700)
    (target / 'candidates').mkdir(mode=0o700)

    def write(rel, payload):
        (target / rel).parent.mkdir(parents=True, exist_ok=True)
        with (target / rel).open('xb') as f:
            f.write(payload)
        check((target / rel).read_bytes() == payload, 'handoff mismatch ' + rel)

    write('request.json', packed(request))
    for ident, v in sorted(trial.submissions.items()):
        if v['state'] == 'delivered':
            task = trial.tasks[ident]
            base = 'candidates/' + ident + '/'
            entry = task['editable'][0]
            for path in ['REQUIREMENTS.md', *task['support']]:
                write(base + path, visible[ident + '/' + path])
            write(base + entry, v['source'].encode('utf-8'))
            build.check_tree(target / base, {entry: v['source_sha256'], 'REQUIREMENTS.md': task['constraints'],
                                             **task['support']})
    write('audit.json', packed(audit))
    return dict(directory=str(target), delivered=sum(v['state'] == 'delivered' for v in trial.submissions.values()))


def main():
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = cli.add_subparsers(dest='command', required=True)
    sub.add_parser('summary', help='print the current release manifest')
    ver = sub.add_parser('verify', help='offline verification of the published tables')
    ver.add_argument('--deep', action='store_true', help='also run the scoring regression tests')
    ver.add_argument('--controlled', type=Path, help='maintenance vault with formal-409 receipts')
    ver.add_argument('--legacy', type=Path, help='frozen private suite, for the isolation cross-check')
    exp = sub.add_parser('export', help='write only method inputs into a NEW directory outside the checkout')
    exp.add_argument('--out', type=Path, required=True)
    exp.add_argument('--id', action='append', dest='chosen', help='repeat to restrict to specific tasks')
    pub = sub.add_parser('publish', help='maintainer: rebuild the published tables from the vault')
    pub.add_argument('--controlled', type=Path, required=True)
    pub.add_argument('--legacy', type=Path)
    prep = sub.add_parser('prepare', help='turn a history envelope into the evaluator request')
    prep.add_argument('--histories', type=Path, required=True)
    prep.add_argument('--out', type=Path, required=True)
    off = sub.add_parser('handoff', help='check the request against the envelope and write the handoff bundle')
    off.add_argument('--histories', type=Path, required=True)
    off.add_argument('--request', type=Path, required=True)
    off.add_argument('--out', type=Path, required=True)
    sco = sub.add_parser('score', help='score a history envelope from the evaluator store')
    sco.add_argument('--histories', type=Path, required=True)
    sco.add_argument('--evaluator', type=Path)
    sco.add_argument('--pin')
    sco.add_argument('--out', type=Path)
    off.add_argument('--inputs', type=Path, help='recheck the real export before assembly')
    for action in (prep, off, sco):
        action.add_argument('--calibration', action='store_true', help='use the separate calibration suite')
    a = cli.parse_args()
    if a.command == 'summary':
        sys.stdout.buffer.write(packed(common.load(REVIEW / 'manifest.json')))
        return
    if a.command == 'verify':
        result = verify.run(a.controlled, a.deep, a.legacy)
    elif a.command == 'export':
        release()
        result = build.export(a.out, set(a.chosen) if a.chosen else None)
    elif a.command == 'publish':
        result = verify.publish(a.controlled, a.legacy)
    else:
        release_state, heldout = release('calibration' if a.calibration else 'formal')
        trial = Round(histories(a.histories), release_state, heldout)
        if a.command == 'prepare':
            save(a.out, trial.request)
            result = dict(suite=release_state['suite'], run=trial.run, request=common.mark(trial.request),
                          tasks=len(trial.request['requests']))
        elif a.command == 'handoff':
            request = parse(read(a.request))
            check(common.mark(request) == common.mark(trial.request), 'request does not match this history envelope')
            audit = trial.audit()
            result = {k: audit[k] for k in ('suite', 'run', 'request', 'submissions', 'missing', 'delivered', 'no_patch',
                                             'method_timeout', 'unchanged_input')}
            result['bundle'] = deliver(a.out, trial, request, audit, a.inputs)
        else:
            report = trial.score(a.evaluator, a.pin)
            if a.out:
                save(a.out, report)
            result = {k: report[k] for k in ('purpose', 'suite', 'run', 'request', 'no_patch', 'method_timeout', 'denominator', 'fixed', 'failed', 'unresolved', 'rate',
                                              'group_count', 'group_macro_rate', 'by_scope', 'store')}
    sys.stdout.buffer.write(packed(result))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError, AttributeError, IndexError) as exc:
        raise SystemExit('Miri 409 dataset: %s' % exc) from None
