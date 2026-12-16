# v0.20 — grok-preflight paper trading (PM, 16 Dec 2026)

> **Note:** This file is the **PM** harvest updating the same-day AM folder in place
> (no new version directory). Morning figures remain in `JOURNAL.md` (AM entry),
> `sources/RESULTS-am.md`, `sources/summary-am.json`, and
> `sources/paper-db-dump-am.sql.gz`.

*Research output, not advice. This repo is an alpha research lab, not a trading system.
Nothing here places orders.*

**Claim tier: none.** Paper P&L on GO buys is negative at every priced horizon,
including a thicker **72h** GO cell (n=61, win **0%**, median
**-76.4%**). **Nothing here is evidence of alpha.** This file
is the **evening / PM** harvest for 16 Dec. Cumulative tweak trials: **71**
(67 through AM + 4 new). AM report and `TWEAKS.md` both had 67 — no discrepancy.
Nothing is promoted.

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
Paper size 0.1 SOL, halved for DLMM pools and again when creator history is missing.
Outcomes are Jupiter sell quotes at +1h / +6h / +24h / +72h; no route counts as **dead**.

**This snapshot (PM).** Source of truth is `sources/paper-db-dump.sql.gz`
(uncompressed SHA-256
`6d0026500736b71f374046cb288352c17f829963d196479d5bebee4d48d9ee10`),
max `checks.ts` **2026-12-16T21:43:17.513350+00:00**.
AM dump kept at `sources/paper-db-dump-am.sql.gz`. Figures recomputed by
`analyze_paper_dump.py`.

The bot report (`sources/paper-report-2026-12-16.txt`) is still the AM 09:15 report
(4279 / 304 / 3660 / 315). **The dump is authoritative**
(4712 / 342 / 4003 / 367).
Task brief checks 4711 and 72h `ok` 400 are **4712** and
**412** here.

### How pending / dead / no_position are handled

| Status | Meaning in this dump | Primary metrics | Sensitivity |
|---|---|---|---|
| `ok` | Jupiter sell quote returned a value | **Included**: `ret_pct = 100*(value_sol − size_sol)/size_sol` | — |
| `pending` | Horizon not yet priced | **Excluded** from n and returns | counted separately |
| `dead` | No sell route at the horizon | **Excluded** from primary cells; counted in `dead_count`; GO dead also counts as **passed-then-rugged** | optional cell treats as **−100%** / `−size_sol` |
| `no_position` | No paper position for that mint | **Excluded** | common on authority rejects |

Reject rows store a **0.1 SOL** counterfactual `size_sol`; GO rows are mostly **0.05 SOL**.
Return **percentages** are comparable; variant PnL is standardised to 0.05 SOL notional.

## Funnel (recomputed)

| | AM (~09:35 UTC) | PM (~21:43 UTC) |
|---|---|---|
| Coins checked | **4329** | **4712** |
| GO | **305** | **342** |
| Rejected by a gate | **3700** | **4003** |
| Infra failures | **324** | **367** |
| GO rate of judged (`go/(go+reject)`) | **7.6%** | **7.9%** |
| New checks since AM | — | **383** (37 GO) |

### NO-GO by failing gate

| Gate | Rejects |
|---|---|
| 2_sell_sim | 1718 |
| 3_liquidity | 1488 |
| 1_authority | 602 |
| 4_holders | 116 |
| 6_chase_impact | 67 |
| 5_creator | 8 |
| 3_liquidity_recheck | 3 |
| 2_sell_sim_recheck | 1 |

### Infra failures by gate

| Gate | Infra |
|---|---|
| 3_liquidity | 202 |
| 1_authority | 111 |
| 4_holders | 50 |
| 1_authority_recheck | 3 |
| 3_liquidity_recheck | 1 |

Sell-sim still leads. Of sell-sim rejects, **1538** are `jupiter: NO_ROUTES_FOUND`
(**1533** RugCheck-new). DexScreener among checked:
284 GO / 347 reject / 64 infra;
RugCheck: 58 GO / 3656 reject / 303 infra. Infra is
**7.8%** of checks and stays out
of the gate-reject rates.

## Outcome metrics (recomputed)

### Outcome row statuses by horizon (all mints)

| Horizon | ok | dead | no_position | pending |
|---|---|---|---|---|
| 1h | **2201** | **1646** | **831** | **34** |
| 6h | **2057** | **1583** | **831** | **241** |
| 24h | **1763** | **1425** | **831** | **693** |
| 72h | **412** | **288** | **831** | **3181** |

AM `ok` counts were 1992 / 1846 / 1474 / 150.
PM−AM Δ `ok`: +209 / +211 /
+289 / +262.

### GO — primary cells (`ok` only)

| Horizon | n | win rate | median % | mean % | worst % | best % | total PnL (SOL) | pending | dead |
|---|---|---|---|---|---|---|---|---|---|
| 1h | **336** | 17.0% | **-37.7** | -24.4 | -99.3 | +728.2 | **-4.103568** | 5 | **1** |
| 6h | **312** | 9.0% | **-49.6** | -33.3 | -99.3 | +2342.8 | **-5.188025** | 30 | 0 |
| 24h | **255** | **6.7%** | **-67.0** | -53.1 | -99.6 | +415.9 | **-6.764905** | 86 | **1** |
| 72h | **61** | **0.0%** | **-76.4** | -66.5 | -97.5 | -12.4 | **-2.028323** | 280 | **1** |

