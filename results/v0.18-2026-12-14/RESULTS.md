# v0.18 — grok-preflight paper trading (AM + PM, 14 Dec 2026)

*Research output, not advice. This repo is an alpha research lab, not a trading system.
Nothing here places orders.*

**Claim tier: none.** Paper P&L on GO buys is negative at every priced horizon.
The 24h cell now has two positive marks and a median of **−65.5%** (n=55).
**Nothing here is evidence of alpha.** This file is the **PM** update of the same
folder (Europe/London evening). Morning figures stay in `JOURNAL.md` and
`sources/summary-am.json`. Cumulative tweak trials: **55** (50 through the morning
+ 5 new). Nothing is promoted.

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

**This snapshot (PM).** Source of truth is `sources/paper-db-dump.sql.gz`
(uncompressed SHA-256
`ededd494593301d51ee67f31d478c497e728a6f836230ddc492ffbc2fa12efb4`),
max `checks.ts` **2026-12-14 21:42:10 UTC**. Tables: **3029** `checks`, **3030**
`signals`, **12116** `outcomes`. The morning dump is
`sources/paper-db-dump-am.sql.gz`. Both are gzipped (pre-commit large-file cap).
Figures recomputed by `analyze_paper_dump.py`.

The evening copies of the bot report, INSIGHTS, the checker git log and the
pump.fun backtest were byte-identical to the morning files. The bot report still
says 2092 / 107 / 1867 / 118. **The dump is authoritative.** A 24h `ok` count of
346 was in the task brief; this dump has **348**.

### How pending / dead / no_position are handled

| Status | Meaning in this dump | Primary metrics | Sensitivity |
|---|---|---|---|
| `ok` | Jupiter sell quote returned a value | **Included**: `ret_pct = 100*(value_sol − size_sol)/size_sol` | — |
| `pending` | Horizon not yet priced | **Excluded** from n and returns | counted separately |
| `dead` | No sell route at the horizon | **Excluded** from primary cells; counted in `dead_count`; GO dead also counts as **passed-then-rugged** | optional cell treats as **−100%** / `−size_sol` |
| `no_position` | No paper position for that mint | **Excluded** | common on authority rejects |

Reject rows store a **0.1 SOL** counterfactual `size_sol`; GO rows are **0.05 SOL**.
Return **percentages** are comparable; variant PnL is standardised to 0.05 SOL notional.
Percentages below are the script's 0.1-point rounding. SOL totals are the script's
sum, shown to 0.0001 SOL.

## Funnel (recomputed)

| | v0.18 AM (09:39 UTC) | v0.18 PM (21:42 UTC) |
|---|---|---|
| Coins checked | **2144** | **3029** |
| GO | **111** | **171** |
| Rejected by a gate | **1908** | **2671** |
| Infra failures | **125** | **187** |
| GO rate of judged (`go/(go+reject)`) | **5.5%** | **6.0%** |
| New checks since AM | — | **885** (60 GO) |

### NO-GO by failing gate

| Gate | Rejects |
|---|---|
| 2_sell_sim | 1181 |
| 3_liquidity | 989 |
| 1_authority | 367 |
| 4_holders | 73 |
| 6_chase_impact | 53 |
| 5_creator | 6 |
| 3_liquidity_recheck | 2 |

### Infra failures by gate

| Gate | Infra |
|---|---|
| 3_liquidity | 96 |
| 1_authority | 61 |
| 4_holders | 28 |
| 3_liquidity_recheck | 1 |
| 1_authority_recheck | 1 |

Sell-sim still leads. Of 1181 sell-sim rejects, **1059** are `jupiter: NO_ROUTES_FOUND`
(**1056** RugCheck-new). DexScreener among checked: 136 GO / 181 reject / 40 infra;
RugCheck: 35 GO / 2490 reject / 147 infra. Infra is **6.2%** of checks and stays out
of the gate-reject rates.

## Outcome metrics (recomputed)

