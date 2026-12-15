# v0.19 — grok-preflight paper trading (AM, 15 Dec 2026)

*Research output, not advice. This repo is an alpha research lab, not a trading system.
Nothing here places orders.*

**Claim tier: none.** Paper P&L on GO buys is negative at every priced horizon.
The 24h cell is now **n=110** (median **−66.6%**); six marks are positive, 104 are not.
**Nothing here is evidence of alpha.** This file is the **AM** harvest for 15 Dec.
Cumulative tweak trials: **59** (55 through v0.18 PM + 4 new). Nothing is promoted.

## What was tested, and how

**Strategy.** `grok-preflight` is a 7-gate GO/NO-GO safety filter for Solana memecoins
(pass/fail only; any error counts as NO):

| # | Gate | Role |
|---|---|---|
| 1 | authority | mint/freeze authorities and dangerous extensions |
| 2 | sell sim | Jupiter buy→sell round-trip must route within loss cap (live **10%**) |
| 3 | liquidity | real quote-side pool depth, LP lock/burn, order size vs pool (live order ≤ **2%**) |
| 4 | holders | concentration after merging same-funder wallets (live top-10 **&lt; 30%**) |
| 5 | creator | creator history (absent → size ×0.5, not a hard NO) |
| 6 | chase / impact | price move since signal and buy impact (live chase ≤ **15%**, impact ≤ **3%**) |
| 7 | freshness | data age inside the freshness window |

**Paper harness.** Started 2026-12-12 around 23:00 GMT on Helius RPC. Signals from
DexScreener latest token profiles and RugCheck `new_tokens`, polled every ~2 minutes.
Paper size 0.1 SOL, halved for DLMM pools and again when creator history is missing
(every GO in this dump is **0.05 SOL**). Outcomes are Jupiter sell quotes at
+1h / +6h / +24h / +72h; no route counts as **dead**.

**This snapshot (AM).** Source of truth is `sources/paper-db-dump.sql.gz`
(uncompressed SHA-256
`bc109110b311ed95b3f6be398e6153adbbb8f1fcbd131cfc9c3a2b5866e8c80e`),
max `checks.ts` **2026-12-15 09:43:59 UTC**. Tables: **3249** `checks`, **3250**
`signals`, **12996** `outcomes`. Figures recomputed by `analyze_paper_dump.py`.

The bot report (`sources/paper-report-2026-12-15.txt`, ~09:15 GMT) says 3231 / 207 /
2831 / 193. **The dump is authoritative** (slightly newer). Overall `ok` counts by
horizon: 1h **1447**, 6h **1408**, 24h **972**, 72h **0** (task brief had 965 for 24h;
this dump has **972**).

### How pending / dead / no_position are handled

| Status | Meaning in this dump | Primary metrics | Sensitivity |
|---|---|---|---|
| `ok` | Jupiter sell quote returned a value | **Included**: `ret_pct = 100*(value_sol − size_sol)/size_sol` | — |
| `pending` | Horizon not yet priced | **Excluded** from n and returns | counted separately |
| `dead` | No sell route at the horizon | **Excluded** from primary cells; counted in `dead_count`; GO dead also counts as **passed-then-rugged** | optional cell treats as **−100%** / `−size_sol` |
| `no_position` | No paper position for that mint | **Excluded** | common on authority rejects |

Reject rows store a **0.1 SOL** counterfactual `size_sol`; GO rows are **0.05 SOL**.
Return **percentages** are comparable; variant PnL is standardised to 0.05 SOL notional.

## Funnel (recomputed)

| | v0.18 PM (21:42 UTC) | v0.19 AM (09:43 UTC) |
|---|---|---|
| Coins checked | **3029** | **3249** |
| GO | **171** | **208** |
| Rejected by a gate | **2671** | **2848** |
| Infra failures | **187** | **193** |
| GO rate of judged (`go/(go+reject)`) | **6.0%** | **6.8%** |
| New checks since PM | — | **220** (37 GO) |

