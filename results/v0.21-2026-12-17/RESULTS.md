# v0.21 — grok-preflight paper trading (AM, 17 Dec 2026)

> **Note:** This file is the **AM** harvest for 17 Dec. The evening run will
> update this same folder in place (no new version directory). Morning figures
> stay in `JOURNAL.md` (AM entry) when PM lands.

*Research output, not advice. This repo is an alpha research lab, not a trading system.
Nothing here places orders.*

**Claim tier: none.** Paper P&L on GO buys is negative at every priced horizon.
GO 72h now shows a **1.9%** win rate (n=107) after a 0% streak at v0.20 — still a
losing median (**−74.0%**). **Nothing here is evidence of alpha.** Cumulative
tweak trials: **75** (71 through v0.20 PM + 4 new). Nothing is promoted.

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

**This snapshot (AM).** Source of truth is `sources/paper-db-dump.sql.gz`
(uncompressed SHA-256
`fee16bb2cc68a279d7bc53330a278b30c835670fa413b9d1d1657cd44c7eef8f`),
max `checks.ts` **2026-12-17T09:18:28.577471+00:00**.
Figures recomputed by `analyze_paper_dump.py`.

The bot report (`sources/paper-report-2026-12-17.txt`) is the 09:12 GMT report
(4907 / 362 / 4162 / 383). **The dump is authoritative**
(4918 / 362 / 4173 / 383).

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

| | v0.20 PM (~21:43 UTC 16 Dec) | v0.21 AM (~09:18 UTC 17 Dec) | Δ |
|---|---|---|---|
| Coins checked | **4712** | **4918** | +206 |
| GO | **342** | **362** | +20 |
| Rejected by a gate | **4003** | **4173** | +170 |
| Infra failures | **367** | **383** | +16 |
| GO rate of judged (`go/(go+reject)`) | **7.9%** | **8.0%** | +0.1 pp |

### NO-GO by failing gate

| Gate | Rejects |
|---|---|
| 2_sell_sim | 1799 |
| 3_liquidity | 1539 |
| 1_authority | 627 |
| 4_holders | 128 |
| 6_chase_impact | 68 |
| 5_creator | 8 |
| 3_liquidity_recheck | 3 |
| 2_sell_sim_recheck | 1 |

### Infra failures by gate

| Gate | Infra |
|---|---|
| 3_liquidity | 208 |
| 1_authority | 118 |
| 4_holders | 52 |
| 1_authority_recheck | 4 |
| 3_liquidity_recheck | 1 |

DexScreener among checked: 301 GO / 372 reject / 69 infra;
RugCheck: 61 GO / 3801 reject / 314 infra. Infra is
**7.8%** of checks and stays out of the gate-reject rates.

## Outcome metrics (recomputed)

### Outcome row statuses by horizon (all mints)

| Horizon | ok | dead | no_position | pending | other |
|---|---|---|---|---|---|
| 1h | **2291** | **1685** | **870** | **71** | error 1 |
| 6h | **2236** | **1671** | **870** | **141** | — |
| 24h | **1992** | **1566** | **870** | **490** | — |
| 72h | **959** | **800** | **870** | **2289** | — |

v0.20 PM `ok` counts were 2201 / 2057 / 1763 / 412.
AM−PM Δ `ok`: +90 / +179 / +229 / +547.

### GO — primary cells (`ok` only)

| Horizon | n | win rate | median % | mean % | worst % | best % | total PnL (SOL) | pending | dead |
|---|---|---|---|---|---|---|---|---|---|
| 1h | **359** | 17.5% | **-37.5** | -25.0 | -99.3 | +728.2 | **-4.486575** | 2 | **1** |
| 6h | **345** | 9.6% | **-50.2** | -34.6 | -99.4 | +2342.8 | **-5.964538** | 17 | 0 |
| 24h | **304** | **8.6%** | **-65.2** | -44.3 | -99.6 | +1033.5 | **-6.708922** | 57 | **1** |
| 72h | **107** | **1.9%** | **-74.0** | -62.0 | -99.8 | +291.5 | **-3.316320** | 254 | **1** |

#### Change vs v0.20 PM

