"""Exact finite allocation and bundle comparisons. Goods use zero-based bit positions."""


def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit
        mask ^= bit


def subsets(mask):
    sub = mask
    while True:
        yield sub
        if sub == 0:
            break
        sub = (sub - 1) & mask


def weights(row):
    result = [0] * (1 << len(row))
    for mask in range(1, len(result)):
        bit = mask & -mask
        result[mask] = result[mask ^ bit] + row[bit.bit_length() - 1]
    return result


def line(points, positions, denominator):
    return [[(denominator - p) * a + p * b for a, b in points] for p in positions]


def tables(matrix):
    value = [weights(row) for row in matrix]
    trim = [
        [max((v[s ^ bit] for bit in bits(s)), default=0) for s in range(len(v))] for v in value
    ]
    return value, trim


def feasible(value, trim, bundles):
    return all(
        value[i][own] >= trim[i][other]
        for i, own in enumerate(bundles)
        for j, other in enumerate(bundles)
        if i != j
    )


def complete_efx(value, trim, goods=None):
    """Enumerate each labeled allocation once, checking assigned pairs as soon as possible."""
    n = len(value)
    full = len(value[0]) - 1 if goods is None else goods
    picked = []

    def visit(i, rest):
        for own in ((rest,) if i == n - 1 else subsets(rest)):
            if any(
                value[i][own] < trim[i][other] or value[j][other] < trim[j][own]
                for j, other in enumerate(picked)
            ):
                continue
            picked.append(own)
            if i + 1 == n:
                yield tuple(picked)
            else:
                yield from visit(i + 1, rest ^ own)
            picked.pop()

    yield from visit(0, full)


def minimal_sets(pool, champions):
    """A monotone envy predicate makes single deletions sufficient for minimality."""
    return [
        (s, champions(s))
        for s in subsets(pool)
        if champions(s) and all(not champions(s ^ bit) for bit in bits(s))
    ]


def disjoint(bundles):
    occupied = 0
    for bundle in bundles:
        if occupied & bundle:
            return False
        occupied |= bundle
    return True
