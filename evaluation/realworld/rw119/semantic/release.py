"""Reconstruct the fr-8 suite from fr-7 and the pinned public semantic constraints."""
from collections import Counter

from .. import fr_core as fr, score as sc
from ..common import DELIVERY, RELEASE, check, ids, index, mark, packed, read, sha
from ..pins import FROZEN

VERSION = 'fr-8'
FR7 = sc.fr7.PIN
PIN = '81de5994e9e586550a89778d883847ce0d7978a3497901782c8006d9052313d3'


def registry():
    for name in ('suite.json', 'heldout.jsonl'):
        check(sha(read(RELEASE / name)) == FROZEN[RELEASE.name + '/' + name], 'changed fr-8 ' + name)
    held = ids(RELEASE / 'heldout.jsonl')
    parents = sc.suite()
    inherited = sc.fr7.registry(DELIVERY / 'heldout.jsonl')
    catalog = ids(DELIVERY / 'tasks.jsonl')
    check(len(held) == len(inherited) == len(parents) == len(catalog) == 119, 'registry size')
    tasks = []
    for t in parents:
        i = t['a_id']
        row = held[i]
        fr.fields(row, 'a_id inherited supplements binding')
        check(row['inherited'] == inherited[i] and row['supplements'], 'changed parent ' + i)
        check(fr.validate(t)['heldout']['binding'] == inherited[i]['binding'], 'unbound fr-7 ' + i)
        binding = mark([VERSION, {k: v for k, v in row.items() if k != 'binding'}])
        check(row['binding'] == binding, 'unbound supplements ' + i)
        new = {k: v for k, v in t.items() if k != 'id'}
        new['requirements'] = [dict(q, binding=binding) if q['slot'] == 'heldout' else q
                               for q in t['requirements']]
        new['reference'] = catalog[i]['verified_tree']
        tasks.append(fr.seal(new))
    extra = [p for h in held.values() for p in h['supplements']]
    check(len(index(extra, 'client')) == 127 and
          Counter(p['rule'] for p in extra) == dict(preserve=126, correct=1), 'fr-8 component roster')
    doc = dict(schema=fr.SCHEMA, suite=mark(sorted(t['id'] for t in tasks)), tasks=tasks)
    check(doc['suite'] == PIN != FR7 and packed(doc) == read(RELEASE / 'suite.json'), 'fr-8 registry drift')
    return doc, held
