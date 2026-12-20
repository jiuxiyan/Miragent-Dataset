"""Controlled parser rehearsals. Archived streams only. No trials, method scores or test executions."""
from collections import Counter
from pathlib import Path
import tempfile

from ..behavior import a_controls
from ..common import Snapshot, check, ids, index, load, mark, packed, read, sha
from ..evidence import Receipts
from .baseline import BASELINE, private
from .controls import receipt_bytes, role
from .release import registry, sc
from .scoring import native_output, native_route, status


def native_files(store, i, layer, side):
    if layer == 'ownership':
        folder = store / 'correction' / i / side
        record = load(folder / 'record.json')
        return folder, record, record['runs'], str
    pool = store / 'focus' if layer == 'focus' else store
    folder = pool / 'receipts' / i / side
    record = load(folder / 'receipt.json')
    return folder, record, record['observations'], role


def evidence(root, vault, counts):
    """Present actual reference bytes to the candidate-side grammar. Do not export these fixtures."""
    root = Path(root).resolve()
    store = private(root)
    db = Receipts(Snapshot(), root)
    revisions = a_controls()[0]
    maintenance = ids(BASELINE / 'maintenance.jsonl')
    parents = index(sc.suite())
    doc, rules = registry()
    objects = vault / 'objects'
    objects.mkdir()

    def capture(path):
        raw = read(path)
        h = sha(raw)
        if raw and not (objects / h).exists():
            (objects / h).write_bytes(raw)
        return h

    for task in doc['tasks']:
        i, ref = task['a_id'], task['reference']
        rule, parent = rules[i], parents[i]
        measurements = []
        for part in rule['inherited']['parts']:
            binding = rule['inherited']['binding']
            if i in maintenance:
                link = load(store / 'ledger/links' / i / 'dev.json')
                outcome = root / link['path']
                check(sha(read(outcome)) == link['sha256'] == maintenance[i]['receipts']['dev']
                      and load(outcome)['source_tree'] == ref, 'wrong maintenance control ' + i)
                folder, stem = outcome.parent, 'run.'
                counts['maintenance'] += 1
            elif i.startswith('A-'):
                check(ref == parent['reference'], 'unlinked reference ' + i)
                folder = root / 'repair-evaluation/semantic/runs' / revisions[i]['revision'] / i / 'reference'
                stem = 'run.'
            else:
                h = part['reference']
                receipt = db.verify(h)
                check(receipt['tree'] == ref and receipt['exit_code'] == 0 and receipt['status'] == 'pass',
                      'legacy reference ' + i)
                folder, stem = root / db.rows[h]['受控路径'], ''
            m = dict(state='observed', engine='semantic', stage='run', compiled_tree=ref, after_tree=ref,
                     code=0, postcondition=True, checks_intact=True, check_binding=binding, client=part['client'],
                     profile=part['profile'], lock=part['lock'], environment=part['environment'],
                     stdout=capture(folder / (stem + 'stdout')), stderr=capture(folder / (stem + 'stderr')),
                     selector=binding if i.startswith('A-') else mark(part))
            if i.startswith('L-'):
                m['recipe'] = part['configuration']
            measurements.append(m)
            counts['inherited'] += 1
        inherited = measurements[0] if i.startswith('A-') else dict(state='all_of', parts=measurements)
        additions = []
        for p in rule['supplements']:
            layer = p['layer']
            correction = layer == 'ownership'
            for side in ('old', 'reference'):
                folder, record, runs, name = native_files(store, i, layer, side)
                check(sha(packed(record)) == p[side] and record['client'] == p['client']
                      and record['source' if correction else 'tree'] == task[side],
                      'changed measurement context ' + i)
                if side == 'old':
                    check(all(record[k] == p[k] for k in ('manifest', 'client', 'lock'))
                          and record['profile'] == p['environment'], 'old context ' + i)
                for pos, run in enumerate(runs):
                    out, err = receipt_bytes(folder, name(pos), run)
                    process = dict(code=run['code'], stage='run', postcondition=run['code'] == 0)
                    expected = 'behavior_changed' if pos >= 3 or correction and side == 'old' else 'pass'
                    check(native_output(p, process, out, err) == expected, 'comparison outcome ' + i)
                    counts[('correction_' if correction else 'paired_') + expected] += 1
            # This is a parser test. Endpoint-specific locks have already been checked above.
            # Evaluate reference output using the exact old-side recipe required for future candidates.
            additions.append(dict(native_route(p), state='observed', engine='semantic', stage='run',
                                  compiled_tree=ref, after_tree=ref, code=0, postcondition=True, checks_intact=True,
                                  stdout=capture(folder / (name(0) + '.stdout')),
                                  stderr=capture(folder / (name(0) + '.stderr'))))
            counts['added'] += 1
        m = dict(state='all_of', inherited=inherited, supplements=additions)
        row = dict(slot='heldout', a_id=i, measurement=m, binding=rule['binding'], source=ref)
        yield parent, rule, row


def verify(root):
    counts = Counter()
    with tempfile.TemporaryDirectory(prefix='semantics-') as directory:
        vault = Path(directory).resolve()
        for parent, rule, row in evidence(root, vault, counts):
            check(status(parent, rule, row, vault) == 'pass', 'joined semantic control ' + row['a_id'])
            counts['joined'] += 1
            # Each recorded component is necessary. Only vary the synthetic postcondition in memory.
            m = row['measurement']
            old = m['inherited']
            parts = old['parts'] if old['state'] == 'all_of' else [old]
            for component in parts + m['supplements']:
                check(component['postcondition'] is True, 'incomplete parser control')
                component['postcondition'] = False
                check(status(parent, rule, row, vault) == 'wrong_result', 'missed mandatory component')
                counts['failed_postconditions_blocked'] += 1
                component['postcondition'] = True
            # Recheck each required supplement with its output missing. A pass is impossible.
            for m in row['measurement']['supplements']:
                previous = m['stdout']
                m['stdout'] = sc.EMPTY
                check(status(parent, rule, row, vault) == 'invalid_measurement', 'empty control accepted')
                counts['empty_blocked'] += 1
                m['stdout'] = previous
    check(counts == dict(inherited=124, maintenance=14, added=127, joined=119, empty_blocked=127,
                         failed_postconditions_blocked=251,
                         paired_pass=756, paired_behavior_changed=360, correction_pass=3,
                         correction_behavior_changed=5), 'incomplete fr-8 replay')
    return dict(counts)