### NO-GO by failing gate

| Gate | Rejects |
|---|---|
| 2_sell_sim | 1265 |
| 3_liquidity | 1046 |
| 1_authority | 398 |
| 4_holders | 74 |
| 6_chase_impact | 55 |
| 5_creator | 7 |
| 3_liquidity_recheck | 2 |
| 2_sell_sim_recheck | 1 |

### Infra failures by gate

| Gate | Infra |
|---|---|
| 3_liquidity | 98 |
| 1_authority | 62 |
| 4_holders | 31 |
| 3_liquidity_recheck | 1 |
| 1_authority_recheck | 1 |

Sell-sim still leads. Of 1265 sell-sim rejects, **1132** are `jupiter: NO_ROUTES_FOUND`
(**1128** RugCheck-new). DexScreener among checked: 171 GO / 209 reject / 43 infra;
RugCheck: 37 GO / 2639 reject / 150 infra. Infra is **5.9%** of checks.

## Outcome metrics (recomputed)

### Outcome row statuses by horizon (all mints)

| Horizon | ok | dead | no_position | pending |
|---|---|---|---|---|
| 1h | **1447** | **1168** | **548** | **86** |
| 6h | **1408** | **1158** | **548** | **135** |
| 24h | **972** | **805** | **548** | **924** |
| 72h | 0 | 0 | 548 | **2701** |

v0.18 PM `ok` counts were 1322 / 1016 / 348 / 0.

### GO — primary cells (`ok` only)

| Horizon | n | win rate | median % | mean % | worst % | best % | total PnL (SOL) | pending | dead |
|---|---|---|---|---|---|---|---|---|---|
| 1h | **204** | 13.7% | **−39.5** | −29.2 | −99.3 | +728.2 | **−2.9834** | 3 | **1** |
| 6h | **186** | 8.6% | **−59.1** | −46.5 | −99.3 | +474.5 | **−4.3202** | 22 | 0 |
| 24h | **110** | **5.5%** | **−66.6** | −53.5 | −99.6 | +415.9 | **−2.9425** | 97 | **1** |
| 72h | 0 | — | — | — | — | — | — | 208 | 0 |

#### Change vs v0.18 PM

| | v0.18 PM | v0.19 AM | Δ |
|---|---|---|---|
| GO 1h n / med / PnL | 164 / −42.1% / −2.6200 | **204 / −39.5% / −2.9834** | +40 / +2.6 pp / −0.36 SOL |
| GO 6h n / med / PnL | 125 / −56.9% / −3.0487 | **186 / −59.1% / −4.3202** | +61 / −2.2 pp / −1.27 SOL |
| GO 24h n / med / PnL | 55 / −65.5% / −1.5004 | **110 / −66.6% / −2.9425** | +55 / −1.1 pp / −1.44 SOL |
| Passed-then-rugged | 20 | **27** | +7 |
| Rejected-then-ran ≥2× | 33 | **37** | +4 |

Six of 110 GO 24h marks are positive (was 2 of 55). The median and total PnL stay
negative. Treating the one 1h `dead` as −100% moves the 1h cell to n=205.

Bot-style **longest elapsed `ok` horizon** per GO: **n=205**, win 8.3%,
median **−61.6%**, mean −45.2%, worst −99.6%, best +474.5%, total **−4.6368 SOL**
(1h×19, 6h×76, 24h×110).

#### Cohort slices (1h `ok`)

| Slice | n | win % | median % | total PnL (SOL) |
|---|---|---|---|---|
| Pre-PM (≤ 14 Dec 21:42 UTC), remeasured | **170** | 12.4 | **−42.1** | **−2.7620** |
| NEW since PM only | **34** | 20.6 | **−14.6** | **−0.2214** |
| Full AM dump | **204** | 13.7 | **−39.5** | **−2.9834** |

