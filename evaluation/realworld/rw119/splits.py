"""Split membership is independent of the official scoring groups and benchmark denominator."""
from collections import Counter, defaultdict
from itertools import combinations
from .common import (SCORING, SPLIT, Snapshot, check, csvbytes, ids, index, mark, packed, table, verify_files)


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


def members(s):
    projections = ids(SCORING / 'masks.jsonl')
    verified = ids(SCORING / 'contracts.jsonl')
    rows = {}
    for i in s.all:
        x = s.admitted[i]
        rows[i] = dict(a_id=i, group=x['group'], crate=x['package'], archive=s.inputs[i]['source_sha256'],
                       tree=s.formal[i]['original_tree'], projection=projections[i]['content'],
                       result_tree=verified[i]['verified_tree'], goals=x['goals'], configurations=x['configurations'])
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


def maps(s):
    data = members(s)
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


def build(s):
    rows = maps(s)
    edges = []
    for left, right in combinations(rows.values(), 2):
        fields = [k for k in ('group', 'archive', 'tree', 'projection', 'result_tree', 'crate')
                  if left[k] == right[k]]
        if fields:
            edges.append(dict(left=left['a_id'], right=right['a_id'], shared='+'.join(fields),
                              cross_group=left['group'] != right['group'],
                              same_archive=left['archive'] == right['archive']))
    check(sum(e['cross_group'] and e['same_archive'] for e in edges) == 4, 'cross-group archives')
    example = {i: str(v['fold']) for i, v in rows.items()}
    totals = validate(rows, example)
    check(len(totals) == 5 and max(totals.values()) - min(totals.values()) <= 1, 'fold sizes')
    summary = {}
    for f in sorted(totals):
        items = [r for r in rows.values() if str(r['fold']) == f]
        summary[f] = dict(tasks=len(items), legacy=sum(r['a_id'].startswith('L') for r in items),
                          units=len(set(r['crate_unit'] for r in items)),
                          goals=sum(r['goals'] for r in items),
                          configurations=sum(r['configurations'] for r in items))
    return {'units.csv': csvbytes(list(rows.values())), 'overlap.csv': csvbytes(edges),
            'folds.csv': csvbytes([dict(a_id=i, split=v) for i, v in example.items()]),
            'summary.json': packed(dict(groups=111, source_units=107, crate_units=104,
                                        official_tasks=119, optional_folds=summary))}


def verify(s, create=False):
    verify_files(SPLIT, build(s), create)


def external(s, path, policy):
    values = index(table(path))
    check(all(set(r) == {'a_id', 'split'} for r in values.values()), 'expected a_id,split')
    return validate(maps(s), {i: r['split'] for i, r in values.items()}, policy)


if __name__ == '__main__':
    from pathlib import Path
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--create', action='store_true')
    ap.add_argument('--assignment', type=Path)
    ap.add_argument('--policy', choices=('source', 'crate'), default='crate')
    args = ap.parse_args()
    snapshot = Snapshot()
    verify(snapshot, args.create)
    if args.assignment:
        print(external(snapshot, args.assignment.resolve(), args.policy))
    print('119 tasks | 111 scoring groups | 107 source units | 104 crate units')
