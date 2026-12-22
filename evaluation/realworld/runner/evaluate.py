"""Materialize the selected method edits and evaluate each frozen check once."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import tarfile
import tempfile

from rw119 import fr7, fr_core as fr, projection, score
from rw119.common import series, ROOT, SOURCES, check, load, mark, packed, read, sha
from rw119.semantic import scoring
from rw119.semantic.release import PIN
from . import semantic, targets
from .runtime import Context, capture


def put(path, data):
    raw = packed(data)
    with path.open('xb') as out:
        out.write(raw)
    return sha(raw)


def source_tree(root):
    result = {}
    for path in root.rglob('*'):
        check(not path.is_symlink(), 'unexpected symbolic link')
        if path.is_file():
            result[path.relative_to(root).as_posix()] = sha(read(path))
    return mark(result)


def materialize(src, route, edits, original=False):
    """Reconstruct all package files without extracting links, modes or arbitrary paths."""
    i = route['a_id']
    mask = fr7.masks(i)
    archive = SOURCES / projection.archives()[i]
    check(sha(read(archive)) == route['archive'] == mask['archive'], 'different crate')
    src.mkdir()
    with tarfile.open(archive, 'r:gz') as tar:
        for part in tar:
            if part.isdir():
                continue
            prefix, separator, rel = part.name.partition('/')
            check(prefix == archive.stem and separator and part.isfile() and projection.safe_name(rel),
                  'bad source member')
            dest = src / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            buf = tar.extractfile(part).read()
            if dest.exists():
                check(read(dest) == buf, 'duplicate source member')
                continue
            with dest.open('xb') as f:
                f.write(buf)
            if part.mode & 0o111:
                dest.chmod(0o700)
    check(source_tree(src) == mask['old'], 'wrong original tree')
    if original:
        check(not edits and route['source'] == mask['old'], 'expected unmodified calibration package')
        return
    check(edits and {mark(k): sha(v) for k, v in edits.items()} == route['changed'], 'edit identity')
    for name, data in edits.items():
        check(name in mask['masks'] and projection.library(name) and (src/name).is_file(), 'unlisted edit')
        (src/name).write_bytes(data)
    check(source_tree(src) == route['source'], 'wrong candidate tree')


def external_targets(trial, folder, pin, dest):
    """Accept only measurements from the same frozen request. Do not replace a semantic result."""
    check((folder is None) == (pin is None), 'provide both the targets directory and its independent pin')
    if folder is None:
        return {}
    data = score.input_bytes(folder/'manifest.json')
    check(sha(data) == pin, 'target pin mismatch')
    rows = score.read_json(data)['observations']
    check(rows and all(r['slot'] != 'heldout' for r in rows), 'expected target observations only')
    trial.ingest(folder, pin)
    result = {}
    for r in rows:
        key = r['a_id'], r['slot']
        check(key not in result, 'duplicate target observation')
        result[key] = r
        for name in ('stdout', 'stderr', 'report'):
            if name in r['measurement']:
                h = r['measurement'][name]
                check(capture(dest, score.raw_stream(folder, h)) == h, 'target stream changed')
    return result


def measure_one(item, trial, store, runtime, external, only, strict):
    route, edits = item
    i, src_id = route['a_id'], route['source']
    rows, log = [], []
    with tempfile.TemporaryDirectory(prefix='rw119-') as tmp:
        base = Path(tmp).resolve()
        src = base/'package'
        materialize(src, route, edits)
        for n, q in enumerate(route['checks']):
            slot = q['slot']
            if only and slot != 'heldout':
                continue
            if (i, slot) in external:
                rows.append(external[i, slot])
                log.append(dict(slot=slot, origin='external'))
                continue
            if slot != 'heldout' and not targets.available(i, q):
                log.append(dict(slot=slot, origin='missing'))
                continue
            ctx = Context(i, src, base/str(n), src_id, store, runtime, strict)
            if slot == 'heldout':
                measured = semantic.measure(ctx, trial.held[i])
            else:
                measured = targets.measure(ctx, q)
            check(source_tree(src) == src_id, 'candidate changed during evaluation')
            rows.append(dict(a_id=i, task=route['task'], trial=route['trial'], source=src_id,
                             slot=slot, binding=q['binding'], measurement=measured))
            log.append(dict(slot=slot, origin='local', calls=ctx.calls))
    print(i, 'recorded', len(rows), 'of', len(route['checks']), 'slots', file=sys.stderr, flush=True)
    return rows, (i, log)


def components(trial, i, row, store):
    """Use the same component parsers as the official conjunctive semantic slot."""
    held = trial.held[i]
    parent = trial.parents[i]
    m = row['measurement']
    if m['state'] != 'all_of':
        return []
    prev = m['inherited']
    parts = held['inherited']['parts']
    old = dict(row, binding=held['inherited']['binding'])
    results = []
    if series(i) == 'L':
        if prev['state'] == 'all_of':
            for part, record in zip(parts, prev['parts']):
                verdict = score.evidence_status(parent, dict(old, measurement=record), store, True, part)
                results.append(dict(layer='inherited', binding=mark(part), verdict=verdict))
    else:
        verdict = score.evidence_status(parent, dict(old, measurement=prev), store, True)
        results.append(dict(layer='inherited', binding=mark(parts[0]), verdict=verdict))
    for p, record in zip(held['supplements'], m['supplements']):
        verdict = scoring.native_status(p, record, row['source'], store)
        results.append(dict(layer=p['layer'], binding=mark(p), verdict=verdict))
    return results


def reports(trial, store, pin):
    # The official scorer checks all identities, streams, component counts and slot bindings first.
    final = trial.score(store, pin)
    data = read(store/'manifest.json')
    check(sha(data) == pin, 'changed manifest')
    rows = score.read_json(data)['observations']
    sem = {r['a_id']:r for r in rows if r['slot'] == 'heldout'}
    results, subchecks = [], Counter()
    for i, held in trial.held.items():
        parts = []
        if i in sem:
            verdict = scoring.status(trial.parents[i], held, sem[i], store)
            parts = components(trial, i, sem[i], store)
        else:
            candidate = trial.bound.get(i)
            verdict = candidate['state'] if candidate and candidate['state'] != 'delivered' else 'not_run'
        subchecks.update(v['verdict'] for v in parts)
        results.append(dict(a_id=i, outcome=verdict, components=parts))
    pending = [v['a_id'] for v in results if v['outcome'] in fr.UNRESOLVED]
    passed = sum(v['outcome'] == 'pass' for v in results)
    summary = dict(schema='miragent-fr8-semantics/1', suite=PIN, run=trial.run, request=mark(trial.request),
                   store=pin, denominator=len(results), passed=passed, unresolved=pending,
                   failed=len(results)-passed-len(pending), semantic_rate=None if pending else passed/len(results),
                   registered_components=251, reported_components=sum(subchecks.values()),
                   component_outcomes=dict(subchecks), results=results)
    return final, summary


def summary(full, sem):
    return dict(suite=PIN, pin=sem['store'], run=sem['run'], tasks=full['denominator'],
                semantic_passed=sem['passed'], semantic_failed=sem['failed'],
                semantic_unresolved=len(sem['unresolved']), semantic_rate=sem['semantic_rate'],
                component_outcomes=sem['component_outcomes'], fixed=full['fixed'], failed=full['failed'],
                unresolved=len(full['unresolved']), rate=full['rate'], group_macro_rate=full['group_macro_rate'])


def measure(trial, args, runtime, environment, runner):
    out = args.out.resolve()
    check(not args.out.is_symlink() and not out.exists() and out.parent.is_dir() and out != ROOT
          and ROOT not in out.parents and runtime not in out.parents, 'use a new external output directory')
    check(not args.semantic_only or args.targets is None, 'cannot import targets in semantic-only mode')
    out.mkdir(mode=0o700)
    store = out/'store'
    store.mkdir()
    external = external_targets(trial, args.targets.resolve(strict=True) if args.targets else None,
                                args.targets_pin, store)
    request = trial.request
    put(out/'request.json', request)
    rows, calls = [], {}

    def run(item):
        return measure_one(item, trial, store, runtime, external, args.semantic_only, args.strict)

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for chunk, (i, info) in pool.map(run, trial.changed_cases(request)):
            rows.extend(chunk)
            calls[i] = info
    check(len(calls) == len(request['requests']), 'incomplete candidate handoff')
    doc = dict(schema=fr.SCHEMA, suite=PIN, run=trial.run, request=mark(request), observations=rows)
    pin = put(store/'manifest.json', doc)
    full, sem = reports(trial, store, pin)
    put(out/'score.json', full)
    put(out/'semantics.json', sem)
    audit = dict(schema='miragent-fr8-local/1', evaluator=runner, runtime=environment, calls=calls,
                 target_pin=args.targets_pin, strict=args.strict, pin=pin, request=mark(request),
                 score=mark(full), semantics=mark(sem))
    audit_pin = put(out/'measurement.json', audit)
    return dict(summary(full, sem), audit_pin=audit_pin)