The evening 1h cell was n=164, median −42.1%, PnL −2.6200. Six of those pending
quotes have since printed; the same pre-PM book, remeasured, is almost unchanged in
median and a bit worse in SOL. The new checks are less bad on median (−14.6%) but
still a losing book. 6h NEW: n=15, median **−52.1%**, PnL **−0.1892 SOL**.
24h NEW: n=0 (all pending). The entire priced 24h GO cell is still the pre-PM cohort.

### Passed-then-rugged (GO then dead or ≤ −90% on an `ok` quote)

**27** mints (was 20 at PM). Includes one GO `dead` at 1h and one at 24h.

### Rejected-then-ran ≥2× (any `ok` horizon)

**37** mints (was 33). By failing gate: `3_liquidity` 21, `4_holders` 6,
`1_authority` 4, `6_chase_impact` 3, `2_sell_sim` 2, `5_creator` 1.
Liquidity sub-reasons among the 21: `lp_lock` 12, `pool_pair` 7, `order_pct_cap` **2**.
Depth near-misses remain rare among runners.

### Rejected coins — returns by failing gate (1h, `ok` only)

| Failing gate | checks | n (1h ok) | median % | win % | dead (1h) | no_position (1h) | pending (1h) |
|---|---|---|---|---|---|---|---|
| 1_authority | 398 | 4 | +100.6 | 100.0 | 3 | 391 | 0 |
| 2_sell_sim | 1265 | 76 | −99.7 | 6.6 | **1044** | 94 | 51 |
| 3_liquidity | 1046 | 906 | −3.6 | 5.1 | 111 | 0 | 29 |
| 4_holders | 74 | 69 | −64.3 | 14.5 | 5 | 0 | 0 |
| 6_chase_impact | 55 | 54 | −43.8 | 9.3 | 0 | 0 | 1 |
| 5_creator | 7 | 6 | −100.0 | 16.7 | 0 | 0 | 1 |
| 3_liquidity_recheck | 2 | 2 | −29.2 | 0.0 | 0 | 0 | 0 |

Liquidity sub-reasons (H1; 908 priced rows = 906 `3_liquidity` + 2 recheck):
order_pct_cap n=633 median −3.2%; pool_pair n=165 median −5.6%; lp_lock n=107 median **−99.9%**.

## Gate / threshold / exit variants

Out-of-sample for anything invented at or before the v0.18 PM harvest is **only**
checks with `ts` after 2026-12-14 21:42:10 UTC (**220** checks, **37** GO).
Re-scoring an old tweak on that window is not a new trial. The four morning ideas
are new trials. Their post-PM column is a temporal split of a first look, not a
later replication. Earlier ledger columns stay frozen in `results/TWEAKS.md`.

### Earlier promising tweaks on the post-PM window

Baseline NEW 1h: n=34, median **−14.6%**, PnL **−0.2214 SOL**.

| Variant | Post-PM n | Median % | Δ vs baseline | PnL (SOL) | Read |
|---|---|---|---|---|---|
| `max_order_pct_5` | 42 | **−13.7** | **+0.9** | −0.2664 | Δ barely held; book still loses; PnL worse than baseline |
| `max_order_pct_3` | 40 | −14.6 | 0.0 | −0.2612 | Flat |
| `holders_top10_20` | 13 | −2.9 | +11.7 | +0.0621 | Tiny n; PnL positive only because of n=13 |
| `max_order_pct_5_holders_20` | 21 | **−5.3** | **+9.3** | +0.0171 | Best partial=0 shape on this window; n=21 |
| `max_order_pct_5_impact_1` | 19 | −19.9 | **−5.3** | −0.1956 | **Failed** this holdout |
| `sell_sim_5_order_5` | 41 | −12.8 | +1.8 | −0.2289 | Small Δ |
| `max_impact_pct_1` | 11 | −42.4 | **−27.8** | −0.1506 | Failed again |
| `dexscreener_source_only` | 33 | −14.5 | +0.1 | −0.2060 | Essentially flat |

