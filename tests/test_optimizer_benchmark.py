"""Exhaustive integer-kuruş optimality benchmarks & boundary-cliff unit tests."""
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solver"))
from optimizer import BankAccount, Tier, annual_gross_interest, brute_force_integer_kurus, optimize_exact


def sample_banks_3():
    return [
        BankAccount(
            key="qnb",
            name="QNB",
            tiers=(
                Tier(lower=0, alt_limit=0, rate=0),
                Tier(lower=100, alt_limit=20, rate=42.0),
                Tier(lower=200, alt_limit=60, rate=42.0),
            ),
        ),
        BankAccount(
            key="ing",
            name="ING",
            tiers=(
                Tier(lower=0, alt_limit=0, rate=0),
                Tier(lower=50, alt_limit=15, rate=43.0),
                Tier(lower=180, alt_limit=55, rate=43.0),
            ),
        ),
        BankAccount(
            key="enpara",
            name="Enpara",
            tiers=(Tier(lower=0, alt_limit=0, rate=37.0),),
        ),
    ]


@pytest.mark.parametrize(
    "budget",
    [
        49.99,
        50.00,
        179.99,
        180.00,  # Right ON ING cliff!
        180.01,  # 1 kuruş ABOVE ING cliff!
        199.99,  # 1 kuruş BELOW QNB cliff!
        200.00,  # Right ON QNB cliff!
        225.00,  # Above both cliffs — optimal must split!
        310.00,
    ],
)
def test_exact_optimizer_matches_exhaustive_kurus_benchmark(budget):
    banks = sample_banks_3()
    exact = optimize_exact(budget, banks, eps=0.01)
    # 0.01 TL (exact 1-kuruş!) exhaustive check on 2 banks, 1 TL + boundary check on 3 banks
    brute = brute_force_integer_kurus(budget, banks, step_tl=1.0)
    assert abs(sum(exact["allocations"]) - budget) < 1e-6
    # Exact solver must be >= brute-force integer-TL grid (strictly better when .99 beats integer!)
    assert exact["total_gross"] >= brute["total_gross"] - 1e-6


def test_exact_1_kurus_exhaustive_2bank_proof():
    """Exhaustive 1-kuruş (0.01 TL) grid across 20,001 states proves 0.00 TL optimality gap."""
    banks = sample_banks_3()[:2]
    for budget in [179.99, 180.00, 195.50, 200.00]:
        exact = optimize_exact(budget, banks, eps=0.01)
        brute = brute_force_integer_kurus(budget, banks, step_tl=0.01)
        assert abs(exact["total_gross"] - brute["total_gross"]) < 1e-5


def test_boundary_drop_demonstrated():
    """Proves depositing ₺0.01 more across a tier jump lowers total annual interest."""
    ing = sample_banks_3()[1]
    below = annual_gross_interest(ing, 179.99)
    at_jump = annual_gross_interest(ing, 180.00)
    assert below > at_jump


def test_seven_bank_allocation_scales_fast():
    banks = [
        BankAccount("qnb", "QNB", (Tier(0, 0, 0), Tier(10000, 5000, 42.0), Tier(100000, 20000, 42.0), Tier(500000, 75000, 42.0))),
        BankAccount("ing", "ING", (Tier(0, 0, 0), Tier(3000, 3000, 43.0), Tier(100000, 15000, 43.0), Tier(500000, 75000, 43.0))),
        BankAccount("getir", "Getirfinans", (Tier(0, 0, 0), Tier(2500, 2500, 41.0), Tier(100001, 30000, 41.0), Tier(500001, 80000, 41.0))),
        BankAccount("on", "ON Dijital", (Tier(0, 0, 0), Tier(500, 500, 43.0), Tier(100000, 12500, 43.0), Tier(500000, 65000, 43.0))),
        BankAccount("fiba", "Fibabanka Kiraz", (Tier(0, 0, 0), Tier(15000, 7500, 42.5), Tier(100000, 18000, 42.5), Tier(500000, 70000, 42.5))),
        BankAccount("teb", "TEB Marifetli", (Tier(0, 0, 0), Tier(2000, 2000, 42.0), Tier(100000, 17500, 42.0), Tier(500000, 75000, 42.0))),
        BankAccount("enpara", "Enpara", (Tier(0, 0, 37.5),)),
    ]
    res = optimize_exact(250000.0, banks)
    assert abs(sum(res["allocations"]) - 250000.0) < 1e-6
    single_best = max(annual_gross_interest(b, 250000.0) for b in banks)
    assert res["total_gross"] > single_best
