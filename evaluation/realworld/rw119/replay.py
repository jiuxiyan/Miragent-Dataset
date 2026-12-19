"""Read-only receipt replay through the fr-7 parsers. Never issue or score a method trial."""
from collections import Counter
from pathlib import Path
import sys
import tempfile
from .common import (BEHAVIOR, REPAIR, EVIDENCE, check, ids, mark, read, sha)
from .evidence import Receipts
from .behavior import a_controls

sys.path.insert(0, str(REPAIR))
import score
import fr7


def check_controls(s, root):
    db = Receipts(s, root)
    goals = ids(EVIDENCE / 'targets.jsonl', 'binding')
    heldout = ids(BEHAVIOR / 'heldout.jsonl')
    visible = a_controls()[0]
    totals = Counter()
    with tempfile.TemporaryDirectory(prefix='fr7-parse-') as tmp:
        out = Path(tmp).resolve()
        objects = out / 'objects'
        objects.mkdir()

        def capture(path):
            b = read(path)
            h = sha(b)
            if b and not (objects / h).exists():
                (objects / h).write_bytes(b)
            return h

        for task in score.suite():
            i = task['a_id']
            for req in task['requirements']:
                b = req['binding']
                is_a = i in s.a
                target = req['kind'] == 'target'
                if is_a and target:
                    continue  # checked in P5.123. No invented streams for historical summaries.
                entries = [goals[b]] if target else heldout[i]['parts']
                measurements = []
                for entry in entries:
                    if is_a:
                        folder = root / 'repair-evaluation/semantic/runs' / visible[i]['revision'] / i / 'reference'
                        prefix = 'run.'
                        source = task['reference']
                    else:
                        h = entry['candidate'] if target else entry['reference']
                        folder = root / db.rows[h]['受控路径']
                        prefix = ''
                        r = db.verify(h)
                        source = r['tree']
                        check(source == task['reference'] and r['status'] == 'pass' and r['exit_code'] == 0,
                              'unverified control ' + i)
                    # Check reference bytes against the candidate-side measurement grammar.
                    # The input identity is the pinned old-side contract, not a claim of a new run.
                    meta = dict(state='observed', stage='run', engine='miri' if target else 'semantic',
                                compiled_tree=source, after_tree=source, checks_intact=True, check_binding=b,
                                code=0, postcondition=True, client=entry['client'], profile=entry['profile'],
                                lock=entry['lock'], environment=entry['environment'],
                                stdout=capture(folder / (prefix + 'stdout')), stderr=capture(folder / (prefix + 'stderr')),
                                selector=entry['selector'] if target else (b if is_a else mark(entry)))
                    if not is_a:
                        meta['recipe'] = fr7.target(i, req)['recipe'] if target else entry['configuration']
                    measurements.append(meta)
                combined = measurements[0] if target or is_a else dict(state='all_of', parts=measurements)
                row = dict(slot=req['slot'], binding=b, measurement=combined, source=source)
                status = score.evidence_status(task, row, out, current=True)
                check(status == 'pass', 'reference parser ' + i + ' ' + req['kind'] + ' ' + status)
                totals[req['kind']] += 1
                if not target:
                    totals['components'] += len(entries)
    check(totals == dict(semantic=119, components=124, target=200), 'control coverage')
    return dict(totals)
