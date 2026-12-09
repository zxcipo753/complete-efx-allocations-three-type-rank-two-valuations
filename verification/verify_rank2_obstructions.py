"""Check finite recombination, continuation and selection rules by exhaustive enumeration."""

import json
from itertools import combinations, permutations, product
from functools import lru_cache
from fractions import Fraction
from pathlib import Path
from fair_division import bits, complete_efx, line, minimal_sets, weights

DATA = json.loads(Path(__file__).with_name("rank_two_instances.json").read_text())


def check_templates(name, points, sizes):
    positions = [0, 1, 4, 5]
    v = [weights(row) for row in line(points, positions, 5)]
    goods = 1 << (len(points) - 1)
    blocks, offset = [], 0
    for size in sizes:
        blocks.append(((1 << size) - 1) << offset)
        offset += size
    assert 1 << offset == goods
    u = [row[b] for row, b in zip(v, blocks)]
    assert all(row[b] <= u[i] for i, row in enumerate(v) for b in blocks)

    @lru_cache(None)
    def champs(b):
        return sum(1 << i for i, row in enumerate(v) if row[b] > u[i])

    @lru_cache(None)
    def choices(pool):
        return dict(minimal_sets(pool, champs))

    @lru_cache(None)
    def eligible(pool):
        agents = 0
        for c in choices(pool).values():
            agents |= c
        return agents

    k = [b & -b for b in blocks]
    d = [b ^ core for b, core in zip(blocks, k)]
    for s, b in enumerate(blocks):
        options = choices(b | goods)
        assert k[s] | goods in options and not (eligible(b | goods) & (1 << s))
        if name in ("unique", "expanded", "leftover"):
            assert list(options) == [k[s] | goods]
    agents = range(4)
    if name == "cycle":
        # Robust ordinary edge: every minimal choice from the pool can go to its owner.
        ordinary = {
            (s, t)
            for s, t in permutations(agents, 2)
            if choices(k[s] | d[t]) and all(c & (1 << t) for c in choices(k[s] | d[t]).values())
        }
        extra = {(s, t) for s, t in permutations(agents, 2) if champs(k[s] | goods) & (1 << t)}
        cycles = 0
        for length in (2, 3, 4):
            for cycle in permutations(agents, length):
                if cycle[0] != min(cycle):
                    continue
                edges = list(zip(cycle, cycle[1:] + cycle[:1]))
                cycles += 1
                assert (
                    any(e not in ordinary | extra for e in edges)
                    or sum(e not in ordinary for e in edges) > 1
                )
        return dict(simple_cycles=cycles, ordinary=sorted(ordinary), extra=sorted(extra))
    if name == "leftover":
        edges = [(s, t) for s, t in permutations(agents, 2) if champs(k[s] | goods) & (1 << t)]
        assert set(edges) == {(0, 2), (2, 3), (3, 1), (1, 0)}
        for s, t in edges:
            assert not (eligible(blocks[t] | d[s]) & (1 << s))
        return dict(edges=edges)
    counts = []
    for length in ((2,) if name == "expanded" else (2, 3, 4)):
        count = 0
        for group in combinations(agents, length):
            # Source cores are used once each. A remainder or the good may be used at most once.
            for tails in permutations(group + (-1,), length):
                pools = [k[s] | (goods if t == -1 else d[t]) for s, t in zip(group, tails)]
                for recipients in permutations(group):
                    count += 1
                    assert not all(eligible(pool) & (1 << i) for pool, i in zip(pools, recipients))
            if name == "expanded":
                s, t = group
                pools = [k[s] | k[t], d[s] | d[t] | goods]
                for order in (group, group[::-1]):
                    count += 1
                    assert not all(eligible(pool) & (1 << i) for pool, i in zip(pools, order))
        counts.append(count)
    result = dict(assignments_by_size=counts)
    if name == "algorithm":
        # Source 1 also permits good 5 as its initial core. This alternative split works.
        assert set(choices(blocks[1] | goods)) == {8 | goods, 32 | goods}
        assert choices(k[0] | goods)[k[0] | goods] & (1 << 1)
        assert choices(32 | d[0])[34] & (1 << 0)
        result["alternative_initial_split"] = dict(source=1, core=32, assigned_masks=[34, 4097])
    return result


def global_pairs(positions, blocks, good):
    n = len(positions)

    def evaluated(i, a, b):
        return (1000 - positions[i]) * a + positions[i] * b

    totals = [tuple(map(sum, zip(*block))) for block in blocks]
    u = [evaluated(i, *total) for i, total in enumerate(totals)]
    assert all(evaluated(i, *v) <= u[i] for i in range(n) for v in totals)

    def options(pool):
        types = sorted(set(pool))
        caps = tuple(pool.count(p) for p in types)
        found = []
        for counts in product(*(range(c + 1) for c in caps)):
            a = sum(c * p[0] for c, p in zip(counts, types))
            b = sum(c * p[1] for c, p in zip(counts, types))
            excess = [evaluated(i, a, b) - u[i] for i in range(n)]
            if max(excess) <= 0:
                continue
            if any(
                excess[i] > evaluated(i, *p) for c, p in zip(counts, types) if c for i in range(n)
            ):
                continue
            found.append((counts, {i for i in range(n) if excess[i] > 0}))
        return caps, found

    for i, row in enumerate(blocks):
        _, choices = options(row + [good])
        assert choices and all(i not in ch for _, ch in choices)
    working = []
    for i, j in combinations(range(n), 2):
        caps, choices = options(blocks[i] + blocks[j] + [good])
        if any(
            all(a + b <= c for a, b, c in zip(x, y, caps))
            for x, cx in choices
            if i in cx
            for y, cy in choices
            if j in cy
        ):
            working.append((i, j))
    return working


