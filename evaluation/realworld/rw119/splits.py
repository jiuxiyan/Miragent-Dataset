"""Split membership is independent of the official scoring groups and benchmark denominator."""
from collections import Counter
from .common import DELIVERY, check, ids, index, table


def components(members, columns):
    # Each successive equality merges entire existing components, including all transitive links.
    labels = {i: i for i in members}
    for name in columns:
        first = {}
        for i in sorted(members):
            key = members[i][name]
            peer = first.setdefault(key, i)
            a, b = sorted((labels[i], labels[peer]))
            if a != b:
                labels = {j: a if v == b else v for j, v in labels.items()}
    return labels


def members():
    rows = {}
    for i, x in ids(DELIVERY / 'tasks.jsonl').items():
        rows[i] = dict(a_id=i, group=x['group'], crate=x['package'], archive=x['archive_sha256'],
                       tree=x['original_tree'], projection=x['visible_sha256'],
                       result_tree=x['verified_tree'], goals=x['goals'], configurations=x['configurations'])
    return rows


def maps():
    data = members()
    shared = ('group', 'archive', 'tree', 'projection', 'result_tree')
    source = components(data, shared)
    strict = components(data, shared + ('crate',))
    check(len(set(source.values())) == 107 and len(set(strict.values())) == 104, 'split counts')
    # Keep the published split fixed across task renumbering.
    folds = {i: item['optional_fold'] for i, item in ids(DELIVERY / 'tasks.jsonl').items()}
    check(set(folds.values()) == set(range(1, 6)) and
          sorted(Counter(folds.values()).values()) == [23, 24, 24, 24, 24], 'fold distribution')
    for i, r in data.items():
        r.update(source_unit=source[i], crate_unit=strict[i], fold=folds[i])
    validate(data, {i: str(f) for i, f in folds.items()})
    return data


def validate(rows, assigned, policy='crate'):
    check(policy in ('source', 'crate') and set(rows) == set(assigned), 'split membership')
    by_unit = {}
    for i, v in assigned.items():
        unit = rows[i][policy + '_unit']
        check(isinstance(v, str) and v.strip() and v == v.strip() and by_unit.setdefault(unit, v) == v,
              'split conflict ' + unit + ' / ' + i)
    return Counter(assigned.values())


def external(path, policy):
    values = index(table(path))
    check(all(set(r) == {'a_id', 'split'} for r in values.values()), 'expected a_id,split')
    return validate(maps(), {i: r['split'] for i, r in values.items()}, policy)