**Confidence on `max_order_pct_5`:** **low**, and weaker than every prior note.
Fourth calendar slice with a non-negative Δ median (v0.17 NEW, v0.18 AM post-PM,
v0.18 PM post-AM, this window Δ **+0.9**). The gap has shrunk to noise. Absolute
median −13.7%. Standardised PnL on this window is **more negative** than baseline.
One of **59** trials. **Not promoted.**

`max_order_pct_5_holders_20` keeps a positive Δ (n=21) and a tiny positive
standardised PnL (+0.017 SOL) on this window. Full-sample absolute median is still
**−16.5%** (n=127). **Not promoted** (small n, 59-trial budget, fees/slippage open).

`ignore_gate_3_liquidity` still shows a large positive Δ and remains a partial
promotion. Excluded by the promotion rule.

### 24h attention (full dump)

| Book | 24h n | win % | median % | total PnL (SOL, 0.05 notional for variants) |
|---|---|---|---|---|
| GO baseline | **110** | 5.5 | **−66.6** | **−2.9425** |
| `max_order_pct_5` | 155 | 7.1 | −43.7 | −3.1227 |
| `max_order_pct_5_holders_20` | 73 | 9.6 | −21.1 | −0.7378 |
| `exit_always_24h` (exit mark) | 205* | 8.3 | −61.6 | −4.6368 |

\*Exit rule uses longest available mark with 24h preference; see `exit_detail` in the
script. Holding to 24h does **not** beat the 1h baseline median.

### New AM ideas (4)

| Idea | Source | Full med / Δ (n) | Post-PM med / Δ (n) |
|---|---|---|---|
| `holders_near_miss_30_to_35` | INSIGHTS 15 Dec: one holders 2× runner at top-10 30.5% | −42.4 / **−2.9** (227, partial 23) | −14.6 / 0.0 (34) |
| `chase_near_miss_15_to_20` | INSIGHTS 15 Dec: chase runner at +15.8% vs 15% cap | −39.3 / +0.2 (205, partial 1) | −14.5 / +0.1 (35) |
| `rugcheck_source_only` | INSIGHTS: all GO ≤−90% were DexScreener | −43.0 / **−3.5** (36) | −30.8 / **−16.2** (1) |
| `exit_always_24h` | 24h cell now n=110 | −61.6 / **−22.1** (205) | −14.6 / 0.0 (34) |

None of the four new ideas beat baseline in a way that survives the promotion rule.
Near-miss promotions are partial or flat. RugCheck-only is a tiny losing book.
Exiting at 24h is worse than the 1h mark on the full dump.

Best partial=0 variant on the full morning dump remains
`max_order_pct_5_holders_20` (1h median **−16.5%**, Δ +23.0, n=127, PnL −0.6485 SOL).
That is a less-bad losing book. It is not an edge.

Full tables: `variants.csv`, `variants_oos.csv`, [`../TWEAKS.md`](../TWEAKS.md).

## Hypotheses

### H1 — liquidity gate, remeasured

| Book | 1h n | median % |
|---|---|---|
| GO | 204 | **−39.5** |
| Liquidity rejects with an `ok` quote | 908 | **−3.6** |
| … order_pct_cap | 633 | −3.2 |
| … lp_lock | 107 | **−99.9** |
| … pool_pair | 165 | −5.6 |

Same pattern as v0.18. lp_lock ≈ −100%. Not inversion evidence.
**Claim tier: none. Confidence: low.**

### H2 — random-entry null, remeasured

Full dump: GO median **−39.5%** vs null **−5.7%** (Δ **−33.8** pp),
beat rate **32.8%** (n=204), sign-flip p(GO better)=**1.0**.
Post-PM only (n=34): GO **−14.6%** vs null **−17.5%**, beat rate **58.8%**,
p=**0.19**. On the small NEW window GO is not significantly worse than random
priced peers — and not significantly better either. Full-sample adverse selection
still stands. Age/run-up arm still needs `pairCreatedAt`.
**Claim tier: none.**