def pair_examples():
    outer = [
        [(11328, 9828), (1354, 33)],
        [(3152, 26)] * 4 + [(0, 3587)] * 3,
        [(9600, 9600), (1850, 0), (0, 1850), (290, 290)],
        [(3587, 0)] * 3 + [(26, 3152)] * 4,
        [(9828, 11328), (33, 1354)],
    ]
    mirror = global_pairs([0, 129, 500, 871, 1000], outer, (1200, 1200))
    assert mirror == [(0, 2), (0, 3), (1, 4), (2, 4)]
    four = [
        [(11542, 9319), (1627, 537)],
        [(3177, 142)] * 4 + [(89, 3202)] * 3,
        [(3587, 0)] * 3 + [(26, 3152)] * 4,
        [(9828, 11328), (33, 1354)],
    ]
    five = [
        [(11324, 9814), (1377, 185)],
        [(3152, 34)] * 4 + [(0, 3587)] * 3,
        [(9577, 9602), (1884, 68), (0, 1850), (290, 237)],
        [(3365, 0)] * 3 + [(0, 3152)] * 4,
        [(9283, 11371), (0, 1294)],
    ]
    four_pairs = global_pairs([0, 453, 871, 1000], four, (1626, 1119))
    five_pairs = global_pairs([0, 240, 508, 750, 1000], five, (1200, 1199))
    assert four_pairs == [(0, 1)] and five_pairs == [(0, 2), (3, 4)]
    return dict(
        mirror_working_pairs=mirror, four_agent_minimum=four_pairs, five_agent_minimum=five_pairs
    )


def continuation(a, b, positions, blocks, full_floor):
    rows = line(list(zip(a, b)), positions, 100)
    full = (1 << len(a)) - 1
    assert sum(blocks) == full and all(not (x & y) for x, y in combinations(blocks, 2))
    A, B, L, R = blocks
    from fair_division import tables

    value, trim = tables(rows)
    first = len(rows) - 3
    if first:
        bound = max(trim[0][s] for s in blocks)
        assert bound <= value[0][A] <= value[0][B]
    accepted = set()
    for i in range(first, len(rows)):
        v, t = value[i], trim[i]
        bound = max(t[s] for s in blocks)
        assert max(v[A], v[B]) < bound
        accepted.update(s for s in (L, R) if v[s] >= bound)
        assert any(t[S] > v[B] and v[A] + min(v[h] for h in bits(S)) > v[B] for S in (L, R))
    assert accepted == {L, R}
    floor = [(v if full_floor else t)[B] for v, t in zip(value[first:], trim[first:])]
    assignments = list(complete_efx(value[first:], trim[first:], full ^ B))
    assert assignments and not any(
        all(row[s] >= f for row, s, f in zip(value[first:], x, floor)) for x in assignments
    )
    return dict(efx_repartitions=len(assignments), floors=floor)


def selection():
    from fair_division import tables

    points = [(86, 8), (51, 25), (32, 43), (2, 5), (198, 546), (1, 5), (6, 90), (4, 93)]
    assert all(Fraction(y, x) < Fraction(v, u) for (x, y), (u, v) in zip(points, points[1:]))
    v, t = tables(list(zip(*points)))
    options = set(complete_efx(v, t))
    assert options
    for j in range(9):
        s = (1 << j) - 1
        assert (s, 255 ^ s) not in options and (255 ^ s, s) not in options
    v, t = tables([[19, 26, 30, 27, 8], [6, 24, 31, 34, 16]])
    certificates = {
        19: (23, 5, 1, 5),
        21: (23, 19, 1, 5),
        25: (15, 5, 1, 5),
        6: (23, 19, 1, 4),
        10: (15, 3, 1, 3),
        12: (15, 19, 1, 4),
    }
    assert {s for s, _ in complete_efx(v, t)} == set(certificates)

    def utility(mask):
        return v[0][mask], v[1][31 ^ mask]

    for s, (x, y, p, q) in certificates.items():
        assert all(
            a**p * b**q > c ** (p + q) for a, b, c in zip(utility(x), utility(y), utility(s))
        )
    return dict(ordered_splits=18, weighted_product_exclusions=len(certificates))


def main():
    results = {}
    for name, points in DATA.items():
        sizes = [2, 3, 3, 2] if name == "expanded" else [2] * 4 if name == "leftover" else [3] * 4
        results[name] = check_templates(name, points, sizes)
    results.update(pair_examples())
    results["full_floor"] = continuation(
        [19, 10, 0, 0, 0, 0, 28, 17],
        [8, 7, 30, 5, 15, 0, 0, 8],
        [0, 97, 100],
        (130, 24, 5, 96),
        True,
    )
    results["deletion_floor"] = continuation(
        [47, 61, 5, 62, 0, 0, 0, 0, 17, 0],
        [8, 20, 5, 34, 0, 0, 0, 31, 0, 35],
        [0, 41, 42, 100],
        (305, 6, 576, 136),
        False,
    )
    results.update(selection())
    print(json.dumps(results, sort_keys=True))


if __name__ == "__main__":
    main()
