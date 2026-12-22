"""Read the frozen public releases and verify projections without executing crate code."""
from collections import Counter
from pathlib import Path
import subprocess
import sys
import tempfile

from . import fr7, score, splits, projection, pins
from .common import (series, ROOT, RW, DELIVERY, RELEASE, INPUTS, SOURCES, check, csvbytes, ids, index,
                     jsonlines, load, mark, read, records, sha, table)
from .semantic import release as fr8


def original_table(folder):
    """Check the exact canonical task records and all relative package paths."""
    rows = records(folder / 'tasks.jsonl')
    data = read(folder / 'tasks.jsonl')
    check(jsonlines(rows) == data and sha(data) == pins.TASK_TABLES[folder.name],
          'task table drift ' + folder.name)
    check([row['a_id'] for row in rows] == [f'R-{k:03d}' for k in range(1, 120)],
          'non-contiguous task roster')
    for row in rows:
        name = Path(row['archive']).name
        check(row['archive'] == 'Miragent-RealWorld/sources/' + name, 'source route ' + row['a_id'])
    return index(rows)


def check_release():
    """Verify the pinned tables independently of the packaging checksum."""
    for name, expected in pins.FROZEN.items():
        check(sha(read(RW / name)) == expected, 'frozen data changed ' + name)
    targets = fr7.registry(DELIVERY / 'targets.jsonl', 'binding')
    check(len(targets) == 456 and len({(t['a_id'], t['selector']) for t in targets.values()}) == 172,
          'target census')
    check(Counter(t['basis'] for t in targets.values()) ==
          dict(historical_record=223, controlled_receipt=231, compat_inline=2), 'evidence basis')
    parent = original_table(DELIVERY)
    check(len(parent) == 119 and len({v['package'] for v in parent.values()}) == 106, 'task census')
    check(sum(series(i) == 'A' for i in parent) == 90 and sum(series(i) == 'L' for i in parent) == 29,
          'A/L roster')
    calculated = splits.maps()
    check(csvbytes(list(calculated.values())) == read(DELIVERY / 'units.csv') == read(RELEASE / 'units.csv'),
          'split units')
    check(csvbytes([dict(a_id=i, split=r['fold']) for i, r in calculated.items()]) == read(RW / 'folds.csv'),
          'fold assignment')
    splits.external((RW / 'folds.csv').resolve(), 'crate')
    upgraded, extended = fr8.registry()
    for item in targets.values():
        check(fr7.binding('target', item) == item['binding'], 'target identity')
    previous = fr7.registry(DELIVERY / 'heldout.jsonl')
    for item in previous.values():
        check(fr7.binding('semantic', item) == item['binding'], 'semantic identity')
    for folder, tasks, held, stamp, count in (
        (DELIVERY, score.suite(), previous, fr7.PIN, 124),
        (RELEASE, upgraded['tasks'], extended, fr8.PIN, 251),
    ):
        manifest = load(folder / 'manifest.json')
        check(manifest['suite'] == stamp and manifest['base_commit'] == pins.COMMIT
              and manifest['default_scorer'] == 'fr-8'
              and manifest['status'] == ('default' if folder == RELEASE else 'opt_in'), 'manifest')
        catalog = original_table(folder)
        config = index(table(folder / 'requirements.csv'), 'binding')
        check(set(config) == set(targets) and set(catalog) == set(held) == set(parent), 'release membership')
        check(len({t['group'] for t in tasks}) == 111 and sum(len(t['requirements']) for t in tasks) == 575,
              'scoring population')
        check(len({r['binding'] for t in tasks for r in t['requirements']}) == 575, 'repeated binding')
        for t in tasks:
            i = t['a_id']
            row = catalog[i]
            mask = fr7.masks(i)
            slots = index(t['requirements'], 'slot')
            check(row['optional_fold'] == calculated[i]['fold']
                  and row['source_group'] == calculated[i]['source_unit']
                  and row['crate_group'] == calculated[i]['crate_unit'], 'split linkage ' + i)
            check(row['in_freeze'] and row['contract'] == t['id'] and row['group'] == t['group']
                  and row['heldout'] == held[i]['binding'] == slots['heldout']['binding']
                  and row['input'] == t['input'] == mask['input'] and row['original_tree'] == t['old'] == mask['old']
                  and row['archive_sha256'] == mask['archive'] and row['visible_sha256'] == mask['content'],
                  'task identity ' + i)
            chosen = [q for q in slots.values() if q['kind'] == 'target']
            check(len(chosen) == row['configurations'] and set(row['bindings']) == {q['binding'] for q in chosen},
                  'wrong requirements ' + i)
            for q in chosen:
                binding = q['binding']
                packet = fr7.target(i, q)
                rec = config[binding]
                check(rec['a_id'] == i and rec['group'] == t['group'] and rec['slot'] == q['slot']
                      and rec['contract'] == t['id'] and rec['basis'] == targets[binding]['basis']
                      and all(rec[k] == (packet[k] or '') for k in ('selector', 'client', 'profile', 'environment')),
                      'target configuration ' + i)
            check(row['subchecks'] == len(previous[i]['parts']) +
                  (len(extended[i]['supplements']) if folder == RELEASE else 0), 'component count ' + i)
        check(sum(r['subchecks'] for r in catalog.values()) == count == manifest['counts']['semantic_components'],
              'semantic obligations')
    acceptance = load(RELEASE / 'acceptance.json')
    check(acceptance['controlled'] is True and acceptance['verified'] is True
          and acceptance['historical'] is True and acceptance['base_commit'] == pins.COMMIT
          and acceptance['suite'] == pins.HISTORICAL_FR8 != fr8.PIN and acceptance['counts'] == load(RELEASE / 'manifest.json')['counts']
          and acceptance['method_trials'] == 0 and acceptance['method_repair_rate'] is None,
          'historical acceptance summary')
    return parent


