# v0.18 — grok-preflight paper trading (AM, 14 Dec 2026)

*Research output, not advice. This repo is an alpha research lab, not a trading system.
Nothing here places orders.*

**Claim tier: none.** Paper P&L on GO buys remains negative at every priced horizon,
including the first **24h** cell (n=27, win **0%**, median **−67.3%**).
**Nothing here is evidence of alpha.** This is the **AM** run for 2026-12-14
(Europe/London). Cumulative tweak trials: **50** (42 prior through v0.17 PM + 8 new).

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

**This snapshot (AM).** Source of truth is `sources/paper-db-dump.sql.gz` (SHA-256
`5008420c1bbb7cdb520d36a3de566459be7b4922e615490c6eafefc265381b7e`),
max `checks.ts` **2026-12-14 09:39:18 UTC**. Tables: **2144** `checks`, **2145**
`signals`, **8576** `outcomes`. Dump stored gzipped (pre-commit large-file cap).
Figures recomputed by `analyze_paper_dump.py`.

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

| | v0.17 PM (21:45 UTC 13 Dec) | v0.18 AM (09:39 UTC 14 Dec) |
|---|---|---|
| Coins checked | **929** | **2144** |
| GO | **68** | **111** |
| Rejected by a gate | **810** | **1908** |
| Infra failures | **51** | **125** |
| GO rate of judged (`go/(go+reject)`) | **7.7%** | **5.5%** |
| New checks since v0.17 PM | — | **1216** (43 GO) |

### NO-GO by failing gate

| Gate | Rejects |
|---|---|
| 2_sell_sim | 837 |
| 3_liquidity | 697 |
| 1_authority | 276 |
| 4_holders | 47 |
| 6_chase_impact | 46 |
| 5_creator | 3 |
| 3_liquidity_recheck | 2 |

### Infra failures by gate

| Gate | Infra |
|---|---|
| 3_liquidity | 82 |
| 1_authority | 24 |
| 4_holders | 18 |
| 3_liquidity_recheck | 1 |

Sell-sim still leads. Of 837 sell-sim rejects, **756** are `jupiter: NO_ROUTES_FOUND`
(**754** RugCheck-new). DexScreener among checked: 88 GO / 133 reject / 30 infra;
RugCheck: 23 GO / 1775 reject / 95 infra.

Bot status report (`sources/paper-report-2026-12-14.txt`, last check ~09:10 GMT):
2092 / 107 / 1867 / 118 — slightly behind this dump; **dump is authoritative**.

## Outcome metrics (recomputed)

### Outcome row statuses by horizon (all mints)

| Horizon | ok | dead | no_position | pending |
|---|---|---|---|---|
| 1h | **929** | **768** | **358** | **89** |
| 6h | **721** | **607** | **358** | **458** |
| 24h | **150** | **80** | **358** | **1556** |
| 72h | 0 | 0 | 358 | **1786** |

Overall: `ok` 1800, `dead` 1455, `no_position` 1432, `pending` 3889.

### GO — primary cells (`ok` only)

| Horizon | n | win rate | median % | mean % | worst % | best % | total PnL (SOL) | pending | dead |
|---|---|---|---|---|---|---|---|---|---|
| 1h | **101** | 9.9% | **−44.7** | −33.6 | −97.1 | +728.2 | **−1.6980** | 9 | **1** |
| 6h | **85** | 5.9% | **−62.8** | −52.6 | −97.3 | +218.6 | **−2.2354** | 26 | 0 |
| 24h | **27** | **0.0%** | **−67.3** | −61.1 | −97.4 | −11.5 | **−0.8252** | 84 | 0 |
| 72h | 0 | — | — | — | — | — | — | 111 | 0 |

Bot-style **longest elapsed `ok` horizon** per GO (1h/6h/24h mix): **n=102**,
win 4.9%, median **−63.6%**, mean −46.9%, worst −97.4%, best +728.2%,
total **−2.3914 SOL** (horizons used: 1h×17, 6h×58, 24h×27).

#### Cohort slices (1h `ok`)

| Slice | n | win % | median % | total PnL (SOL) |
|---|---|---|---|---|
| Pre-PM (≤ 13 Dec 21:45 UTC), remeasured | **67** | 9.0 | **−41.3** | **−1.3423** |
| NEW since v0.17 PM only | **34** | 11.8 | **−49.3** | **−0.3557** |
| Full AM dump | **101** | 9.9 | **−44.7** | **−1.6980** |

6h NEW: n=17, win **0.0%**, median **−50.2%**, PnL **−0.4325 SOL**.
24h NEW: n=0 (still pending on post-PM GOs).
**First 24h GO cell exists on the pre-PM cohort only** (n=27, all losers so far).