### Outcome row statuses by horizon (all mints)

| Horizon | ok | dead | no_position | pending |
|---|---|---|---|---|
| 1h | **1322** | **1092** | **510** | **105** |
| 6h | **1016** | **841** | **510** | **662** |
| 24h | **348** | **219** | **510** | **1952** |
| 72h | 0 | 0 | 510 | **2519** |

Overall: `ok` 2686, `dead` 2152, `no_position` 2040, `pending` 5238.
Morning `ok` counts were 929 / 721 / 150 / 0.

### GO — primary cells (`ok` only)

| Horizon | n | win rate | median % | mean % | worst % | best % | total PnL (SOL) | pending | dead |
|---|---|---|---|---|---|---|---|---|---|
| 1h | **164** | 12.8% | **−42.1** | −32.0 | −99.3 | +728.2 | **−2.6200** | 6 | **1** |
| 6h | **125** | 8.0% | **−56.9** | −48.8 | −97.3 | +218.6 | **−3.0487** | 46 | 0 |
| 24h | **55** | **3.6%** | **−65.5** | −54.6 | −97.4 | +218.2 | **−1.5004** | 115 | **1** |
| 72h | 0 | — | — | — | — | — | — | 171 | 0 |

Two GO 24h marks are positive (+67.9% and +218.2%). The other 53 are not.
Median and total PnL stay largely negative. Treating the one 1h `dead` as −100%
moves the 1h cell to n=165, median **−43.0%**, PnL **−2.6700 SOL**.

Bot-style **longest elapsed `ok` horizon** per GO: **n=165**, win 9.1%,
median **−57.1%**, mean −47.1%, worst −99.3%, best +218.2%, total **−3.8838 SOL**
(1h×40, 6h×70, 24h×55).

#### Cohort slices (1h `ok`)

| Slice | n | win % | median % | total PnL (SOL) |
|---|---|---|---|---|
| Pre-AM (≤ 14 Dec 09:39 UTC), remeasured | **110** | 10.0 | **−43.3** | **−1.8085** |
| NEW since AM only | **54** | 18.5 | **−38.4** | **−0.8115** |
| Full PM dump | **164** | 12.8 | **−42.1** | **−2.6200** |

The morning 1h cell was n=101, median −44.7%, PnL −1.6980. Nine of those pending
quotes have since printed; the same 111 mints, remeasured, are a bit worse in SOL
and almost unchanged in median. The new checks are also a losing book
(median −38.4%). 6h NEW: n=14, median **−47.8%**, PnL **−0.3667 SOL**.
24h NEW: n=0. The entire 24h GO cell is the pre-AM cohort.

### Passed-then-rugged (GO then dead or ≤ −90% on an `ok` quote)

**20** mints (was 13 at AM). Includes the one GO `dead` at 1h and one at 24h.

### Rejected-then-ran ≥2× (any `ok` horizon)

**33** mints (was 22). By failing gate: `3_liquidity` 21, `4_holders` 4,
`1_authority` 4, `2_sell_sim` 2, `6_chase_impact` 1, `5_creator` 1.
Liquidity sub-reasons among the 21: `lp_lock` 12, `pool_pair` 7, `order_pct_cap` **2**.
Depth near-misses are still rare among runners. That is why the evening tried
LP-lock and pool-pair promotions as their own variants (below). Both stay partial,
and the LP-lock one made the book worse.

### Rejected coins — returns by failing gate (1h, `ok` only)

