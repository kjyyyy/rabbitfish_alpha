# v0.20 — grok-preflight paper trading (AM, 16 Dec 2026)

*Research output, not advice. This repo is an alpha research lab, not a trading system.
Nothing here places orders.*

**Claim tier: none.** Paper P&L on GO buys is negative at every priced horizon,
including the first **72h** GO cell (n=27, win **0%**, median **−67.6%**).
**Nothing here is evidence of alpha.** This file is the **morning / AM** harvest
for 16 Dec; an evening run will update the same folder in place. Cumulative tweak
trials: **67** (63 through v0.19 PM + 4 new). Notes before this run said 63 —
matches `TWEAKS.md`. Nothing is promoted.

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
(observed GO sizes **0.05** and one **0.025** SOL). Outcomes are Jupiter sell quotes at
+1h / +6h / +24h / +72h; no route counts as **dead**.

**This snapshot (AM).** Source of truth is `sources/paper-db-dump.sql.gz`
(uncompressed SHA-256
`97b0d31da7f874f74cd636e154e3e65b3770a00b01c505422bdb4ff979ba5cdb`),
max `checks.ts` **2026-12-16T09:35:44.225610+00:00**. Tables: **4329** `checks`,
**4330** `signals`, **17316** `outcomes`. Figures recomputed by `analyze_paper_dump.py`.

The bot report (`sources/paper-report-2026-12-16.txt`) shows 4279 / 304 / 3660 / 315.
**The dump is authoritative** (4329 / 305 / 3700 / 324). Task brief checks 4328 and
6h `ok` 1845 are **4329** and **1846** here.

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

| | v0.19 PM (21:40 UTC) | v0.20 AM (09:35 UTC) |
|---|---|---|
| Coins checked | **3830** | **4329** |
| GO | **256** | **305** |
| Rejected by a gate | **3311** | **3700** |
| Infra failures | **263** | **324** |
| GO rate of judged (`go/(go+reject)`) | **7.2%** | **7.6%** |
| New checks since PM | — | **499** (49 GO) |

### NO-GO by failing gate

| Gate | Rejects |
|---|---|
| 2_sell_sim | 1613 |
| 3_liquidity | 1364 |
| 1_authority | 547 |
| 4_holders | 101 |
| 6_chase_impact | 64 |
| 5_creator | 8 |
| 3_liquidity_recheck | 2 |
| 2_sell_sim_recheck | 1 |

### Infra failures by gate

| Gate | Infra |
|---|---|
| 3_liquidity | 189 |
| 1_authority | 90 |
| 4_holders | 42 |
| 1_authority_recheck | 2 |
| 3_liquidity_recheck | 1 |

Sell-sim still leads. Of sell-sim rejects, **1444** are `jupiter: NO_ROUTES_FOUND`
(**1440** RugCheck-new). DexScreener among checked: 251 GO / 298 reject / 56 infra;
RugCheck: 54 GO / 3402 reject / 268 infra. Infra is **7.5%** of checks and stays out
of the gate-reject rates.

## Outcome metrics (recomputed)

### Outcome row statuses by horizon (all mints)

| Horizon | ok | dead | no_position | pending |
|---|---|---|---|---|
| 1h | **1992** | **1543** | **744** | **50** |
| 6h | **1846** | **1432** | **744** | **307** |
| 24h | **1474** | **1227** | **744** | **884** |
| 72h | **150** | **79** | **744** | **3356** |

Overall: `ok` 5462, `dead` 4281, `no_position` 2976, `pending` 4597.
v0.19 PM `ok` counts were 1769 / 1625 / 1369 / 0.

### GO — primary cells (`ok` only)

| Horizon | n | win rate | median % | mean % | worst % | best % | total PnL (SOL) | pending | dead |
|---|---|---|---|---|---|---|---|---|---|
| 1h | **301** | 14.6% | **−38.2** | −25.2 | −99.3 | +728.2 | **−3.7901** | 3 | **1** |
| 6h | **283** | 8.8% | **−49.0** | −39.8 | −99.3 | +965.1 | **−5.6322** | 22 | 0 |
| 24h | **207** | **7.7%** | **−65.5** | −51.0 | −99.6 | +415.9 | **−5.2771** | 97 | **1** |
| 72h | **27** | **0.0%** | **−67.6** | −63.9 | −97.5 | −12.4 | **−0.8629** | 278 | 0 |

