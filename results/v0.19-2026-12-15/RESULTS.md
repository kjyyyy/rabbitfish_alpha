# v0.19 — grok-preflight paper trading (PM, 15 Dec 2026)

> **Note:** This file is the **PM** harvest updating the same-day AM folder in place
> (no new version directory). Morning figures remain in `JOURNAL.md` (AM entry) and
> `sources/paper-db-dump-am.sql.gz`.

*Research output, not advice. This repo is an alpha research lab, not a trading system.
Nothing here places orders.*

**Claim tier: none.** Paper P&L on GO buys is negative at every priced horizon.
The 24h cell is now **n=170** (median **−67.4%**). **Nothing here is evidence of
alpha.** This file is the **evening / PM** harvest for 15 Dec. Cumulative tweak
trials: **63** (59 through AM + 4 new). Nothing is promoted.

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
`c6d16bc89fcafa5e102ec60c8ded53dd1405a228780f7e4b29a9da041db0d931`),
max `checks.ts` **2026-12-15T21:40:51.301118+00:00**. Tables: **3830** `checks`,
**3831** `signals`, **15320** `outcomes`. The morning dump is
`sources/paper-db-dump-am.sql.gz`. Figures recomputed by `analyze_paper_dump.py`.

The bot report (`sources/paper-report-2026-12-15.txt`) is still the AM 09:15 report
(3231 / 207 / 2831 / 193). **The dump is authoritative.** A 6h overall `ok` count of
1620 was in the task brief; this dump has **1625**. Checked count in the brief was
3829; this dump has **3830**.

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

| | v0.19 AM (09:43 UTC) | v0.19 PM (21:40 UTC) |
|---|---|---|
| Coins checked | **3249** | **3830** |
| GO | **208** | **256** |
| Rejected by a gate | **2848** | **3311** |
| Infra failures | **193** | **263** |
| GO rate of judged (`go/(go+reject)`) | **6.8%** | **7.2%** |
| New checks since AM | — | **581** (48 GO) |

### NO-GO by failing gate

| Gate | Rejects |
|---|---|
| 2_sell_sim | 1468 |
| 3_liquidity | 1214 |
| 1_authority | 468 |
| 4_holders | 87 |
| 6_chase_impact | 63 |
| 5_creator | 8 |
| 3_liquidity_recheck | 2 |
| 2_sell_sim_recheck | 1 |

### Infra failures by gate

| Gate | Infra |
|---|---|
| 3_liquidity | 152 |
| 1_authority | 73 |
| 4_holders | 35 |
| 1_authority_recheck | 2 |
| 3_liquidity_recheck | 1 |

Sell-sim still leads. Of sell-sim rejects, **1314** are `jupiter: NO_ROUTES_FOUND`
(**1310** RugCheck-new). DexScreener among checked: 209 GO / 246 reject / 48 infra;
RugCheck: 47 GO / 3065 reject / 215 infra. Signals: DS 504, RC 3327. Infra is
**6.9%** of checks and stays out of the gate-reject rates.

## Outcome metrics (recomputed)

### Outcome row statuses by horizon (all mints)

| Horizon | ok | dead | no_position | pending |
|---|---|---|---|---|
| 1h | **1769** | **1418** | **640** | **3** |
| 6h | **1625** | **1370** | **640** | **195** |
| 24h | **1369** | **1150** | **640** | **671** |
| 72h | 0 | 0 | 640 | **3190** |

Overall: `ok` 4763, `dead` 3938, `no_position` 2560, `pending` 4059.
Morning `ok` counts were 1447 / 1408 / 972 / 0.

### GO — primary cells (`ok` only)

| Horizon | n | win rate | median % | mean % | worst % | best % | total PnL (SOL) | pending | dead |
|---|---|---|---|---|---|---|---|---|---|
| 1h | **255** | 13.7% | **−40.0** | −29.3 | −99.3 | +728.2 | **−3.7353** | 0 | **1** |
| 6h | **226** | 8.0% | **−55.2** | −45.6 | −99.3 | +474.5 | **−5.1521** | 30 | 0 |
| 24h | **170** | **5.3%** | **−67.4** | −56.4 | −99.6 | +415.9 | **−4.7955** | 85 | **1** |
| 72h | 0 | — | — | — | — | — | — | 256 | 0 |