| Failing gate | checks | n (1h ok) | median % | win % | dead (1h) | no_position (1h) | pending (1h) |
|---|---|---|---|---|---|---|---|
| 1_authority | 367 | 4 | +100.6 | 100.0 | 3 | 360 | 0 |
| 2_sell_sim | 1181 | 69 | −99.7 | 7.2 | **972** | 89 | 51 |
| 3_liquidity | 989 | 842 | −3.6 | 4.9 | 107 | 0 | 40 |
| 4_holders | 73 | 63 | −56.8 | 15.9 | 5 | 0 | 5 |
| 6_chase_impact | 53 | 51 | −44.2 | 7.8 | 0 | 0 | 2 |
| 5_creator | 6 | 6 | −100.0 | 16.7 | 0 | 0 | 0 |
| 3_liquidity_recheck | 2 | 2 | −29.2 | 0.0 | 0 | 0 | 0 |

Liquidity sub-reasons (H1; 844 priced rows = the 842 `3_liquidity` quotes plus 2 recheck quotes):
order_pct_cap n=595 median −3.2%; pool_pair n=144 median −5.6%; lp_lock n=103 median **−99.9%**; other n=2 median −53.7%.

Liquidity-reject medians are less negative than GO where a route still exists.
That is the same pattern as the morning and it is still **not** an inversion:
lp_lock is approximately a total loss, sell-sim rejects are mostly `dead`, and
the priced subset is selected. Full gate table: `summary.json`.

## Gate / threshold / exit variants

Out-of-sample for anything invented at or before the morning is **only** checks
with `ts` after 2026-12-14 09:39:18 UTC (885 checks, 60 GO). Re-scoring an old
tweak on that window is not a new trial. The five evening ideas are new trials.
Their post-AM column is a temporal split of a first look, not a later replication.
Morning post-PM OOS numbers in `results/TWEAKS.md` are frozen from
`sources/variants_oos-am.csv`.

### Earlier promising tweaks on the post-AM window

Baseline NEW 1h: n=54, median **−38.4%**, PnL **−0.8115 SOL**.

| Variant | Post-AM n | Median % | Δ vs baseline | PnL (SOL) | Read |
|---|---|---|---|---|---|
| `max_order_pct_5` | 67 | **−27.0** | **+11.4** | −0.9581 | Δ held; book still loses; PnL worse than baseline |
| `max_order_pct_3` | 56 | −35.6 | +2.8 | −0.8380 | Small Δ |
| `holders_top10_20` | 17 | −29.8 | +8.6 | −0.2303 | Tiny n |
| `max_order_pct_5_holders_20` | 30 | **−23.2** | **+15.2** | −0.3769 | Best partial=0 shape; still negative |
| `max_order_pct_5_impact_1` | 29 | −18.0 | +20.4 | −0.3301 | Same family, n=29 |
| `sell_sim_5_order_5` | 67 | −27.0 | +11.4 | −0.9581 | Same set as order=5 here |
| `sell_sim_max_loss_5` | 54 | −38.4 | 0.0 | −0.8115 | Identical to baseline |
| `max_impact_pct_1` | 16 | −27.3 | +11.1 | −0.1835 | Full-sample Δ is **−3.4**. Do not read n=16 as a save |
| `dexscreener_source_only` | 42 | −31.6 | +6.8 | −0.5321 | Failed the morning's post-PM window (Δ −1.5). Sign is unstable |

**Confidence on `max_order_pct_5`:** **low**, and weaker than the morning note.
This is the third calendar slice with a positive Δ median (v0.17 NEW, morning
post-PM Δ +21.3, this window Δ +11.4). Absolute median is −27%. Standardised
PnL on this window is **more negative** than the live baseline, because the looser
cap adds losers. It is one of **55** trials. **Not promoted.** The holders combo
has a less-bad median (−23.2%, n=30) and a smaller loss in SOL only because it
takes fewer bets. **Not promoted.**

`ignore_gate_3_liquidity` still shows a large positive Δ and remains a partial
promotion (later gates often did not run). Excluded by the promotion rule.

### New PM ideas (5)