#### Change vs AM

| | AM | PM | Δ |
|---|---|---|---|
| GO 1h n / med / PnL | 301 / -38.2% / -3.790142 | **336 / -37.7% / -4.103568** | +35 / +0.5 pp / -0.3134 SOL |
| GO 6h n / med / PnL | 283 / -49.0% / -5.632236 | **312 / -49.6% / -5.188025** | +29 / -0.6 pp / +0.4442 SOL |
| GO 24h n / med / PnL | 207 / -65.5% / -5.277087 | **255 / -67.0% / -6.764905** | +48 / -1.5 pp / -1.4878 SOL |
| GO 72h n / med / PnL | 27 / -67.6% / -0.862877 | **61 / -76.4% / -2.028323** | +34 / -8.8 pp / -1.1654 SOL |
| Passed-then-rugged | 41 | **48** | +7 |
| Rejected-then-ran ≥2× | 47 | **50** | +3 |

#### 72h reliability

GO 72h n grew 27 → **61**. Win rate remains **0%**;
median worsened -67.6% → **-76.4%**. Best is
still -12.4%. Sample is larger but still small, right-censored
(280 GO still pending 72h), and Jupiter memecoin quotes
remain unreliable. Descriptive confirmation only — **not** a return claim.

Bot-style **longest elapsed `ok` horizon** per GO: **n=337**, win
9.5%, median **-61.9%**, mean
-38.6%, worst -99.6%, best +2342.8%,
total **-6.517025 SOL**
(1h×25, 6h×57,
24h×194, 72h×61).

#### Cohort slices (1h `ok`)

| Slice | n | win % | median % | total PnL (SOL) |
|---|---|---|---|---|
| Pre-AM (≤ 16 Dec 09:35 UTC), remeasured | **304** | 14.5 | **-38.9** | **-3.908202** |
| NEW since AM only | **32** | 40.6 | **-16.5** | **-0.195365** |
| Full PM dump | **336** | 17.0 | **-37.7** | **-4.103568** |

6h NEW: n=7. 24h/72h NEW: n=0.

### Passed-then-rugged (GO then dead or ≤ −90% on an `ok` quote)

**48** mints (was 41 at AM).

### Rejected-then-ran ≥2× (any `ok` horizon)

**50** mints (was 47).
By failing gate: `3_liquidity` 29, `4_holders` 9, `1_authority` 5, `2_sell_sim` 3, `6_chase_impact` 3, `5_creator` 1.
Liquidity sub-reasons among the 29: `lp_lock` **17**,
`pool_pair` **9**, `order_pct_cap` **3**.

### Rejected coins — returns by failing gate (1h, `ok` only)

See `reject_outcomes` in `summary.json` / H1 in `hypotheses.json`. Liquidity priced
median **-3.6%** (n=1318) vs GO
**-37.7%**. Sub-reasons: order_pct_cap
-3.2% (n=927);
pool_pair -5.5% (n=216);
lp_lock **-99.9%** (n=171).

## Gate / threshold / exit variants

Out-of-sample for anything invented at or before the v0.20 AM harvest is **only**
checks with `ts` after 2026-12-16 09:35:44 UTC (**383**
checks, **37** GO). Re-scoring an old tweak on
that window is not a new trial. The four evening ideas are new trials; their
post-AM column is a temporal split of a first look, not a later replication.
Earlier ledger columns stay frozen in [`../TWEAKS.md`](../TWEAKS.md).

### Earlier promising tweaks on the post-AM window

Baseline NEW 1h: n=32, median
**-16.5%**, PnL
**-0.185426 SOL** (0.05 notional).

| Variant | Post-AM n | Median % | Δ vs baseline | Read |
|---|---|---|---|---|
| `max_order_pct_5` | 44 | **-16.1** | **+0.4** | Δ held (barely); book still loses |
| `max_order_pct_5_holders_20` | 22 | **-16.1** | **+0.4** | Held Δ; tiny n |
| `sell_sim_5_order_5` | 40 | **-12.2** | **+4.3** | Held |
| `sell_sim_5_order_5_holders_20` | 21 | **-14.8** | **+1.7** | Held; tiny n |
| `max_order_pct_4` | 40 | **-18.5** | **-2.0** | **Failed** (had held on AM post-PM) |
| `max_order_pct_5_holders_25` | 35 | **-17.3** | **-0.8** | **Failed** |
| `max_order_pct_5_impact_1` | 27 | **-18.0** | **-1.5** | **Failed** |
| `holders_near_miss_30_to_31` | 32 | **-16.5** | **+0.0** | Flat; partial; not promotable |
| `holders_top10_20` | 10 | **-17.7** | **-1.2** | Failed; tiny n |