### Passed-then-rugged (GO then dead or ≤ −90% on an `ok` quote)

**13** mints (was 5 at v0.17 PM). Primary 1h cell still **excludes** the one GO `dead`
row; it is counted here (`dead_count=1` at 1h).

### Rejected-then-ran ≥2× (any `ok` horizon)

**22** mints (was 4 at v0.17 PM). By failing gate: `3_liquidity` 14, `4_holders` 4,
`2_sell_sim` 2, `6_chase_impact` 1, `1_authority` 1. Liquidity sub-reasons among the
14: `lp_lock` 8, `pool_pair` 5, `order_pct_cap` **1** (matches INSIGHTS: depth near-miss
is rare among runners).

### Rejected coins — returns by failing gate (1h, `ok` only)

| Failing gate | checks | n (1h ok) | median % | win % | dead (1h) | no_position (1h) | pending (1h) |
|---|---|---|---|---|---|---|---|
| 1_authority | 276 | 2 | +52.7 | 100.0 | 2 | 271 | 1 |
| 2_sell_sim | 837 | 50 | −99.5 | 8.0 | **682** | 63 | 42 |
| 3_liquidity | 697 | 593 | −3.5 | 4.4 | 75 | 0 | 29 |
| 4_holders | 47 | 41 | −49.1 | 22.0 | 4 | 0 | 2 |
| 6_chase_impact | 46 | 46 | −46.0 | 6.5 | 0 | 0 | 0 |
| 5_creator | 3 | 3 | −100.0 | 0.0 | 0 | 0 | 0 |

Machine-readable: `summary.json`, `funnel.csv`, `outcomes.csv`, `variants.csv`,
`variants_oos.csv`, `hypotheses.json`. Cumulative ledger: [`../TWEAKS.md`](../TWEAKS.md).

## Gate / threshold / exit variants

### (a) Prior AM promising — true OOS on post-PM checks (`ts` after 21:45:04 UTC 13 Dec)

28 AM variants re-run on the **1216** post-PM checks (43 recorded GOs). Baseline NEW
1h: n=34, median **−49.3%**, PnL **−0.3557 SOL**.

| Variant | AM Δmed (1h) | OOS post-PM Δmed (1h) | Held OOS? | Note |
|---|---|---|---|---|
| `max_order_pct_5` | +6.5 | **+21.3** (med −28.0, n=50) | **yes** | Still negative abs. median |
| `max_order_pct_3` | +2.1 | **+10.4** | **yes** | Same story, milder |
| `holders_top10_20` | +2.6 | **+28.5** (n small) | **yes** | Tiny n |
| `sell_sim_max_loss_5` | +0.2 | **0.0** | borderline | Identical to NEW baseline |
| `max_impact_pct_1` | +5.0 | **−1.6** | **no** | Failed again |
| `ignore_gate_3_liquidity` | +18.6 | +45.4 | yes* | *Partial*; not usable |

**Confidence on `max_order_pct_5`:** still **low**. Second consecutive calendar holdout
kept a positive Δ median, but absolute median ≈ −28%, fees/slippage incomplete, and it
is one of **50** cumulative trials (expected max noise Sharpe ~√(2 log 50) ≈ 2.80).
**Not promoted.**

### (b) Prior PM ideas — first true calendar OOS

| Idea | PM Δmed | OOS post-PM Δmed | Held? |
|---|---|---|---|
| `max_order_pct_5_holders_20` | +26.9 | **+30.8** (med −18.5, n=22) | **yes** |
| `max_order_pct_5_impact_1` | +23.8 | **+21.9** | **yes** |
| `sell_sim_5_order_5` | +17.3 | **+21.3** | **yes** |
| `max_order_pct_3_impact_1` | +18.2 | **+3.8** | **yes** (weak) |
| `dexscreener_source_only` | +7.3 | **−1.5** | **no** |
| Exit TP/SL / prefer-6h | ≤0 | ≤0 | was_not_better_PM |

Best in-sample on the full AM dump among partial=0 variants:
`max_order_pct_5_holders_20` (1h med **−15.2%**, Δ +29.5, n=68). Absolute median still
negative; OOS PnL at 0.05 notional was slightly positive (**+0.1066 SOL** on n=22) —
**do not promote** on one small holdout among 50 trials.

### (c) New AM ideas (8) — same-morning exploration, not a discovery holdout

Sources: INSIGHTS 2026-12-14 (LP-lock vs depth near-miss), H1/H2 mechanisms, first 24h quotes.

