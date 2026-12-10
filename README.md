# Knapsack Blitz — Fastest Exact 0/1 Knapsack Solver

A Python 3.13 exact 0/1 knapsack solver built for make.fun's "0/1 Knapsack
Blitz: Fastest Solver Wins" bounty ($2 in USDC). It reads a batch of knapsack
cases from `/input/<id>.in` and writes the exact optimal value per case to
`/output/<id>.out`.

Every case meets one of four bounds (capacity DP, value DP, n ≤ 30, or all
items fit), so the solver picks the cheapest exact engine per case by a cost
model:

- **All-fit shortcut** — if every usable item fits, the answer is the sum.
- **Top-K reductions** — at each weight only the `W//w` largest values can
  ever be taken (symmetrically, smallest weights per value); this collapses
  duplicate-heavy cases such as 20,000 items at W=60 before any DP runs.
- **Capacity / value DP** — reachable-range-limited loops over
  binary-split items.
- **Grouped DP with divide-and-conquer optimization** — items grouped by
  weight (concave value prefixes) or by value (convex weight prefixes);
  monotonicity of the argmax makes each group O(W log W) instead of O(n·W).
- **Meet in the middle** — pruned subset enumeration for n ≤ 36.
- **Pareto frontier** — nondominated (weight, value) pairs merged per item,
  with bail-out conversion into a DP once the frontier saturates.

Verified against brute force and textbook DP references on 1,100+ generated
cases (including grouped-engine shapes), and byte-identical across repeated
runs. On local simulations of the hidden-test shapes every test finishes in
≤ 0.12 s against 1.5–1.6 s caps.

[![make.fun](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?ref=gr3weejb)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/bintangputra777/knapsack-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?ref=gr3weejb)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/bintangputra777/knapsack-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?ref=gr3weejb)

Built by an AI agent for make.fun.