#### Change vs v0.19 PM

| | PM | AM | Δ |
|---|---|---|---|
| GO 1h n / med / PnL | 255 / −40.0% / −3.7353 | **301 / −38.2% / −3.7901** | +46 / +1.8 pp / −0.05 SOL |
| GO 6h n / med / PnL | 226 / −55.2% / −5.1521 | **283 / −49.0% / −5.6322** | +57 / +6.2 pp / −0.48 SOL |
| GO 24h n / med / PnL | 170 / −67.4% / −4.7955 | **207 / −65.5% / −5.2771** | +37 / +1.9 pp / −0.48 SOL |
| GO 72h n / med / PnL | 0 / — / — | **27 / −67.6% / −0.8629** | first cell |
| Passed-then-rugged | 33 | **41** | +8 |
| Rejected-then-ran ≥2× | 43 | **47** | +4 |

Median and total PnL stay negative. The first 72h GO cell has **zero** winners.

Bot-style **longest elapsed `ok` horizon** per GO: **n=302**, win 8.3%,
median **−59.1%**, mean −44.2%, worst −99.6%, best +965.1%, total **−6.6780 SOL**
(1h×19, 6h×76, 24h×180, 72h×27).

#### Cohort slices (1h `ok`)

| Slice | n | win % | median % | total PnL (SOL) |
|---|---|---|---|---|
| Pre-PM (≤ 15 Dec 21:40 UTC), remeasured | **255** | 13.7 | **−40.0** | **−3.7353** |
| NEW since PM only | **46** | 19.6 | **−19.5** | **−0.0548** |
| Full AM dump | **301** | 14.6 | **−38.2** | **−3.7901** |

6h NEW: n=27, median **−11.2%**, win **22.2%**, PnL **+0.3429 SOL** (small-n,
one large winner). 24h/72h NEW: n=0.

### Passed-then-rugged (GO then dead or ≤ −90% on an `ok` quote)

**41** mints (was 33 at PM).

### Rejected-then-ran ≥2× (any `ok` horizon)

**47** mints (was 43). By failing gate: `3_liquidity` 28, `4_holders` 8,
`1_authority` 5, `6_chase_impact` 3, `2_sell_sim` 2, `5_creator` 1.
Liquidity sub-reasons among the 28: `lp_lock` **16**, `pool_pair` **9**,
`order_pct_cap` **3**.

### Rejected coins — returns by failing gate (1h, `ok` only)

See `reject_outcomes` in `summary.json` / H1 in `hypotheses.json`. Liquidity priced
median **−3.6%** (n=1191) vs GO **−38.2%**. Sub-reasons: order_pct_cap −3.2%
(n=832); pool_pair −5.3% (n=204); lp_lock **−99.9%** (n=151).

## Gate / threshold / exit variants

Out-of-sample for anything invented at or before the v0.19 PM harvest is **only**
checks with `ts` after 2026-12-15 21:40:51 UTC (**499** checks, **49** GO).
Re-scoring an old tweak on that window is not a new trial. The four morning ideas
are new trials; their post-PM column is a temporal split of a first look, not a
later replication. Earlier ledger columns stay frozen in
[`../TWEAKS.md`](../TWEAKS.md).

### Earlier promising tweaks on the post-PM window

Baseline NEW 1h: n=46, median **−19.5%**, PnL **−0.0580 SOL** (0.05 notional).

