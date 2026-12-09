"""Exact three-cycle instances with repeated sources and exterior nonsources."""

import json
from functools import lru_cache
from fair_division import disjoint, line, minimal_sets

# Coordinates are the endpoint singleton utilities, in common integer units.
CORE = [[(52, 79), (68, 0)], [(0, 107), (80, 12)], [(80, 27), (0, 92)]]
GOOD = (60, 32)


def examples():
    yield [2, 2, 5, 5, 8, 8], [CORE[k] for k in [0, 0, 1, 1, 2, 2]], [0, 2, 4]
    yield [0, 2, 5, 8, 10], [[(141, 0)]] + CORE + [[(0, 140)]], [1, 2, 3]


def check(positions, blocks, reps):
    points = [p for block in blocks for p in block] + [GOOD]
    bundles = []
    offset = 0
    for block in blocks:
        bundles.append(((1 << len(block)) - 1) << offset)
        offset += len(block)
    g = 1 << offset
    # Only queried masks are evaluated, including one-good deletions.
    matrix = line(points, positions, 10)

    @lru_cache(None)
    def val(i, b):
        return sum(x for j, x in enumerate(matrix[i]) if b & (1 << j))

    agents = range(len(blocks))
    u = [val(i, b) for i, b in enumerate(bundles)]

    def efx(x):
        return all(
            val(i, x[i]) >= val(i, b ^ (1 << j))
            for i in agents
            for b in x
            for j in range(len(points))
            if b & (1 << j)
        )

    def champs(b):
        return {i for i in agents if val(i, b) > u[i]}

    assert disjoint(bundles) and efx(bundles)
    edges = {(i, j) for i in agents for j in agents if val(i, bundles[j]) > u[i]}
    assert edges == (set() if len(blocks) == 6 else {(1, 0), (3, 4)})
    sources = set(agents) - {j for _, j in edges}
    reach = [{j for j in sources if positions[j] == positions[s]} for s in reps]
    for group in reach:
        group.update(j for i, j in edges if i in group)
    k = [b & -b for b in bundles]
    for h, s in enumerate(reps):
        z = k[s] | g
        assert z in dict(minimal_sets(bundles[s] | g, champs))
        assert [j for j, r in enumerate(reach) if r & champs(z)] == [(h + 1) % 3]
    # Check blocking for every source and every locally minimal choice.
    for s in sources:
        r = next(group for group in reach if s in group)
        choices = minimal_sets(bundles[s] | g, champs)
        assert choices and all(not (r & c) for _, c in choices)
    left, _, right = reps
    x = bundles[:]
    for s, t in [(left, right), (right, left)]:
        pool = (bundles[s] ^ k[s]) | k[t]
        assert s in dict(minimal_sets(pool, champs))[pool]
        x[s] = pool
    assert disjoint(x) and efx(x) and sum(x) == sum(bundles)
    assert all(val(i, x[i]) >= u[i] for i in agents)
    assert all(val(i, x[i]) > u[i] for i in (left, right))
    if len(blocks) == 5:
        outside = x[:]
        outside[0], outside[left] = x[left], bundles[0]
        outside[4], outside[right] = x[right], bundles[4]
        assert disjoint(outside) and sum(outside) == sum(bundles) and efx(outside)
        assert all(val(i, outside[i]) > u[i] for i in (0, left, right, 4))
    return [val(i, x[i]) - u[i] for i in agents]


def duplicate_local_shift():
    # Two equal sources can champion the same enlarged bundle. Either route frees source 0.
    values = [[2, 2, 1], [2, 2, 1]]
    from fair_division import tables, feasible

    v, t = tables(values)
    u = (2, 2)
    choices = minimal_sets(5, lambda e: {i for i, row in enumerate(v) if row[e] > u[i]})
    assert dict(choices) == {5: {0, 1}}
    for out in ((5, 2), (2, 5)):
        assert disjoint(out) and feasible(v, t, out) and sum(out) == 7
        assert sorted(v[i][b] for i, b in enumerate(out)) == [2, 3]


if __name__ == "__main__":
    duplicate_local_shift()
    print(json.dumps(dict(utility_gains=[check(*example) for example in examples()])))
