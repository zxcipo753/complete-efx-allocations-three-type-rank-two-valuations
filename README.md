# Pareto Improvements and Complete EFX Allocations for Three Types on a Rank-Two Valuation Line

Peiwei Wu (ORCID 0009-0008-3096-1669) and Qian Peng (ORCID 0009-0009-2486-2485). Qian Peng is the corresponding author, qianpeng@student.unimelb.edu.au.

[Read the manuscript](paper/complete_efx_three_type_rank_two.pdf) | [LaTeX source](paper/complete_efx_three_type_rank_two.tex) | [Release 1.0.0](https://github.com/zxcipo753/complete-efx-allocations-three-type-rank-two-valuations/releases/tag/v1.0.0)

Starting from a prescribed partial allocation that is envy-free up to any good, can a new good be made available without lowering anyone's utility? The main theorem constructs a strict Pareto improvement when the local rules are blocked and the envy graph has at most three source types on a rank-two valuation line. With at most three collinear agent types throughout, every partial EFX allocation has a Pareto-preserving completion. Each augmentation costs O(mn + n^2) arithmetic operations. The termination proof gives a finite number of steps.

Existence for three arbitrary additive agent types was established by HV, Ghosal, Nimbhorkar, and Varma. The local result here allows more types among nonsources and applies to any prescribed partial EFX allocation. With zero item values a completion may preserve all utilities with equality. [EC 2025 paper](https://doi.org/10.1145/3736252.3742509)

## Results and checks

| Manuscript result | Check |
| --- | --- |
| Main Theorem and Completion Corollary | [Constructive C++ implementation](verification/verify_main_theorem.cpp) and [two directed triangles](verification/verify_exotic_c3.py). The latter checks duplicate sources, two exterior nonsources, both positive-length paths, and the equivalent local shift between duplicate sources. |
| Theorem 1, utility-potential barriers | [Exact enumeration](verification/verify_potential_barriers.py) of designated utility, fixed-order lexicographic utility, sum, normalized sum, leximax, Nash product, leximin, and normalized leximin. |
| Theorem 2, neighborhood stability | [Serial choice and boundary examples](verification/verify_neighborhood_stability.py). Independent bundle perturbations need not be additive. The assumed radius itself forces strict monotonicity for a positive additive base. |
| Theorem 3, wall crossing and the two-agent frontier | [Exact wall and weight-cell checks](verification/verify_wall_and_kkm_obstructions.cpp), including two weighted-leximin corners and an equal-weight Nash corner. |
| Theorem 4, source-champion cycles | The same C++ checker tests two same-goods counterexamples, allowing a good to remain unallocated. The analytic cycle obstruction assumes the cycle's sources do not champion their own selected bundles. |
| Theorem 5, restricted recombinations | [Exact obstruction checker](verification/verify_rank2_obstructions.py) and [four-agent endpoint coordinates](verification/rank_two_instances.json). The checker includes the five-agent mirror, continuation floors, ordered cuts, weighted products, and two minimum-pair examples. |

In the four-agent fixed-partition example with unique initial minimal envied subsets, every recombination fails even when the algorithm chooses each exchange subset favorably. A second example admits two initial splits at one source, and the checker exhibits a successful exchange under the alternative split.

Normalized objectives divide own utilities by row totals. The symmetric four-agent anchor instance has 635 complete EFX allocations, and its positive perturbation has 515. A change to the two anchor values supplies the simultaneous normalized-sum separation. An equal-row-total four-agent extension supplies the normalized-leximin obstruction.

## Reproduce

Use Python 3.8 or later and a C++17 compiler compatible with g++ or clang++. All verifier dependencies are in the Python or C++ standard library. From the repository root, run

```sh
python3 verification/verify_all.py
```

The runner executes six programs sequentially, compiles the two C++ checkers in a temporary directory, and writes the [machine-readable summary](verification/verification_summary.json). It sets OMP_NUM_THREADS, OPENBLAS_NUM_THREADS, and MKL_NUM_THREADS to one. C++ compilation uses optimization level 2 and treats compiler warnings as errors. The fixed numerical witnesses require no optimization solver or stochastic search. In the finite examples a bundle mask is the sum of 2 to the power of each zero-based good index.

For the manuscript, use Tectonic from the repository root.

```sh
tectonic -X compile paper/complete_efx_three_type_rank_two.tex
```

## Release 1.0.0

December 9, 2026. The preprint gives the two-source Pareto augmentation, its finite completion corollary, a stability neighborhood, and finite obstructions to utility potentials and specified rank-two exchanges. General four-agent additive EFX and unrestricted rank-two EFX remain open.

The manuscript and figures are licensed under CC BY 4.0. The verification software and data are licensed under MIT. [License terms](LICENSE)