| | v0.20 PM | v0.21 AM | Δ |
|---|---|---|---|
| GO 1h n / med / PnL | 336 / -37.7% / -4.103568 | **359 / -37.5% / -4.486575** | +23 / +0.2 pp / -0.3830 SOL |
| GO 6h n / med / PnL | 312 / -49.6% / -5.188025 | **345 / -50.2% / -5.964538** | +33 / -0.6 pp / -0.7765 SOL |
| GO 24h n / med / PnL | 255 / -67.0% / -6.764905 | **304 / -65.2% / -6.708922** | +49 / +1.8 pp / +0.0560 SOL |
| GO 72h n / med / PnL | 61 / -76.4% / -2.028323 | **107 / -74.0% / -3.316320** | +46 / +2.4 pp / -1.2880 SOL |
| Passed-then-rugged | 48 | **57** | +9 |
| Rejected-then-ran ≥2× | 50 | **55** | +5 |

#### 72h reliability

GO 72h n grew 61 → **107**. Win rate moved 0% → **1.9%**;
median improved slightly −76.4% → **−74.0%**. Best is now
+291.5% (was −12.4%). Sample is larger but still right-censored
(254 GO still pending 72h), and Jupiter memecoin quotes
remain unreliable. Descriptive only — **not** a return claim.

Bot-style **longest elapsed `ok` horizon** per GO: **n=360**, win
9.2%, median **-65.2%**, total **-8.262613 SOL**
(aligns with bot report −8.289 SOL / −65.4% median).

#### Cohort slices (1h `ok`)

| Slice | n | win % | median % | total PnL (SOL) |
|---|---|---|---|---|
| Pre-PM (≤ 16 Dec 21:43 UTC), remeasured | **341** | 17.3 | **-37.5** | **-4.160388** |
| NEW since PM only | **18** | 22.2 | **-36.0** | **-0.326187** |
| Full AM dump | **359** | 17.5 | **-37.5** | **-4.486575** |

### Passed-then-rugged (GO then dead or ≤ −90% on an `ok` quote)

**57** mints (was 48 at v0.20 PM).

### Rejected-then-ran ≥2× (any `ok` horizon)

**55** mints (was 50).
By failing gate: `3_liquidity` 33, `4_holders` 10, `1_authority` 5, `2_sell_sim` 3, `6_chase_impact` 3, `5_creator` 1.
Liquidity sub-reasons among the 33: `lp_lock` **18**,
`pool_pair` **12**, `order_pct_cap` **3**.

### Rejected coins — returns by failing gate (1h, `ok` only)

See `reject_outcomes` in `summary.json` / H1 in `hypotheses.json`. Liquidity priced
median **-3.6%** (n=1363) vs GO
**-37.5%**. Sub-reasons: order_pct_cap
-3.2% (n=960);
pool_pair -5.3% (n=220);
lp_lock **-99.8%** (n=176).

## Gate / threshold / exit variants

Out-of-sample for anything invented at or before the v0.20 PM harvest is **only**
checks with `ts` after 2026-12-16 21:43:17 UTC (**206**
checks, **20** GO). Re-scoring an old tweak on
that window is not a new trial. The four morning ideas are new trials; their
post-PM column is a temporal split of a first look, not a later replication.
Earlier ledger columns stay frozen in [`../TWEAKS.md`](../TWEAKS.md).

### Earlier promising tweaks on the post-PM window

Baseline NEW 1h: n=18, median
**-36.0%**, PnL
**-0.326187 SOL** (0.05 notional). **Tiny holdout.**

| Variant | Post-PM n | Median % | Δ vs baseline | Read |
|---|---|---|---|---|
| `max_order_pct_5` | 20 | **-30.7** | **+5.3** | Δ held; book still loses; recovered from last night’s +0.4 |
| `max_order_pct_4` | 19 | **-31.4** | **+4.6** | Held this window (failed last night) |
| `sell_sim_5_order_5` | 20 | **-30.7** | **+5.3** | Held |
| `max_order_pct_6` | 23 | **-27.0** | **+9.0** | First true OOS for v0.20 PM idea: held Δ |
| `max_order_pct_5_holders_20` | 7 | **-57.1** | **-21.1** | **Failed**; tiny n |
| `dex_only_order_5_holders_25` | 12 | **-46.7** | **-10.7** | **Failed** (had +10.3 first-look) |
| `max_order_pct_5_impact_1` | — | see `variants_oos.csv` | — | — |

**Confidence on `max_order_pct_5`:** **low**. Δ **+5.3**
on n=20 after last night’s +0.4 is noisy under I=**75**. Absolute median still
negative. Flip-flop on `max_order_pct_4` / failure of
`dex_only_order_5_holders_25` is the multiple-testing tax. **Not promoted.**

### New AM ideas (4)