### H5 — NG EIA announcement-day (free Yahoo + EIA calendar)

First free-data commodity test this cycle. Pre-registered: close-to-close NG=F on
EIA storage-report sessions vs other days; OOS from 2020-01-01. Data: Yahoo chart
API `NG=F`; Thursday report calendar with a pre-specified holiday-shift list.
Fee line is an assumption: 10 bps round trip on the continuous series.

| Window | Ann n | Ann mean % | Other mean % | Spread pp | NW t (ann) |
|---|---|---|---|---|---|
| OOS 2020+ | 363 | **−0.128** | +0.225 | **−0.353** | −0.51 |
| OOS net (10 bp) | 363 | **−0.228** | — | — | — |

Announcement days **underperform** other days out of sample. Share of cumulative
return on announcement days over the full 2015+ sample is **negative**. Yahoo
continuous-roll contamination remains open. **Not a replication. Claim tier: none.
Confidence: low.** Not counted in the 59 memecoin tweak trials.
Script: `h5_ng_eia.py`. Series: `h5_events.csv`.

### H8 — pump.fun suffix (remeasured)

Full GO 1h: suffix **−40.2%** (n=159) vs other **−30.8%** (n=45). Still not a clean
separator. **Claim tier: none.**

### H10 — BTC funding (unchanged record)

Previous harvest's Binance public-data test stands (`h10_results.json`). Low-decile
net of 20 bp is not an edge; high-decile gross is larger. **Claim tier: none.**

### Still queued

H3, H4, H6, H7, H9, H11, H12, H13, H14. Blockers unchanged: no free licence-clean
EUA futures, no early-transaction graph, Yahoo continuous rolls that contaminate
commodity skew/TOM, SolRPDS needing PIT gate reconstruction, DefiLlama unlock panel
not started this morning.

## External historical backtest

`sources/backtest-2026-12-15-RESULTS.md`: `pumpfun_graduates__last7d`. GO 24h
median **−95.9%** (n=21) vs all **−96.1%** (n=26). Sell-sim and holders unavailable
point-in-time.

## Status (honest)

- The book lost more SOL as it grew (1h PnL −2.62 → **−2.98**; 6h −3.05 → **−4.32**;
  24h −1.50 → **−2.94**). 1h median edged less negative (−42.1% → **−39.5%**); 6h and
  24h medians moved slightly more negative.
- 24h GO n doubled to 110; six positives do not move the median off −66.6%.
- `max_order_pct_5` Δ median on the post-PM window is **+0.9** — held by a hair,
  PnL worse than baseline. **Low confidence. Not a change to the live limits.**
- `max_order_pct_5_impact_1` **failed** this holdout (Δ −5.3).
- Four new AM ideas: none adopted.
- H5 (NG EIA) fails OOS: announcement days are worse than other days.
- H2 full-sample still says GO loses to random priced peers; the 37-GO NEW window
  is too small to overturn that.
- Fees beyond the sell-sim cap, priority fees, slippage, and unreliable memecoin
  Jupiter quotes remain open. Package code unchanged at **alphalab 0.15.1**.
- Reproduce: `python3 analyze_paper_dump.py` in this directory.
  H5: `python3 h5_ng_eia.py`.

## Caveats (open)

- Gate 5 still has no creator-history source. Every GO is size-halved.
- Infra (193) must stay out of gate reject stats.
- Memecoin prices and Jupiter quotes are a poor execution model.
- Fifty-nine overlapping trials on one paper book will manufacture a flattering Δ.
- Next harvest: 72h quotes; whether `max_order_pct_5`'s Δ stays non-negative on a
  later window once this morning's Δ has shrunk to +0.9. Not before.