#### Change vs AM

| | AM | PM | Δ |
|---|---|---|---|
| GO 1h n / med / PnL | 204 / −39.5% / −2.9834 | **255 / −40.0% / −3.7353** | +51 / −0.5 pp / −0.75 SOL |
| GO 6h n / med / PnL | 186 / −59.1% / −4.3202 | **226 / −55.2% / −5.1521** | +40 / +3.9 pp / −0.83 SOL |
| GO 24h n / med / PnL | 110 / −66.6% / −2.9425 | **170 / −67.4% / −4.7955** | +60 / −0.8 pp / −1.85 SOL |
| Passed-then-rugged | 27 | **33** | +6 |
| Rejected-then-ran ≥2× | 37 | **43** | +6 |

Median and total PnL stay negative. Treating the one 1h `dead` as −100% moves the
1h cell to n=256.

Bot-style **longest elapsed `ok` horizon** per GO: **n=256**, win 7.0%,
median **−59.1%**, mean −48.9%, worst −99.6%, best +415.9%, total **−6.2564 SOL**
(1h×30, 6h×56, 24h×170).

#### Cohort slices (1h `ok`)

| Slice | n | win % | median % | total PnL (SOL) |
|---|---|---|---|---|
| Pre-AM (≤ 15 Dec 09:43 UTC), remeasured | **207** | 14.0 | **−39.7** | **−2.9759** |
| NEW since AM only | **48** | 12.5 | **−42.1** | **−0.7594** |
| Full PM dump | **255** | 13.7 | **−40.0** | **−3.7353** |

The morning 1h cell was n=204, median −39.5%, PnL −2.9834. Remeasured pre-AM is
almost unchanged. The new checks are also a losing book (median −42.1%).
6h NEW: n=18, median **−70.1%**, win **0%**, PnL **−0.5687 SOL**.
24h NEW: n=0. The entire priced 24h GO cell is still the pre-AM cohort
(n=170, median −67.4%).

### Passed-then-rugged (GO then dead or ≤ −90% on an `ok` quote)

**33** mints (was 27 at AM). Includes one GO `dead` at 1h and one at 24h.

### Rejected-then-ran ≥2× (any `ok` horizon)

**43** mints (was 37). By failing gate: `3_liquidity` 26, `4_holders` 6,
`1_authority` 5, `6_chase_impact` 3, `2_sell_sim` 2, `5_creator` 1.
Liquidity sub-reasons among the 26: `lp_lock` **15**, `pool_pair` **9**,
`order_pct_cap` **2**.

### Rejected coins — returns by failing gate (1h, `ok` only)

| Failing gate | checks | n (1h ok) | median % | win % | dead (1h) | no_position (1h) | pending (1h) |
|---|---|---|---|---|---|---|---|
| 1_authority | 468 | 5 | +62.4 | 100.0 | 3 | 460 | 0 |
| 2_sell_sim | 1468 | 94 | −99.8 | 5.3 | **1268** | 106 | 0 |
| 3_liquidity | 1214 | 1075 | −3.6 | 5.3 | 137 | 0 | 2 |
| 4_holders | 87 | 82 | −58.9 | 15.9 | 5 | 0 | 0 |
| 6_chase_impact | 63 | 62 | −43.8 | 12.9 | 0 | 0 | 1 |
| 5_creator | 8 | 8 | −100.0 | 12.5 | 0 | 0 | 0 |
| 3_liquidity_recheck | 2 | 2 | −29.2 | 0.0 | 0 | 0 | 0 |

Liquidity sub-reasons (H1; 1077 priced rows = 1075 `3_liquidity` + 2 recheck):
order_pct_cap n=751 median −3.2%; pool_pair n=192 median −5.5%; lp_lock n=130 median **−99.9%**.

## Gate / threshold / exit variants

Out-of-sample for anything invented at or before the morning is **only** checks
with `ts` after 2026-12-15 09:43:59 UTC (**581** checks, **48** GO). Re-scoring an
old tweak on that window is not a new trial. The four evening ideas are new trials.
Their post-AM column is a temporal split of a first look, not a later replication.
Earlier ledger columns stay frozen in [`../TWEAKS.md`](../TWEAKS.md).

### Earlier promising tweaks on the post-AM window