| Idea | Source | Full med / Δ (n) | Post-PM med / Δ (n) |
|---|---|---|---|
| `sell_sim_5_order_5_holders_25` | held sell_sim_5_order_5 + holders 25 | -19.5 / +18.0 (349) | -44.3 / -8.3 (14) |
| `max_order_pct_7` | ladder mid 6→8 | -20.8 / +16.7 (507) | -27.0 / +9.0 (23) |
| `dex_only_sell_sim_5_order_5` | dex-only + sell_sim_5_order_5 | -21.2 / +16.3 (351) | -30.7 / +5.3 (18) |
| `exit_sl30_else_6h` | INSIGHTS GO leak / tighter stop | -46.0 / -8.5 (359) | -39.4 / -3.4 (18) |

None adopted. Best partial=0 full-sample among new ideas is
`sell_sim_5_order_5_holders_25` on Δ, but it already fails the post-PM split.

Full tables: `variants.csv`, `variants_oos.csv`, [`../TWEAKS.md`](../TWEAKS.md).

## Hypotheses

### H1 — liquidity gate, remeasured

| Book | 1h n | median % |
|---|---|---|
| GO | 359 | **-37.5** |
| Liquidity rejects with an `ok` quote | 1363 | **-3.6** |
| … order_pct_cap | 960 | -3.2 |
| … lp_lock | 176 | **-99.8** |
| … pool_pair | 220 | -5.3 |

Same pattern. lp_lock ≈ −100%. Not inversion evidence.
**Claim tier: none. Confidence: low.**

### H2 — random-entry null, remeasured

Full dump: GO median **-37.9%** vs null **-5.1%**
(Δ **-32.7** pp), beat rate **31.7%**
(n=357), sign-flip p(GO better)=**1.0**.
Post-PM only: GO −36.0% vs null −5.0%, beat 27.8%, p=0.966.
GO picks still do worse than random same-feed peers. **Claim tier: none.**

### H5 / H9 / H10 / H12 / H13 — prior records

Unchanged (`h5_results.json`, `h9_results.json`, `h10_results.json`,
`h12_results.json`, `h13_results.json`). All failed or did not clear their bars.
**Claim tier: none.** Not counted in the 75 memecoin tweak trials.

### H8 — pump.fun suffix (remeasured)

Full GO 1h: suffix **-38.9%**
(n=282) vs other **-29.8%**
(n=77). Still not a clean separator.
**Claim tier: none.**

### H16 — entry-hour conditioning (NEW tested)

Four UTC buckets on paper.db GO vs H2-style null. Observed GO−null Δ range
**10.6** pp; permutation p=**0.6412**. Fails.
Script: `h16_entry_hour.py`. Series: `h16_results.json`.
**Claim tier: none.** Not a paper-gate tweak trial.

### H18 — slow DOY seasonality on ETF panel (NEW tested)

Yahoo adj-close panel (10 ETFs; Stooq CSV was JS-blocked). Expanding DOY mean,
OOS from 2015, 10 bp/side via turnover, vs DOY-shuffle placebo.
OOS net ann ≈ **−26.2%** (NW t **−9.78**); does not beat placebo
(−25.1%). Fails pre-registered bar.
Script: `h18_slow_seasonality.py`. Series: `h18_results.json`.
**Claim tier: none.**

### Still queued

H3, H4, H6, H7, H11, H14, **H15** (MELT CC BY-NC; Drive bulk / licence check),
**H17** (EIA NG winter/summer held-to-expiry). Blockers for older IDs unchanged.

## External historical backtest (attached)

`sources/backtest-2026-12-17-RESULTS.md`: `pumpfun_graduates__last7d`. GO 24h
median **−97.5%** (n=15). Two gates unavailable point-in-time. DSR 0.0. Context
only — not this paper.db.

## Costs, slippage, look-ahead, multiple testing

- Sell-sim loss cap is not a full fee/slippage model; priority fees ignored.
- Jupiter quotes on thin memecoins are unreliable marks.
- Variant replay uses recorded `gates_json` metrics — no look-ahead into later
  outcomes for gate decisions, but exit rules that pick among horizons use
  realised marks (declared).
- Cumulative distinct paper-gate trials **I = 75**; √(2 log 75) ≈ 2.94.
- Deflated Sharpe: none of the GO book or tweaks clear DSR ≥ 0.95.
- H18 fees are turnover approximations; ETF substitute ≠ futures panel in the source.

## Claim

**None.** Descriptive funnel and negative paper P&L only.

## Repro

```bash
cd results/v0.21-2026-12-17
python3 analyze_paper_dump.py
python3 h16_entry_hour.py
python3 h18_slow_seasonality.py   # needs network for Yahoo
```
