"""Split membership is independent of the official scoring groups and benchmark denominator."""
from collections import Counter, defaultdict
from itertools import combinations
from .common import DELIVERY, check, ids, index, mark, table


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


def assign_folds(rows, grouping):
    # Optional deterministic cross-validation labels. Keep the full 119-task evaluation intact.
    blocks = defaultdict(list)
    for i, unit in grouping.items():
        blocks[unit].append(i)

    def vector(block):
        return (len(block), sum(i.startswith('L') for i in block),
                sum(rows[i]['configurations'] for i in block), sum(rows[i]['goals'] for i in block))

    folds = [[] for _ in range(5)]
    result = {}
    for unit, block in sorted(blocks.items(), key=lambda p: (tuple(-x for x in vector(p[1])), mark(p[0]))):
        pos = min(range(5), key=lambda j: (vector(folds[j]), j))
        folds[pos].extend(block)
        result.update({i: pos + 1 for i in block})
    # Exchange same-size blocks with identical A/L counts to balance workload.
    # A strict decrease of the integer cost makes this deterministic and terminating.
    units = {k: vector(v) for k, v in blocks.items()}
    loads = [list(vector(block)) for block in folds]
    def cost(c, g):
        return c*c + 4*g*g

    while True:
        best = (0, '', '')
        for u, v in combinations(sorted(blocks), 2):
            x, y = result[u] - 1, result[v] - 1
            if x == y or units[u][:2] != units[v][:2]:
                continue
            a, b = loads[x][2:]
            c, d = loads[y][2:]
            dc, dg = units[v][2] - units[u][2], units[v][3] - units[u][3]
            delta = cost(a+dc, b+dg) + cost(c-dc, d-dg) - cost(a, b) - cost(c, d)
            best = min(best, (delta, u, v))
        delta, u, v = best
        if delta >= 0:
            return result
        x, y = result[u], result[v]
        for n in (2, 3):
            shift = units[v][n] - units[u][n]
            loads[x-1][n] += shift
            loads[y-1][n] -= shift
        result.update({i: y for i in blocks[u]})
        result.update({i: x for i in blocks[v]})


def maps():
    data = members()
    shared = ('group', 'archive', 'tree', 'projection', 'result_tree')
    source = components(data, shared)
    strict = components(data, shared + ('crate',))
    check(len(set(source.values())) == 107 and len(set(strict.values())) == 104, 'split counts')
    folds = assign_folds(data, strict)
    for i, r in data.items():
        r.update(source_unit=source[i], crate_unit=strict[i], fold=folds[i])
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
