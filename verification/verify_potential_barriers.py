"""Enumerate complete EFX utility maxima using integer arithmetic and exact fractions."""

from fractions import Fraction
from functools import reduce
from operator import mul
from fair_division import complete_efx, disjoint, feasible, tables

CGM = [[8, 2, 12, 2, 0, 17, 1], [5, 0, 9, 4, 10, 0, 3], [0, 0, 0, 0, 9, 10, 2]]
ANCHOR = [[0] * 7 + [1000, 1000]] + [row + [entry, 0] for row, entry in zip(CGM, [16, 15, 10])]
NASH = [
    [0] * 7 + [7547, 2453],
    [78, 22, 120, 20, 9, 170, 0, 162, 0],
    [65, 0, 80, 40, 91, 87, 48, 156, 0],
    [9, 0, 0, 2, 88, 110, 29, 110, 0],
]
SCALED = [[k * v for v in row] for row, k in zip(CGM, (15, 16, 24))]
PART = (384, 14, 17, 32)
OBJECTIVES = (
    "max_v0",
    "lex_1234",
    "sum_util",
    "norm_sum",
    "leximax",
    "nash_prod",
    "leximin",
    "norm_leximin",
)


def comparisons(matrix, partial):
    value, trim = tables(matrix)
    assert disjoint(partial) and feasible(value, trim, partial)
    missing = (len(value[0]) - 1) ^ sum(partial)
    assert missing and missing & (missing - 1) == 0
    totals = [sum(row) for row in matrix]

    def score(allocation):
        u = tuple(row[b] for row, b in zip(value, allocation))
        q = tuple(Fraction(x, d) for x, d in zip(u, totals))
        return (
            u[0],
            u,
            sum(u),
            sum(q),
            tuple(sorted(u, reverse=True)),
            reduce(mul, u, 1),
            tuple(sorted(u)),
            tuple(sorted(q)),
        )

    scores = [score(assignment) for assignment in complete_efx(value, trim)]
    return len(scores), score(partial), tuple(map(max, zip(*scores)))


def main():
    import json

    tilted = [[0] * 7 + [1200, 800]] + ANCHOR[1:]
    equal = [r + [1920 - sum(r)] for r in SCALED] + [[0] * 7 + [1920]]
    assert all(sum(row) == 1920 for row in equal)
    rows = [
        ("symmetric", ANCHOR, PART, 635),
        ("tilted", tilted, PART, 203),
        ("symmetric_positive", [[100 * x + 1 for x in row] for row in ANCHOR], PART, 515),
        ("tilted_positive", [[100 * x + 1 for x in row] for row in tilted], PART, 152),
        ("product", NASH, PART, 126),
        ("scaled_three", SCALED, (14, 17, 32), 21),
        ("equal_totals", equal, (14, 17, 32, 128), 684),
    ]
    denominator = 16648624000168061
    anchor_maxima = {
        "symmetric": (1000, 1069, Fraction(81487, 41354)),
        "tilted": (1200, 1251, Fraction(368633, 206770)),
        "symmetric_positive": (100005, 106909, Fraction(32769749020149961, denominator)),
        "tilted_positive": (120002, 125109, Fraction(29661824817339861, denominator)),
    }
    result = {}
    for name, matrix, assignment, count in rows:
        actual, partial, complete = comparisons(matrix, assignment)
        assert count == actual
        if name in anchor_maxima:
            assert (complete[0], complete[2], complete[3]) == anchor_maxima[name]
            if name.endswith("_positive"):
                assert partial[1] == (200002, 1603, 1502, 1001)
                assert partial[3] == Fraction(32028102253347032, denominator)
            else:
                assert partial[1] == (2000, 16, 15, 10)
                assert partial[3] == Fraction(79587, 41354)
            assert all(partial[j] > complete[j] for j in (0, 1, 2, 4))
            assert (partial[3] > complete[3]) == name.startswith("tilted")
        if name == "product":
            assert (partial[5], complete[5]) == (27799200000, 27209817954)
            assert partial[3] > complete[3]
        if name == "scaled_three":
            assert (partial[6], complete[6]) == ((240, 240, 240), (225, 240, 304))
            assert (partial[7][0], complete[7][0]) == (Fraction(8, 21), Fraction(14, 31))
            assert partial[7] < complete[7] and partial[3] < complete[3]
        if name == "equal_totals":
            assert (partial[6], complete[6]) == ((240, 240, 240, 1920), (225, 240, 304, 1920))
            assert partial[6] > complete[6] and partial[7] > complete[7]
        result[name] = dict(
            complete_efx=count,
            partial_scores=dict(zip(OBJECTIVES, partial)),
            complete_maxima=dict(zip(OBJECTIVES, complete)),
            improving_scores=[
                label for label, x, y in zip(OBJECTIVES, partial, complete) if x > y
            ],
        )
    print(json.dumps(result, default=str, sort_keys=True))


if __name__ == "__main__":
    main()
