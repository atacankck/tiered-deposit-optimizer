#!/usr/bin/env python3
"""
Exact N-Bank Non-Convex Piecewise-Linear Deposit Allocation Optimizer.

Models Turkish tiered high-yield savings accounts ("kademeli faiz / vadesiz alt limit"),
where crossing a balance threshold raises the non-earning cash floor ("alt limit"),
creating downward jump discontinuities in total interest earned.

Theorem used for exact optimization:
  Because each bank's return f_i(x) is affine on every open interval between its
  critical points (0, lower - eps, lower, altLimit), there always exists a global
  optimum in which at most ONE bank sits in the interior of a tier segment, while
  every other bank sits on one of its critical points. We exploit this via exact
  DP over critical-point subsets for the non-residual banks, paired with each
  choice of residual bank.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class Tier:
    lower: float
    alt_limit: float
    rate: float  # annual gross percentage, e.g., 43.0 for 43%


@dataclass(frozen=True)
class BankAccount:
    key: str
    name: str
    tiers: tuple[Tier, ...]
    floor_rate: float = 0.0  # rate earned on the alt_limit floor (usually 0%)


def tier_at(tiers: tuple[Tier, ...], amount: float) -> Tier:
    ordered = sorted(tiers, key=lambda t: t.lower)
    selected = ordered[0]
    for t in ordered:
        if t.lower <= amount + 1e-9:
            selected = t
        else:
            break
    return selected


def annual_gross_interest(bank: BankAccount, amount: float) -> float:
    if amount <= 0:
        return 0.0
    t = tier_at(bank.tiers, amount)
    floor_amt = min(amount, t.alt_limit)
    earning_amt = max(0.0, amount - t.alt_limit)
    return floor_amt * (bank.floor_rate / 100.0) + earning_amt * (t.rate / 100.0)


def critical_points(bank: BankAccount, budget: float, eps: float = 0.01) -> list[float]:
    pts = {0.0, round(budget, 2)}
    for t in bank.tiers:
        if 0.0 <= t.lower <= budget:
            pts.add(round(t.lower, 2))
        if t.lower >= eps and (t.lower - eps) <= budget:
            pts.add(round(t.lower - eps, 2))
        if 0.0 <= t.alt_limit <= budget:
            pts.add(round(t.alt_limit, 2))
    return sorted(p for p in pts if 0.0 <= p <= budget + 1e-9)


def _prune_frontier(states: dict[int, tuple[float, tuple[float, ...]]], max_states: int = 12000):
    """Exact pruning: for each exact kuruş spend s, keep only the highest yield.
    Also drop any state strictly dominated in BOTH higher spend and lower/equal yield?
    NOTE: Because the residual bank can have downward jumps, a larger spend leaves
    a smaller residual which COULD jump UP across a cliff — so we NEVER dominance-prune
    across distinct spends unless exceeding max_states (exact for all standard bank counts).
    """
    if len(states) <= max_states:
        return states
    # Fallback only for huge synthetic N: retain top states by yield per kuruş bucket
    ranked = sorted(states.items(), key=lambda kv: kv[1][0], reverse=True)[:max_states]
    return dict(ranked)


def optimize_exact(
    budget: float,
    banks: list[BankAccount],
    eps: float = 0.01,
) -> dict:
    """Find the globally optimal allocation across N banks using exact residual-bank DP."""
    budget = round(float(budget), 2)
    n = len(banks)
    if n == 0 or budget <= 0:
        return {"total_gross": 0.0, "allocations": [0.0] * n}

    budget_k = int(round(budget * 100))
    bps = [critical_points(b, budget, eps=eps) for b in banks]
    # Precompute (kuruş_spend, amount, gross_interest) per bank
    bank_opts = [
        [(int(round(x * 100)), x, annual_gross_interest(banks[i], x)) for x in bps[i]]
        for i in range(n)
    ]

    best_total = -1.0
    best_alloc = [0.0] * n

    for res_idx in range(n):
        # DP over all banks except res_idx, mapping exact spend_k -> (best_yield, alloc_dict)
        dp: dict[int, tuple[float, tuple[float, ...]]] = {0: (0.0, ())}
        others = [i for i in range(n) if i != res_idx]

        for b_idx in others:
            next_dp: dict[int, tuple[float, tuple[float, ...]]] = {}
            opts = bank_opts[b_idx]
            for spent_k, (val, path) in dp.items():
                rem_k = budget_k - spent_k
                for opt_k, opt_x, opt_y in opts:
                    if opt_k > rem_k:
                        break
                    nk = spent_k + opt_k
                    nv = val + opt_y
                    prev = next_dp.get(nk)
                    if prev is None or nv > prev[0] + 1e-12:
                        next_dp[nk] = (nv, path + (opt_x,))
            dp = _prune_frontier(next_dp)

        res_bank = banks[res_idx]
        for spent_k, (val, path) in dp.items():
            rem_x = round((budget_k - spent_k) / 100.0, 2)
            total = val + annual_gross_interest(res_bank, rem_x)
            if total > best_total + 1e-12:
                best_total = total
                alloc = [0.0] * n
                for pos, b_idx in enumerate(others):
                    alloc[b_idx] = path[pos]
                alloc[res_idx] = rem_x
                best_alloc = alloc

    return {"total_gross": round(best_total, 6), "allocations": best_alloc}


def brute_force_integer_kurus(budget: float, banks: list[BankAccount], step_tl: float = 1.0) -> dict:
    """Reference exhaustive grid search (for 2-3 banks on small budgets) to verify exactness."""
    step_k = int(round(step_tl * 100))
    budget_k = int(round(budget * 100))
    n = len(banks)
    assert n in (2, 3), "Brute-force verifier supports 2 or 3 banks"

    best_total = -1.0
    best_alloc = [0.0] * n
    grid = list(range(0, budget_k + 1, step_k))
    if grid[-1] != budget_k:
        grid.append(budget_k)

    if n == 2:
        for k0 in grid:
            k1 = budget_k - k0
            x0, x1 = k0 / 100.0, k1 / 100.0
            tot = annual_gross_interest(banks[0], x0) + annual_gross_interest(banks[1], x1)
            if tot > best_total:
                best_total, best_alloc = tot, [x0, x1]
    else:
        for k0 in grid:
            for k1 in grid:
                if k0 + k1 > budget_k:
                    break
                k2 = budget_k - k0 - k1
                x0, x1, x2 = k0 / 100.0, k1 / 100.0, k2 / 100.0
                tot = (
                    annual_gross_interest(banks[0], x0)
                    + annual_gross_interest(banks[1], x1)
                    + annual_gross_interest(banks[2], x2)
                )
                if tot > best_total:
                    best_total, best_alloc = tot, [x0, x1, x2]
    return {"total_gross": round(best_total, 6), "allocations": best_alloc}