def inventory(directory):
    check(directory.is_dir() and directory.resolve() == directory, 'missing or redirected data root')
    out = set()
    for f in directory.rglob('*'):
        check(not f.is_symlink(), 'unexpected symlink ' + f.name)
        if not f.is_dir():
            check(f.is_file(), 'unexpected file type')
            out.add(f.relative_to(directory).as_posix())
    return out


def verify_data(catalog):
    expected = {Path(x['archive']).name for x in catalog.values()}
    check(len(expected) == 111 and inventory(SOURCES) == expected, 'wrong original package set')
    projected = set()
    for i, task in catalog.items():
        boundary, visible, _, _ = projection.project(fr7.masks(i))
        check(boundary['content'] == task['visible_sha256'] and mark(boundary) == task['input'],
              'input check ' + i)
        projected.update(i + '/' + n for n in visible)
    check(len(projected) == 2901 and inventory(INPUTS) == projected, 'wrong method input set')


def verify_files():
    """Hashes are relative to the repository root, including both old CLI names."""
    paths = set()
    for folder in (RW, ROOT / 'evaluation/execution/repair'):
        for name in inventory(folder):
            if '__pycache__' not in Path(name).parts:
                paths.add((folder / name).relative_to(ROOT).as_posix())
    checks = RW / 'SHA256SUMS'
    paths.remove(checks.relative_to(ROOT).as_posix())
    actual = ''.join(sha(read(ROOT / name)) + '  ' + name + '\n' for name in sorted(paths))
    check(actual.encode() == read(checks), 'release file list or checksum mismatch')
    return len(paths)


def verify(folder, deep=False):
    files = verify_files()
    verify_data(check_release())
    summary = load(folder / 'manifest.json')
    report = dict(verified=True, scorer=summary['scorer'], suite=summary['suite'], release=folder.name,
                  public_files=files, archives=111, input_files=2901, **summary['counts'],
                  controlled=False, model_runs=0, historical_verifiers=False)
    if deep:
        scripts = ['test_delivery.py', 'test_fr7.py', 'semantic/test_controls.py', 'semantic/test_release.py',
                   '../runner/test_runner.py', '../runner/targets/test_targets.py']
        for name in scripts:
            test = subprocess.run([sys.executable, '-I', '-B', str(RW / 'rw119' / name)],
                                  cwd=ROOT, capture_output=True, text=True)
            check(test.returncode == 0, 'public regression failed ' + name + '\n' + test.stderr[-3000:])
        report['regressions'] = scripts
    return report


def export(destination, selected=None):
    """Export only the verified visible projections, never candidate or source archives."""
    requested = destination.expanduser()
    check(requested.name not in ('', '.', '..'), 'specify a new output directory')
    directory = requested.parent.resolve(strict=True) / requested.name
    check(directory.parent.is_dir() and directory.resolve() == directory and not directory.exists()
          and not directory.is_symlink() and directory != ROOT and ROOT not in directory.parents,
          'use a new directory outside the checkout')
    tasks = index(score.suite())
    chosen = sorted(tasks) if selected is None else list(selected)
    check(chosen and len(set(chosen)) == len(chosen) and set(chosen) <= set(tasks), 'unknown or repeated ID')
    total = 0
    with tempfile.TemporaryDirectory(prefix='fr7-input-', dir=directory.parent) as tmp:
        out = Path(tmp) / 'inputs'
        for i in chosen:
            boundary, visible, _, _ = projection.project(fr7.masks(i))
            check(mark(boundary) == tasks[i]['input'], 'wrong projection ' + i)
            for name, data in visible.items():
                file = out / i / name
                file.parent.mkdir(parents=True, exist_ok=True)
                with file.open('xb') as stream:
                    stream.write(data)
                total += 1
            check(mark({n: sha(read(out / i / n)) for n in visible}) == boundary['content'], 'export readback ' + i)
        check(not directory.exists() and not directory.is_symlink(), 'destination exists')
        out.rename(directory)
    return dict(tasks=len(chosen), files=total, model_runs=0)
