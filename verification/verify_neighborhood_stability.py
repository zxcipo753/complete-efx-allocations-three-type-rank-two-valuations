"""Test serial choice in the class of leximin partitions, using scaled integer values."""

import json
import random
from fair_division import bits, disjoint, weights


def partitions(n, m):
    """One unordered nonempty partition per restricted-growth string."""
    bins = [0] * n

    def visit(g, used):
        if n - used > m - g:
            return
        if g == m:
            yield tuple(bins)
            return
        for j in range(min(n, used + 1)):
            bins[j] |= 1 << g
            yield from visit(g + 1, max(used, j + 1))
            bins[j] ^= 1 << g

    yield from visit(0, 0)


def serial_choice(klass, base, values, minimum, count):
    chosen = []
    for i in range(count):
        eligible = {b for p in klass for b in p if base[b] == minimum and b not in chosen}
        assert eligible
        best = max(eligible, key=lambda b: (values[i][b], -b))
        klass = [p for p in klass if best in p]
        chosen.append(best)
        assert klass
    return chosen + [b for b in klass[0] if b not in chosen]


def fair(assignment, values):
    return all(
        v[assignment[i]] >= v[b ^ h]
        for i, v in enumerate(values)
        for j, b in enumerate(assignment)
        if i != j
        for h in bits(b)
    )


def sharpness(nonadditive):
    base = weights([8, 8, 8, 0])
    if nonadditive:
        base[8] = 4
    level = sorted(set(base))
    gap = min(b - a for a, b in zip(level, level[1:]))
    v = [x - int(bool(s & 8) and bool(s & 7)) for s, x in enumerate(base)]
    assert max(2 * abs(x - y) for x, y in zip(base, v)) < gap
    assert all(not fair((s, 15 ^ s), (v, v)) for s in range(16))
    if nonadditive:
        assert all(base[1 << j] > 0 for j in range(4)) and base[9] != base[1] + base[8]
    else:
        assert base[8] == 0


def main():
    rng = random.Random(7053)
    cases = [
        (4, [10, 10, 5, 5, 5, 5, 5]),
        (4, [10, 10, 10, 5, 5, 5, 5]),
        (4, [1] * 7),
        (4, [2] * 5 + [1] * 3),
        (4, [12, 12, 6, 6, 6, 4, 4, 4]),
        (4, [5, 4, 4, 3, 3, 2, 2, 1]),
        (5, [10, 10, 10, 5, 5, 5, 5, 5]),
        (5, [2] * 6 + [1, 1]),
        (5, [6, 6, 4, 4, 3, 3, 2, 2]),
        (3, [4, 4, 2, 2, 2, 2, 2]),
    ]
    checked = 0
    for n, row in cases:
        m = len(row)
        base = weights(row)
        levels = sorted(set(base))
        gap = min(b - a for a, b in zip(levels, levels[1:]))

        def profile(p):
            return tuple(sorted(base[b] for b in p))

        parts = list(partitions(n, m))
        best = max(map(profile, parts))
        klass = [p for p in parts if profile(p) == best]
        for trial in range(50):
            # Independent bundle noise can violate additivity. All these profiles are strictly monotone.
            amp = 50 * gap - 1
            values = [
                [
                    100 * x + (rng.randint(-amp, amp) if trial % 2 else rng.choice((-amp, 0, amp)))
                    for x in base
                ]
                for _ in range(n)
            ]
            out = serial_choice(klass, base, values, best[0], best.count(best[0]))
            assert disjoint(out) and sum(out) == (1 << m) - 1 and fair(out, values)
            checked += 1
    for nonadditive in (False, True):
        sharpness(nonadditive)
    assert checked == 500
    print(
        json.dumps(dict(perturbations=checked, sharpness_profiles=2, allocations_per_profile=16))
    )


if __name__ == "__main__":
    main()