Baseline NEW 1h: n=48, median **−42.1%**, PnL **−0.7594 SOL**.

| Variant | Post-AM n | Median % | Δ vs baseline | PnL (SOL) | Read |
|---|---|---|---|---|---|
| `max_order_pct_5` | 59 | **−32.4** | **+9.7** | −0.8496 | Δ held (better than AM morning's +0.9); book still loses; PnL worse than baseline |
| `max_order_pct_5_holders_20` | 21 | **−19.5** | **+22.6** | −0.0797 | Held Δ; tiny n |
| `sell_sim_5_order_5` | 59 | −32.4 | +9.7 | −0.8496 | Held |
| `holders_top10_20` | 10 | −29.4 | +12.7 | +0.0105 | Held, tiny n |
| `max_order_pct_5_impact_1` | 27 | −19.5 | **+22.6** | −0.3147 | **Held this window** (failed AM morning's post-PM Δ −5.3) |
| `dexscreener_source_only` | 38 | −44.9 | **−2.8** | −0.5782 | **Failed** |
| `dex_only_max_order_5` | 40 | −44.4 | −2.3 | −0.5873 | Failed |
| `chase_near_miss_15_to_20` | 48 | −42.1 | 0.0 | −0.7594 | Flat |
| `exit_always_24h` | 48 | −52.8 | **−10.7** | −0.9852 | Failed |
| `holders_near_miss_30_to_35` | 51 | −43.4 | −1.3 | −0.8151 | Not better |
| `rugcheck_source_only` | 10 | −37.1 | +5.0* | −0.1811 | Full-sample invention Δ ≤ 0; not promoted |

\*Tiny-n OOS Δ; full-sample median ties baseline (−40.0%, n=47).

**Confidence on `max_order_pct_5`:** **low**. This window's Δ **+9.7** is better
than the morning post-PM +0.9, but the absolute median is still −32.4% and
standardised PnL is **more negative** than baseline. One of **63** trials.
**Not promoted.** `max_order_pct_5_impact_1` flip-flopped across windows; still
not promoted (63-trial budget).

`ignore_gate_3_liquidity` still shows a large positive Δ and remains a partial
promotion. Excluded by the promotion rule.

### New PM ideas (4)

| Idea | Source | Full med / Δ (n) | Post-AM med / Δ (n) |
|---|---|---|---|
| `max_order_pct_4` | AM OOS decay of order-5 | −26.9 / +13.1 (318) | −35.0 / +7.1 (57) |
| `max_order_pct_5_holders_25` | soften holders 20→25 | −22.6 / +17.4 (253) | −28.7 / +13.4 (47) |
| `sell_sim_5_order_5_holders_20` | extend held combos | −17.1 / +22.9 (150) | −19.5 / +22.6 (21) |
| `exit_sl40_else_24h` | tighter stop + 24h | −55.0 / −15.0 (255) | −45.2 / −3.1 (48) |

None adopted. Best partial=0 full-sample remains
`sell_sim_5_order_5_holders_20` (1h median **−17.1%**, Δ +22.9, n=150) — still a
losing book.

Full tables: `variants.csv`, `variants_oos.csv`, [`../TWEAKS.md`](../TWEAKS.md).

## Hypotheses

### H1 — liquidity gate, remeasured

| Book | 1h n | median % |
|---|---|---|
| GO | 255 | **−40.0** |
| Liquidity rejects with an `ok` quote | 1077 | **−3.6** |
| … order_pct_cap | 751 | −3.2 |
| … lp_lock | 130 | **−99.9** |
| … pool_pair | 192 | −5.5 |

Same pattern as AM. lp_lock ≈ −100%. Not inversion evidence.
**Claim tier: none. Confidence: low.**

### H2 — random-entry null, remeasured

Full dump: GO median **−40.0%** vs null **−5.7%** (Δ **−34.3** pp),
beat rate **31.4%** (n=255), sign-flip p(GO better)=**1.0**.
Post-AM only (n=48): GO **−42.1%** vs null **−6.8%**, beat rate **29.2%**,
p=**0.998**. GO picks still do worse than random same-feed peers.
Age/run-up arm still needs `pairCreatedAt`.
**Claim tier: none.**

### H5 — NG EIA announcement-day (prior record)

Failed OOS on the free Yahoo continuous series. Record unchanged from the AM
harvest (`h5_results.json`). **Claim tier: none.** Not counted in the 63
memecoin tweak trials.

### H8 — pump.fun suffix (remeasured)

Full GO 1h: suffix **−43.1%** (n=196) vs other **−28.7%** (n=59). Still not a clean
separator. **Claim tier: none.**

### H10 — BTC funding (unchanged record)

Previous harvest's Binance public-data test stands (`h10_results.json`). Low-decile
net of 20 bp is not an edge; high-decile gross is larger. **Claim tier: none.**

### H13 — MOM-TOM commodity TSMOM (NEW tested this evening)

Free Yahoo continuous-futures panel (11 names). Pre-registered: equal-weight
sign(252d return) book; TOM = last 2 trading days of month + first of next;
OOS from 2014-04-01. Fee line stated as 10 bps round trip on sign-flip days.
Script: `h13_mom_tom.py`. Series: `h13_results.json`.

| Window | TOM n | TOM mean % | Other mean % | Spread pp | NW t (TOM) |
|---|---|---|---|---|---|
| OOS 2014-04+ | 459 | **−0.0657** | +0.0264 | **−0.0921** | −1.376 |
| OOS net (stated 10 bp) | 459 | **−0.0905** | — | — | — |

TOM-only share of OOS cumulative book return: **−0.7128**. Opposite of the
published MOM-TOM concentration claim on this free continuous panel. Roll/TOM
contamination remains open. **Not a replication. Claim tier: none.
Confidence: low.** Not counted in the 63 memecoin tweak trials. Not a memecoin
tweak.

### Still queued

H3, H4, H6, H7, H9, H11, H12, H14. H12 (token-unlock avoidance via DefiLlama
emissions + multi-alt klines) is still the next free crypto candidate after
H13's miss. Other blockers unchanged: no free licence-clean EUA futures, no
early-transaction graph, Yahoo continuous rolls that contaminate commodity
skew, SolRPDS needing PIT gate reconstruction.

## External historical backtest (unchanged attachment)

`sources/backtest-2026-12-15-RESULTS.md`: `pumpfun_graduates__last7d`. GO 24h
median **−95.9%** (n=21) vs all **−96.1%** (n=26). Sell-sim and holders unavailable
point-in-time.

## Status (honest)

- The book lost more SOL as it grew (1h PnL −2.98 → **−3.74**; 6h −4.32 → **−5.15**;
  24h −2.94 → **−4.80**). 1h median edged slightly more negative (−39.5% → **−40.0%**);
  6h less negative (−59.1% → **−55.2%**); 24h slightly worse (−66.6% → **−67.4%**).
- 24h GO n rose to 170; the median stays near −67%. 72h has not started.
- `max_order_pct_5` Δ median on the post-AM window is **+9.7** — held, and larger
  than this morning's post-PM +0.9, but absolute median and PnL still lose.
  **Low confidence. Not a change to the live limits.**
- Four new PM ideas: none adopted. Best partial=0 full-sample still loses
  (−17.1%).
- H13 (MOM-TOM) fails OOS: TOM days underperform other days on the free panel.
- H2 full-sample and post-AM both say GO loses to random priced peers.
- Fees beyond the sell-sim cap, priority fees, slippage, and unreliable memecoin
  Jupiter quotes remain open. Package code unchanged at **alphalab 0.15.1**.
- Reproduce: `python3 analyze_paper_dump.py` in this directory.
  H13: `python3 h13_mom_tom.py`. Ledger: [`../TWEAKS.md`](../TWEAKS.md).

## Caveats (open)

- Small samples on the post-AM window (48 GO / 1h n=48).
- I = **63** overlapping trials; √(2 log 63) ≈ **2.88**. Multiple testing and
  overfitting will manufacture flattering Δs.
- Look-ahead and temporal splits of first-look ideas are not later replications.
- Fees / slippage incomplete; memecoin Jupiter quotes are a poor execution model.
- Yahoo continuous-roll artefacts for H13 (roll days cluster near month-end / TOM).
- Gate 5 still has no creator-history source. Every GO is size-halved.
- Infra (263) must stay out of gate reject stats.
- **No promotion.** Nothing here clears the claim-tier bar.