**Confidence on `max_order_pct_5`:** **low**. Δ **+0.4**
is barely non-negative after this morning's +10.8; absolute median still negative;
I = **71**. Flip-flop on `max_order_pct_4` / `max_order_pct_5_holders_25` is the
multiple-testing tax. **Not promoted.** Soft post-AM baseline
(−16.5%) again flatters Δs.

### New PM ideas (4)

| Idea | Source | Full med / Δ (n) | Post-AM med / Δ (n) |
|---|---|---|---|
| `max_order_pct_6` | order-5 OOS hold, ladder mid | -21.5 / +16.2 (466) | -13.9 / +2.6 (46) |
| `max_order_pct_5_impact_1_holders_25` | combine held families | -17.3 / +20.4 (197) | -19.0 / -2.5 (21) |
| `exit_tp10_sl40_else_72h` | thick 72h + tp10/sl40 | -47.9 / -10.2 (336) | -27.3 / -10.8 (32) |
| `dex_only_order_5_holders_25` | dex-only held + holders 25 | -12.8 / +24.9 (236) | -6.2 / +10.3 (25) |

None adopted. Best partial=0 full-sample is `dex_only_order_5_holders_25`
(still a losing book). The impact+holders combo already failed Δ on first-look
post-AM.

Full tables: `variants.csv`, `variants_oos.csv`, [`../TWEAKS.md`](../TWEAKS.md).

## Hypotheses

### H1 — liquidity gate, remeasured

| Book | 1h n | median % |
|---|---|---|
| GO | 336 | **-37.7** |
| Liquidity rejects with an `ok` quote | 1318 | **-3.6** |
| … order_pct_cap | 927 | -3.2 |
| … lp_lock | 171 | **-99.9** |
| … pool_pair | 216 | -5.5 |

Same pattern. lp_lock ≈ −100%. Not inversion evidence.
**Claim tier: none. Confidence: low.**

### H2 — random-entry null, remeasured

Full dump: GO median **-38.0%** vs null **-5.2%**
(Δ **-32.7** pp), beat rate **31.7%**
(n=334), sign-flip p(GO better)=**1.0**.
Post-AM only: see `post_v020_am_slice` in `hypotheses.json`. GO picks still do
worse than random same-feed peers. **Claim tier: none.**

### H5 / H10 / H12 / H13 — prior records

Unchanged (`h5_results.json`, `h10_results.json`, `h12_results.json`,
`h13_results.json`). All failed or did not clear their bars.
**Claim tier: none.** Not counted in the 71 memecoin tweak trials.

### H8 — pump.fun suffix (remeasured)

Full GO 1h: suffix **-39.0%**
(n=261) vs other **-28.7%**
(n=75). Still not a clean separator.
**Claim tier: none.**

### H9 — CFTC hedging-pressure long-short (NEW tested this evening)

Free CFTC disaggregated futures-only COT (SODA `72hh-3qpy`) + Yahoo continuous
futures panel (11 names, pre-specified). Signal: Producer/Merchant
(short−long)/OI; long top tercile / short bottom; hold to next weekly report;
+3 calendar-day publication lag; IS before 2015; OOS from 2015-01-01; 10 bp RT
fee approximation on flips. Script: `h9_hedging_pressure.py`. Series: `h9_results.json`.

| Window | n days | mean daily % | ann % gross | NW t | net of fee (approx) |
|---|---|---|---|---|---|
| IS | 2150 | 0.0532 | 13.39 | 1.323 | 2.94 |
| OOS | 3006 | **-0.0137** | **-3.45** | -0.32 | -13.92 |

OOS L/S fails vs flat (and vs EW long-only OOS mean
0.0308%/day). Yahoo roll artefacts
and carry overlap unresolved. **Not a claim. Claim tier: none. Confidence: low.**
Not counted in the 71 paper-gate trials.

### Still queued

H3, H4, H6, H7, H11, H14. Blockers unchanged: no free licence-clean EUA futures,
no early-transaction graph, Yahoo continuous rolls that contaminate commodity skew,
SolRPDS needing PIT gate reconstruction.

## External historical backtest (attached)

`sources/backtest-2026-12-16-RESULTS.md`: `pumpfun_graduates__last7d`. GO 24h
median **−95.8%** (n=18). Two gates unavailable point-in-time. DSR 0.0. Context
only — not this paper.db.

## Costs, slippage, look-ahead, multiple testing

- Sell-sim loss cap is not a full fee/slippage model; priority fees ignored.
- Jupiter quotes on thin memecoins are unreliable marks.
- Variant replay uses recorded `gates_json` metrics — no look-ahead into later
  outcomes for gate decisions, but exit rules that pick among horizons use
  realised marks (declared).
- Cumulative distinct paper-gate trials **I = 71**; √(2 log 71) ≈ 2.92.
- Deflated Sharpe: none of the GO book or tweaks clear DSR ≥ 0.95.

## Claim

**None.** Descriptive funnel and negative paper P&L only.

## Repro

```bash
cd results/v0.20-2026-12-16
python3 analyze_paper_dump.py
python3 h9_hedging_pressure.py   # optional; results already committed
```