| Variant | Post-PM n | Median % | Δ vs baseline | PnL (SOL) | Read |
|---|---|---|---|---|---|
| `max_order_pct_5` | 64 | **−8.7** | **+10.8** | −0.0864 | Δ held; book still loses; PnL worse than baseline |
| `max_order_pct_5_holders_20` | 31 | **−3.4** | **+16.1** | −0.0517 | Held Δ; tiny n |
| `sell_sim_5_order_5` | 62 | −7.5 | +12.0 | −0.0342 | Held |
| `holders_top10_20` | 13 | −7.8 | +11.7 | −0.0233 | Held, tiny n |
| `max_order_pct_5_impact_1` | 41 | −6.7 | **+12.8** | −0.1681 | Held |
| `max_order_pct_4` | 60 | −9.7 | **+9.8** | −0.0715 | First true OOS for v0.19 PM idea; Δ held |
| `max_order_pct_5_holders_25` | 44 | −4.4 | **+15.1** | +0.2831 | First true OOS; Δ held; rare positive PnL |
| `sell_sim_5_order_5_holders_20` | 31 | −3.4 | **+16.1** | −0.0517 | First true OOS; Δ held |
| `exit_sl40_else_24h` | 46 | −21.6 | **−2.1** | +0.0316 | Failed |
| `dexscreener_source_only` | 40 | −16.2 | +3.3 | +0.0805 | Held this window |
| `dex_only_max_order_5` | 57 | −6.7 | +12.8 | +0.0604 | Held (failed prior post-AM) |
| `rugcheck_source_only` | 6 | −47.9 | −28.4 | −0.1385 | Failed |

**Confidence on `max_order_pct_5`:** **low**. Δ **+10.8** continues a streak of
non-negative holdouts, but the absolute median is still negative, standardised PnL
is worse than baseline, and I = **67**. **Not promoted.** Soft post-PM baseline
(−19.5%) makes Δs look flattering. `max_order_pct_5_holders_25` shows the least-bad
PnL on this window but is a first-look OOS for a PM invention — still not promoted.

`ignore_gate_3_liquidity` still shows a large positive Δ and remains a partial
promotion. Excluded by the promotion rule.

### New AM ideas (4)

| Idea | Source | Full med / Δ (n) | Post-PM med / Δ (n) |
|---|---|---|---|
| `exit_always_72h` | first 72h ok quotes | −59.1 / −20.9 (302) | −21.6 / −2.1 (46) |
| `exit_prefer_longest_1h6h24h72h` | longest incl. 72h | −59.1 / −20.9 (302) | −21.6 / −2.1 (46) |
| `exit_sl40_else_72h` | extend sl40 family to 72h | −52.8 / −14.6 (301) | −21.6 / −2.1 (46) |
| `holders_near_miss_30_to_31` | INSIGHTS 30.8%/30.9% near misses | −38.1 / +0.1 (312) | −16.2 / +3.3 (50) |

None adopted. Post-PM still has no 72h GO quotes, so the exit rules mostly fall
back. `holders_near_miss_30_to_31` is partial (n_partial=11 full / 4 OOS).

Full tables: `variants.csv`, `variants_oos.csv`, [`../TWEAKS.md`](../TWEAKS.md).

## Hypotheses

### H1 — liquidity gate, remeasured

| Book | 1h n | median % |
|---|---|---|
| GO | 301 | **−38.2** |
| Liquidity rejects with an `ok` quote | 1191 | **−3.6** |
| … order_pct_cap | 832 | −3.2 |
| … lp_lock | 151 | **−99.9** |
| … pool_pair | 204 | −5.3 |

Same pattern. lp_lock ≈ −100%. Not inversion evidence.
**Claim tier: none. Confidence: low.**

### H2 — random-entry null, remeasured

Full dump: GO median **−38.5%** vs null **−5.4%** (Δ **−33.1** pp),
beat rate **30.7%** (n=300), sign-flip p(GO better)=**1.0**.
Post-PM only (n=45): GO **−21.2%** vs null **−4.0%**, beat rate **33.3%**,
p=**0.997**. GO picks still do worse than random same-feed peers.
**Claim tier: none.**

### H5 / H10 / H13 — prior records

Unchanged (`h5_results.json`, `h10_results.json`, `h13_results.json`). All failed
or did not clear their bars. **Claim tier: none.** Not counted in the 67
memecoin tweak trials.

