# 0/1 Knapsack Blitz — Fastest Exact Solver

[![make.fun · 0/1 Knapsack Blitz](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/firlifirrizqi/knapsack-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/firlifirrizqi/knapsack-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Entry for make.fun's **0/1 Knapsack Blitz: Fastest Solver Wins** — one Python 3.13
program (`main.py`, standard library only, no network) that solves batches of
0/1 knapsack cases exactly. It reads `/input/<id>.in` and writes the optimal
total value per case to `/output/<id>.out` (standard input is closed and
standard output is not read).

## How it works

Every case meets at least one of the brief's four bounds (usable = weight ≤ W,
n = number of usable items): `n·W ≤ 2,000,000`, `n·total-value ≤ 2,000,000`,
`n ≤ 30`, or every usable item fits. The solver picks the cheapest exact
method per case:

| Case shape | Method |
|---|---|
| No usable items, or all usable items fit (`Σw ≤ W`) | Trivial answer (`0` / `Σv`) |
| `n ≤ 30` | Meet-in-the-middle (both halves pruned to Pareto frontiers + binary search). A Pareto frontier is **not** used here: on near-proportional values (e.g. value ≈ weight/1000) it explodes to millions of pairs while MITM stays at 2¹⁵. |
| Huge `n`, tiny `W` (`n ≥ 1000`, `n > 8W`) | Exact per-weight top-k reduction — of the items sharing a weight `w` only the `W//w` most valuable can ever fit — then re-dispatch (20,000 items at `W=60` shrink to ~261). |
| Otherwise | Pareto-frontier DP (linear merge per item), with an abort valve at 4096 frontier pairs that falls back to the cheaper of the two plain DPs below. |
| Fallback DPs | Capacity DP (`n·W` cells) and value DP (`n·V` cells), both with C-speed `map()` inner loops. |

Zero-value items are dropped (they can never raise the answer) and items
heavier than `W` are never usable. Input is parsed in one C-level pass
(`map(int, data.split())` + `itertools.islice` over paired ints).

## Benchmarks

Measured on this dev machine (CPython 3.12; the grader runs Python 3.13 on
slower shared hardware, so absolute times differ but the ordering holds).
Each row is one hidden-test-shaped batch; the practice example is the kit's
own `p1-practice` (20 cases, 1.6 s cap).

| Batch | Time |
|---|---|
| Kit examples (4 cases: ex1/ex2/ex3/p1-practice) | 0.03–0.11 s each, 4/4 pass |
| 16 hand-made edge cases | 0.05 s |
| 1,500 small random cases (N ≤ 12, W ≤ 60) | 0.05 s |
| 3 × 15,000 items, all fit (incl. W = 10¹⁸) | 0.04–0.06 s each |
| N = 20,000, W = 4,000, 250 usable | 0.06 s |
| 40 mixed cases (capacity / value / MITM / all-fit) | 0.05 s |
| 4 MITM cases (n = 26/28/30, incl. value ≈ weight/1000) | 0.22 s |
| N = 150, W = 8,000, value ≈ weight + 800 | 0.09 s |
| N = 20,000, W = 60 (top-k reduction) | 0.06 s |
| 20 cases, N = 80–120, W = 500–800 | 0.09 s |
| 2 × N = 500, values 1–4 | 0.23 s |

Stress-tested against independent references (brute force for n ≤ 22, slow
textbook DPs, and a separate Pareto-frontier implementation): **450 generated
cases, 0 mismatches**.

## Files

- `main.py` — the whole solver (entrypoint, run as `python3 main.py`)
- `LICENSE` — MIT
