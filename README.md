# Turkish Tiered Deposit Optimizer (`Kademeli Faiz Hesaplayıcı`)

**Live Interactive Calculator:** [https://atacankck.github.io/tiered-deposit-optimizer/](https://atacankck.github.io/tiered-deposit-optimizer/)

An interactive fintech calculator and verified Python optimization engine solving the **non-convex capital allocation problem** in Turkish tiered savings accounts (*kademeli faiz / vadesiz alt limit*).

---

## Why This Problem Is Mathematically Interesting

In Turkish flexible daily deposit accounts (ING Turuncu, ON Dijital, QNB Kazandıran Günlük, Fibabanka Kiraz, Getirfinans, TEB Marifetli), each balance bracket imposes a **zero-interest cash floor ("vadesiz alt limit")** that jumps up discontinuously at tier boundaries. Consequently, total annual interest $f_i(x_i)$ is **non-monotonic**: depositing ₺0.01 more across a tier boundary can actually *reduce* total interest earned.

Because $f_i(x_i)$ is affine on every open interval between its critical points $\{0, L_{i,k} - 0.01, L_{i,k}, a_{i,k}\}$, a global optimum across $N$ banks always exists where **at most one residual bank** sits in the interior of a bracket while every other bank sits at a critical point. Both `docs/index.html` and `solver/optimizer.py` solve this via **exact residual-bank dynamic programming**—and `tests/test_optimizer_benchmark.py` verifies `0.00 TL` optimality gap against exhaustive 1-kuruş brute-force search right below, at, and above cliff thresholds.

---

## Features

- **7 Turkish Bank Profiles (Fully Editable):** ING Turuncu, ON Dijital (Burgan), QNB Kazandıran Günlük, Fibabanka Kiraz, Getirfinans, TEB Marifetli, and zero-floor Enpara Vadeli (32-day benchmark contrast).
- **Rich Yield & Tax Analytics:** Configurable withholding tax (*Stopaj*, default `17.5%`), custom horizon (`1–365` days), Simple vs. Daily Compounding (*Bileşik Getiri*), total idle floor drag (₺ and %), exact gain vs. single best bank, and automatic **Cliff-Edge Alerts** whenever parking at `threshold - ₺0.01` saves yield.
- **Custom SVG Staircase Plots:** Square-root-scaled effective yield curves per bank marking the optimal allocation point.
- **Bilingual EN / TR Interface** and **Zero-Backend GitHub Pages** deployment (`docs/index.html`).

---

## Run Tests & Preview Locally

```bash
# 1. Run exact 1-kuruş brute-force optimality benchmark & cliff tests
pytest -v

# 2. Preview the web app locally
python -m http.server 8001 -d docs
# Open http://localhost:8001
```

> **Disclaimer:** Default interest rates and floor tables are illustrative user-editable late-2026 sample schedules. Always verify current rates, welcome periods, and withholding tax rules directly with each bank. Not financial advice.