| Idea | Full 1h med / Δ | post-PM 1h med / Δ | Read |
|---|---|---|---|
| `promote_order_near_miss_2_to_5` | ≈ `max_order_pct_5` | −28.0 / +21.3 | Same effective set as order=5 on this dump |
| `max_order_pct_8` | better Δ | −24.8 / +24.5 | Ladder extension; still negative |
| `holders_top10_25` | mild | −39.7 / +9.6 | Between 20 and 30 |
| `pool_quote_usd_min_1000` | worse | −63.0 / −13.7 | Depth floor on GO **hurt** median |
| `chase_nonpositive` | mild | −45.5 / +3.8 | Most GOs already ≤0 chase |
| `dex_only_max_order_5` | mild | −46.7 / +2.6 | Combo; weak |
| `max_order_5_holders_20_chase0` | tiny n | −20.8 / +28.5 (n=6) | Underpowered |
| `exit_prefer_longest_1h6h24h` | ≤ baseline | −50.7 / −1.4 | Longer marks worse |

Full tables: `variants.csv`, `variants_oos.csv`, [`../TWEAKS.md`](../TWEAKS.md).

## Hypotheses H1–H14

Logged in `CARDS.md` / `hypotheses.json` / `JOURNAL.md` (deduped — none were present
before). **Tested (partial, free paper.db only):** H1, H2. **Queued:** H3–H14 with reasons.

### H1 — Liquidity-gate inversion audit (partial)

Same Jupiter executable quotes for GO vs liquidity rejects (percent returns).

| Book | checks | 1h n | median % | win % |
|---|---|---|---|---|
| GO | 111 | 101 | **−44.7** | 9.9 |
| Liquidity rejects (all, incl. recheck) | 699 | 595 | **−3.5** | 4.4 |
| … order_pct_cap | 493 | 420 | −3.2 | 1.2 |
| … lp_lock | 98 | 73 | **−99.8** | 11.0 |
| … pool_pair | 107 | 101 | −4.5 | 12.9 |

**Verdict:** liquidity rejects with an `ok` quote look less negative than GO on median,
but that is **not** evidence the gate is inverted — selection into the priced subset,
0.1 vs 0.05 SOL notionals, and hard-fail sub-reasons (lp_lock ≈ −100%) dominate.
Capacity-adjusted holdout still required. **Claim tier: none. Confidence: low.**

### H2 — Random-entry null (partial)

For each GO with 1h `ok`, draw up to 5 random checked mints with 1h `ok` in a
30-minute window (seed 20261214). GO median **−44.7%** vs null **−5.1%**
(Δ **−39.6** pp). GO beat its local null median only **25.7%** of the time
(n=101). Sign-flip permutation p(GO better)=**1.0** (GO is worse). Age/run-up arm
still queued (needs `pairCreatedAt`). **Claim tier: none.**

## External historical backtest (attached, not this paper.db)

`sources/backtest-2026-12-14-RESULTS.md`: `pumpfun_graduates__last7d`, T = graduation
+ 5 min, 24h net after fee/slippage at 0.1 SOL. Headline: GO median **−95.2%** (n=22)
vs all **−95.2%** (n=26); GO fell 90%+ **63.6%**; DSR of 24h GO Sharpe **0.0**.
Sell-sim and holders unavailable PIT.

## Status (honest)

- Book is **more negative** than v0.17 PM on 1h (median −37.5% → −44.7%; PnL −1.05 → −1.70 SOL)
  and 6h (−51.7% → −62.8%).
- **First 24h GO cell:** n=27, win **0%**, median **−67.3%** — no GO has a positive 24h
  mark yet in this dump.
- `max_order_pct_5` held a second calendar OOS Δ median; PM combo
  `max_order_pct_5_holders_20` also held on post-PM — both remain losing books on
  absolute median. **Confidence low; not recommendations.**
- H2: GO underperforms random priced peers on 1h median — filter is not adding
  executable edge on this metric.
- Dead rows, fees beyond sell-sim, priority fees, slippage, and unreliable memecoin /
  Jupiter quotes remain open. Package code unchanged at **alphalab 0.15.1**.
- Reproduce: `python3 analyze_paper_dump.py` in this directory.

## Caveats (open)

- Gate 5 still has no creator-history source — every GO is size-halved.
- Infra (125, 5.8% of checks) must stay out of gate reject stats.
- Liquidity rejects running ≥2× grew to 15 — mostly LP-lock / pool-pair hard fails,
  not depth-cap near-misses (INSIGHTS).
- Next harvest: more 24h/72h separation; replicate order/holders combos on a **later**
  window before any claim stronger than “weak OOS-consistent curiosity”.