| Idea | Source | Full med / Δ (n) | Post-AM med / Δ (n) |
|---|---|---|---|
| `promote_lp_lock_rejects` | INSIGHTS 14 Dec: LP-lock, not the 2% cap, dominated 2× runners | −59.1 / **−17.0** (267) | −47.4 / **−9.0** (77) |
| `promote_pool_pair_rejects` | same note, unpaired-pool runners | −12.8 / +29.3 (384, partial 161) | −21.0 / +17.4 (105) |
| `pool_quote_usd_min_am_go_median` | H1: freeze AM GO median pool quote, **$1710** | −62.1 / **−20.0** (89) | −40.9 / **−2.5** (32) |
| `exclude_pump_suffix` | H8 mint-suffix proxy | −42.5 / −0.4 (36) | −27.6 / +10.8 (14) |
| `exit_sl50_else_24h` | existing stop, hold the rest to 24h | −57.1 / **−15.0** (164) | −44.9 / **−6.5** (54) |

LP-lock promotion, the depth floor, and the 24h exit are worse than baseline.
Pool-pair promotion improves the median only by mixing in rejects whose own
1h median is −5.6%, and later gates did not run (partial 161). Not eligible.
Dropping `pump` mints does not beat the full-sample baseline. **No new idea
is adopted.**

Best partial=0 variant on the full evening dump remains
`max_order_pct_5_holders_20` (1h median **−18.0%**, Δ +24.1, n=103, PnL −0.6426 SOL).
That is a less-bad losing book. It is not an edge.

Full tables: `variants.csv`, `variants_oos.csv`, [`../TWEAKS.md`](../TWEAKS.md).

## Hypotheses

### H1 — liquidity gate, remeasured, plus the frozen depth holdout

| Book | 1h n | median % |
|---|---|---|
| GO | 164 | **−42.1** |
| Liquidity rejects with an `ok` quote | 844 | **−3.6** |
| … order_pct_cap | 595 | −3.2 |
| … lp_lock | 103 | **−99.9** |
| … pool_pair | 144 | −5.6 |

The capacity rule pre-specified for this evening was: keep a GO only when
`pool_quote_usd` is at least the morning GO median (**1710**, all 111 morning GOs
had the field). On post-AM GOs that rule's 1h median is **−40.9%** versus the
post-AM baseline **−38.4%** (Δ −2.5, n=32). A deeper pool did not help. Combined
with lp_lock ≈ −100% and the failed LP-lock promotion, this is still **not**
evidence the liquidity gate is inverted. **Claim tier: none. Confidence: low.**

### H2 — random-entry null, remeasured

Same rule as the morning (seed 20261214, up to 5 priced peers in a 30-minute
window). Full dump: GO median **−42.1%** vs null **−5.4%** (Δ **−36.7** pp),
beat rate **26.8%** (n=164), sign-flip p(GO better)=**1.0**.
Post-AM only: GO **−38.4%** vs null **−5.8%**, beat rate **31.5%** (n=54),
p=**0.998**. GO picks still do worse than random same-feed peers.
Age and pre-signal run-up still need `pairCreatedAt`, which is not in the dump.
**Claim tier: none.**

### H8 — pump.fun suffix (partial)

Queued this morning because curve stage is not in the dump. The free piece that
is in the dump is the mint suffix `pump` (pump.fun origin, not curve stage or era).
Full GO 1h: suffix **−42.1%** (n=128) vs other **−42.5%** (n=36). The tag does
not separate the book. The filter that drops the suffix is the tweak
`exclude_pump_suffix` (one trial). Post-AM other-mint n=14 is too small to
override the full-sample tie. **Claim tier: none. Confidence: low.**

### H10 — extreme-negative BTC funding (Binance public data)

Pre-registered rule, one cutoff, no search: funding at or below its trailing
180-day 10th percentile, next 24h BTCUSDT spot return (1h open to open),
train before 2024-01-01, test from 2024-01-01. Data: `data.binance.vision`
USDT-M funding zips and spot 1h klines. No key, no signup, no orders.
December 2026 funding files were not published (daily zips for 1–14 Dec absent;
spot klines do run through 2026-12-13 23:00). Last scored funding print is
**2026-11-30 16:00 UTC**. 7578 funding prints, 7034 with a 24h price.
Fee line is an assumption: 10 bps taker each side, 20 bps round trip, labelled
as such. Gross does not depend on it. Script: `h10_btc_funding.py`.
Series: `h10_events.csv`.