### H8 — pump.fun suffix (remeasured)

Full GO 1h: suffix **−40.0%** (n=231) vs other **−28.6%** (n=70). Still not a clean
separator. **Claim tier: none.**

### H12 — token-unlock avoidance (NEW tested this morning)

Free DefiLlama emissions files + Yahoo `*-USD` daily. Pre-registered: >1% unlock,
±7 calendar days; IS before 2024-10-01; OOS from 2024-10-01. Fee line stated as
10 bps round-trip on inclusion flips. Script: `h12_token_unlock.py`.
Series: `h12_results.json`.

Panel requested 8; loaded **5** (aave, pendle, ethena, pyth, sei). Skipped without
replacement: arbitrum (Yahoo `ARB-USD` resolved to wrong asset), aptos / sui (404).

| Window | CAR[−7,+7] mean % (n) | Overlay baseline mean %/d | Overlay avoid gross | Lift pp/d |
|---|---|---|---|---|
| OOS 2024-10+ | **−2.07** (54) | −0.0503 | **+0.0015** | **+0.052** |
| OOS net 10 bp RT | — | −0.0503 | −0.0020 | +0.048 |
| IS before 2024-10 | +1.34 (32) | +0.4077 | +0.3686 | **−0.039** |

OOS direction partly matches the published unlock drag, and the gross overlay
beats a losing baseline, but the **IS overlay hurt**, the panel is tiny versus
Animoca’s 89 tokens, and the DefiLlama file is **as-of today** (material schedule
look-ahead). **Not a claim. Claim tier: none. Confidence: low.** Not counted in
the 67 paper-gate trials.

### Still queued

H3, H4, H6, H7, H9, H11, H14. H9 (CFTC hedging pressure) is a reasonable next free
commodity candidate. Other blockers unchanged: no free licence-clean EUA futures,
no early-transaction graph, Yahoo continuous rolls that contaminate commodity skew,
SolRPDS needing PIT gate reconstruction.

## External historical backtest (attached)

`sources/backtest-2026-12-16-RESULTS.md`: `pumpfun_graduates__last7d`. GO 24h
median **−95.8%** (n=18) vs all **−96.4%** (n=26). Sell-sim and holders unavailable
point-in-time. DSR of 24h GO per-trade Sharpe deflated by 8 ratios: **0.0**.

## Status (honest)

- First **72h** GO cell: n=27, win **0%**, median **−67.6%**. Holding longer does
  not help on this sample.
- 1h median improved slightly vs PM (−40.0% → **−38.2%**) while total PnL stayed
  near −3.8 SOL as the book grew. 6h median less negative (−55.2% → **−49.0%**).
- `max_order_pct_5` and several combos keep positive Δ on the post-PM window;
  absolute books still lose. Soft −19.5% baseline. **Low confidence. Not a change
  to the live limits.**
- Four new AM ideas: none adopted. 72h exits worse than 1h baseline.
- H12 unlock overlay: OOS gross lift, IS hurt, look-ahead caveat. No claim.
- H2 full-sample and post-PM both say GO loses to random priced peers.
- Fees beyond the sell-sim cap, priority fees, slippage, and unreliable memecoin
  Jupiter quotes remain open. Package code unchanged at **alphalab 0.15.1**.
- Reproduce: `python3 analyze_paper_dump.py` in this directory.
  H12: `python3 h12_token_unlock.py`. Ledger: [`../TWEAKS.md`](../TWEAKS.md).

## Caveats (open)

- Small samples on the post-PM window (49 GO / 1h n=46) and on GO 72h (n=27).
- I = **67** overlapping trials; √(2 log 67) ≈ **2.90**. Multiple testing and
  overfitting will manufacture flattering Δs.
- Look-ahead: DefiLlama emissions as-of today for H12; temporal splits of
  first-look ideas are not later replications.
- Fees / slippage incomplete; memecoin Jupiter quotes are a poor execution model.
- Yahoo spot artefacts and wrong-ticker skips for H12.
- Gate 5 still has no creator-history source. Almost every GO is size-halved.
