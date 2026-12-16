# 151 Trading Strategies: first evaluation (2026-12-16)

Source: Kakushadze & Serur (2018), *151 Trading Strategies*, SSRN 3247865. Every one of the
175 numbered entries has a verdict in `docs/research/08-151-trading-strategies-fit.md`.

## Equity hypotheses, CN CSI 300, discovery window 2012-2020

Pre-registered (sign and rationale written down first) in `factors/hypotheses.py`, then run
through the lab's own discovery gates and evaluation (`scripts/screen_paper151.py`). Weekly
non-overlapping rank IC; the pass bar is t >= 3 with the predicted sign. Raw output:
`cn_csi300_screen.json`. All 7 are logged to the run Ledger (stage `paper151-hypothesis`).

| § | Hypothesis | Predicted sign | Rank IC (signed) | t | L/S Sharpe | Later IC | Verdict |
|---|---|---|---|---|---|---|---|
| 3.11 | ma_single_50 | + | -0.034 | -3.35 | -0.41 | -0.025 | reject: **wrong sign** |
| 3.12 | ma_cross_10_50 | + | -0.026 | -2.69 | -0.38 | -0.029 | reject: **wrong sign** |
| 3.13 | ma_three_5_20_60 | + | - | - | - | - | reject: only 3 distinct values per day, nothing to rank |
| 3.14 | pivot_gap | - | 0.024 | 2.48 | 0.35 | -0.002 | reject: t < 3, fades later |
| 3.15 | channel_pos_20 | - | 0.013 | 0.87 | -0.51 | -0.001 | reject |
| 4.3 | rsq_trend_60 | + | -0.009 | -0.97 | 0.03 | -0.026 | reject: wrong sign |
| 4.4 | ibs | - | 0.016 | 1.07 | 0.07 | -0.004 | reject |

**Reading:** none pass. The trend family has the *wrong sign* in A-shares: medium-term
moving-average trends reverse there, which matches the known weakness of momentum in China.
Support/resistance reversal is the closest (right sign, t = 2.48), but its later-period IC is
about zero. These are reject verdicts on one market and one window, not on the ideas everywhere.
The US and UK universes need their data downloaded first.

## Betfair signals, synthetic races only

Ten signals translated into `rabbitfish_quant.features.signals` and combined in one conditional
logit (151TS 3.20 alpha combos), plus a KNN estimator (3.17). Validation log-loss gain per race
on 300 synthetic races:

| Feature set | Estimator | Fair market (no edge) | Planted edge |
|---|---|---|---|
| v1 basic | logit | +0.006 | +0.031 |
| v1 basic | knn | +0.011 | +0.016 |
| paper151 basic | logit | +0.005 | +0.041 |
| paper151 basic | knn | +0.009 | +0.038 |
| paper151 ladder | logit | +0.002 | +0.043 |
| paper151 ladder | knn | -0.000 | +0.030 |

**Reading:** the combined model finds a real edge best (+0.041). Noise variants still look
positive on a small validation set when the market is fair: the fair-market column should be 0.
That is why every variant is counted, the test period is used once, and Deflated Sharpe
decides the claim tier. A fair-market card stays `research-aid` (`tests/test_betfair.py`).
Real verdicts need the 12 months of free Basic data (about 70k races).