| Test window (n) | Gross mean | Gross median | Net mean (20 bps) | Net median | NW t (gross, lag 2) |
|---|---|---|---|---|---|
| Unconditional (3195) | +0.061% | +0.071% | — | — | 1.01 |
| Low decile (438) | **+0.245%** | +0.167% | **+0.045%** | **−0.033%** | 1.67 |
| High decile (509) | **+0.307%** | +0.169% | +0.107% | −0.031% | 1.98 |
| Low decile, 00:00 UTC only (167) | +0.145% | ~0 | — | — | 0.75 |

The low-decile gross mean is 0.184 pp above the unconditional mean. After the
stated fee the mean is a few bps and the median is negative (win rate 48.2%,
NW t on the net series 0.31). The hypothesis also said extreme **positive**
funding would not show a comparable 24h effect. It shows a **larger** gross
mean. The non-overlapping 00:00 slice does not rescue it. Train low-decile
gross mean was +0.352% (n=515, NW t 1.43) against a train unconditional mean
of +0.177%. **Not a replication. Claim tier: none. Confidence: low.**
This test is not in the 55 memecoin tweak trials.

### Still queued

H3, H4, H5, H6, H7, H9, H11, H12, H13, H14. Blockers are unchanged: no free
licence-clean EUA futures, no early-transaction graph, Yahoo continuous rolls
that contaminate the commodity signals, and SolRPDS still needing point-in-time
gate reconstruction. This run did not open a second external series after H10.

## External historical backtest (unchanged attachment)

`sources/backtest-2026-12-14-RESULTS.md`: `pumpfun_graduates__last7d`. GO 24h
median **−95.2%** (n=22) vs all **−95.2%** (n=26). DSR of the 24h GO Sharpe
**0.0**. Sell-sim and holders unavailable point-in-time.

## Status (honest)

- The book lost more SOL as it grew (1h PnL −1.70 → **−2.62**; 6h −2.24 → **−3.05**)
  while medians moved a few points less negative (1h −44.7% → **−42.1%**;
  6h −62.8% → **−56.9%**; 24h −67.3% → **−65.5%**).
- Two GO names now have a positive 24h mark. Fifty-three do not. 72h has not started.
- `max_order_pct_5` still beats the post-AM baseline on median and still loses money.
  The gap shrank, and PnL is worse than the baseline. **Low confidence. Not a change
  to the live limits.**
- LP-lock promotion, the pre-registered depth floor, and holding to 24h after a
  −50% stop all failed their comparison with baseline.
- H2 still says the GO book loses to random priced peers, on the full dump and on
  the new checks alone.
- H10's funding rule does not survive a 20 bp round trip, and the high-decile
  contrast goes the wrong way.
- Fees beyond the sell-sim cap, priority fees, slippage, and unreliable memecoin
  Jupiter quotes remain open. Package code unchanged at **alphalab 0.15.1**.
- Reproduce: `python3 analyze_paper_dump.py` in this directory.
  H10: `python3 h10_btc_funding.py` (rewrites `h10_results.json` from Binance vision;
  the committed json is the scored record).

## Caveats (open)

- Gate 5 still has no creator-history source. Every GO is size-halved.
- Infra (187) must stay out of gate reject stats.
- Memecoin prices and Jupiter quotes are a poor execution model. A median gap
  against baseline is not a fill.
- Fifty-five overlapping trials on one paper book will manufacture a flattering
  Δ. The promotion rule is there so that Δ is not enough.
- Next harvest: 72h, and whether `max_order_pct_5` 's Δ median is still positive
  on checks that are not in this dump. Not before.
