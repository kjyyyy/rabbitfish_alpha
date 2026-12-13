# v0.17 — grok-preflight paper trading (AM + PM, 13 Dec 2026)

*Research output, not advice. This repo is an alpha research lab, not a trading system.
Nothing here places orders.*

**Claim tier: none.** Paper P&L on GO buys remains negative at every priced horizon.
The sample is still small (tens of GO positions with quotes). **Nothing here is evidence
of alpha.** Folder updated **in place** for the PM dump; AM figures are kept for
comparison. Cumulative tweak trials: **42** (28 AM + 14 new PM).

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

**This snapshot (PM).** Source of truth is `sources/paper-db-dump.sql` (SHA-256
`ac63d5ce0baf2eef729ac132b0982b2eb20a7ca5ad9bfff5ac6804f94bba93a1`),
max `checks.ts` **2026-12-13 21:45:04 UTC**. Tables: **929** `checks`, **930**
`signals`, **3716** `outcomes`. AM dump preserved as `sources/paper-db-dump-am.sql`
(SHA-256 `73792b5632f665758d05394c05bf1c096f1102ed2cc857b5409294ffe5cca638`,
max check **09:17:19 UTC**). Figures recomputed by `analyze_paper_dump.py`.

### How pending / dead / no_position are handled

| Status | Meaning in this dump | Primary metrics | Sensitivity |
|---|---|---|---|
| `ok` | Jupiter sell quote returned a value | **Included**: `ret_pct = 100*(value_sol − size_sol)/size_sol` | — |
| `pending` | Horizon not yet priced | **Excluded** from n and returns | counted separately |
| `dead` | No sell route at the horizon | **Excluded** from primary cells; counted in `dead_count`; GO dead also counts as **passed-then-rugged** | optional cell treats as **−100%** / `−size_sol` |
| `no_position` | No paper position for that mint | **Excluded** | common on authority rejects |

Reject rows store a **0.1 SOL** counterfactual `size_sol`; GO rows are **0.05 SOL**.
Return **percentages** are comparable; variant PnL is standardised to 0.05 SOL notional.

## AM vs PM funnel (recomputed)

| | AM dump (09:17 UTC) | PM dump (21:45 UTC) |
|---|---|---|
| Coins checked | **266** | **929** |
| GO | **27** | **68** |
| Rejected by a gate | **228** | **810** |
| Infra failures | **11** | **51** |
| GO rate of judged (`go/(go+reject)`) | **10.6%** | **7.7%** |
| New checks since AM | — | **663** (41 GO) |

### NO-GO by failing gate (PM rejects)

| Gate | Rejects |
|---|---|
| 2_sell_sim | 351 |
| 3_liquidity | 318 |
| 1_authority | 98 |
| 4_holders | 22 |
| 6_chase_impact | 20 |
| 3_liquidity_recheck | 1 |
| 5_creator | 0 |
| 7_freshness | 0 |

### Infra failures by gate (PM)

| Gate | Infra |
|---|---|
| 3_liquidity | 28 |
| 1_authority | 12 |
| 4_holders | 10 |
| 3_liquidity_recheck | 1 |

Sell-sim now leads liquidity. Of 351 sell-sim rejects, **316** are
`jupiter: NO_ROUTES_FOUND` (**314** RugCheck-new). DexScreener among checked:
59 GO / 81 reject / 20 infra; RugCheck: 9 GO / 729 reject / 31 infra.

## Outcome metrics (recomputed, PM dump)

### Outcome row statuses by horizon (all mints)

| Horizon | ok | dead | no_position | pending |
|---|---|---|---|---|
| 1h | **395** | **269** | **134** | **131** |
| 6h | **259** | **157** | **134** | **379** |
| 24h | 0 | 0 | 134 | 795 |
| 72h | 0 | 0 | 134 | 795 |

Overall: `ok` 654, `dead` 426, `no_position` 536, `pending` 2100.

### GO — primary cells (`ok` only)

| Horizon | n | win rate | median % | mean % | worst % | best % | total PnL (SOL) | pending | dead |
|---|---|---|---|---|---|---|---|---|---|
| 1h | **59** | 10.2% | **−37.5** | −35.7 | −97.1 | +135.8 | **−1.0525** | 8 | **1** |
| 6h | **45** | 8.9% | **−51.7** | −51.0 | −97.3 | +18.2 | **−1.1484** | 23 | 0 |
| 24h | 0 | — | — | — | — | — | — | 68 | 0 |
| 72h | 0 | — | — | — | — | — | — | 68 | 0 |

Bot-style **longest elapsed `ok` horizon** per GO (1h/6h mix): **n=60**,
win 10.0%, median **−51.5%**, mean −46.2%, worst −97.3%, best +135.8%,
total **−1.3855 SOL**.

#### AM vs PM GO 1h (and remeasured AM cohort)

| Slice | n (1h ok) | win % | median % | total PnL (SOL) |
|---|---|---|---|---|
| AM harvest (at AM dump time) | **25** | 8.0 | **−22.9** | **−0.4537** |
| AM GO cohort, quotes remeasured on PM dump | **27** | 7.4 | **−24.6** | **−0.5210** |
| NEW since AM only | **32** | 12.5 | **−40.1** | **−0.5315** |
| Full PM | **59** | 10.2 | **−37.5** | **−1.0525** |

6h NEW: n=18, win 11.1%, median **−50.3%**, PnL **−0.4769 SOL**.
6h full: n=45, median **−51.7%**, PnL **−1.1484 SOL**.
**24h / 72h still all pending** on GO mints.

### Passed-then-rugged (GO then dead or ≤ −90% on an `ok` quote)

**5** mints:

| Mint (prefix) | Horizon | Kind | ret % |
|---|---|---|---|
| `9gpUapKi…pump` | 1h | ok ≤ −90 | −90.3 |
| `79sQTKMA…pump` | 1h | ok ≤ −90 | −97.1 |
| `5By9EQgN…pump` | 6h | ok ≤ −90 | −94.7 |
| `3nTy3NxP…pump` | 1h | **dead** (no route) | (−100 sens.) |
| `6axQz4Rw…1tUo` | 6h | ok ≤ −90 | −90.1 |

Primary 1h cell still **excludes** the one GO `dead` row; it is counted here and in
`dead_count=1`. Treating GO 1h dead as −100% moves the 1h cell to n=60,
median −38.4% (`exit_dead_1h_as_m100` / sensitivity).

### Rejected coins — returns by failing gate (1h, `ok` only)

| Failing gate | checks | n (1h ok) | median % | win % | dead (1h) | no_position (1h) | pending (1h) |
|---|---|---|---|---|---|---|---|
| 1_authority | 98 | 0 | — | — | 0 | 97 | 1 |
| 2_sell_sim | 351 | 23 | −99.9 | 0.0 | **241** | 25 | 62 |
| 3_liquidity | 318 | 251 | −3.4 | 4.8 | 23 | 0 | 44 |
| 4_holders | 22 | 19 | −46.2 | 10.5 | 2 | 0 | 1 |
| 6_chase_impact | 20 | 17 | −66.0 | 0.0 | 0 | 0 | 3 |

**Rejected-then-ran ≥2×** (any `ok` horizon): **4** mints, all failed **3_liquidity**
(max multiples 6.69×, 4.21×, 3.21×, 2.03×). Still thin evidence a gate is systematically
blocking runners, but the count rose from 1 (AM) to 4 (PM), all liquidity.

Machine-readable: `summary.json`, `funnel.csv`, `outcomes.csv`, `variants.csv`,
`variants_oos.csv`. Cumulative ledger: [`../TWEAKS.md`](../TWEAKS.md).

## Bot status report vs dump

Attached `sources/paper-report-2026-12-13.txt` is still the **AM** cut (~09:00 GMT,
261/25/226/10). No refreshed PM bot report was provided; the **PM dump is
authoritative**. AM dump vs that bot report was reconciled in the morning harvest
(bot headline n=20 reproduced exactly).

## Gate / threshold / exit variants

### (a) AM cohort — true OOS on NEW checks (`ts` after 09:17:19 UTC)

28 AM variants re-run on the **663** post-AM checks (41 recorded GOs). Baseline NEW
1h: n=32, median **−40.1%**, PnL **−0.5315 SOL**.

AM tweaks that had Δ median &gt; 0 in the morning:

| Variant | AM Δmed (1h) | OOS NEW Δmed (1h) | Held OOS? | Note |
|---|---|---|---|---|
| `max_order_pct_5` | +6.5 | **+17.5** (med −22.6, n=46) | **yes** | Still deeply negative abs. median |
| `max_order_pct_3` | +2.1 | **+13.3** (med −26.8, n=40) | **yes** | Same story, milder |
| `holders_top10_20` | +2.6 | **+9.9** (med −30.2, n=9) | **yes** | Tiny n |
| `max_impact_pct_1` | +5.0 | **−19.0** (med −59.1, n=15) | **no** | Failed OOS |
| `sell_sim_max_loss_5` | +0.2 | **0.0** | borderline | Identical to NEW baseline |
| `ignore_gate_3_liquidity` | +18.6 | +36.1 | yes* | *Partial* (later gates unrun); PnL much worse — not usable |

**Confidence on `max_order_pct_5`:** low. It beat NEW baseline on median and held the
AM direction, but absolute median is still ~−23%, n is tens, fees/slippage incomplete,
and it is one of **42** cumulative trials (expected max noise Sharpe ~√(2 log 42) ≈ 2.73).
**Not promoted** — labelled **weak OOS-consistent curiosity** only.

### (b) New PM ideas (14) — same-day exploration, not a discovery holdout

Invented at PM time with the full dump visible; the NEW split for these is a **same-day
cohort split**, not true out-of-sample. Sources: exit scaffolding, sizing, DexScreener
feed finding (INSIGHTS), and combos of AM-leading levers.

| Idea | Full 1h med / Δ | NEW 1h med / Δ | Read |
|---|---|---|---|
| `max_order_pct_5_holders_20` | −10.6 / +26.9 | −15.9 / +24.2 | Best in-sample combo; **not** OOS-validated |
| `max_order_pct_5_impact_1` | −13.7 / +23.8 | −19.7 / +20.4 | Combo of AM leaders; impact alone failed true OOS |
| `dexscreener_source_only` | −30.2 / +7.3 | −34.7 / +5.4 | Mild; still negative |
| Exit rules (TP/SL / hold 6h) | all ≤ baseline | all ≤ baseline | **Holding longer or TP/SL on 1h prints did not help** |
| `tight_order1_impact1_holders20` | −73.9 / −36.4 | −73.9 / −33.8 | Too few GOs (n=2) |

Full tables: `variants.csv`, `variants_oos.csv`, [`../TWEAKS.md`](../TWEAKS.md).

## External historical backtest (attached, not this paper.db)

`sources/backtest-2026-12-13-RESULTS.md` / `results.json` /
`pumpfun_graduates__last7d.coins.csv`: point-in-time `pumpfun_graduates` grid,
T = graduation + 5 min, 24h net after fee/slippage at 0.1 SOL. Headline:
GO median **−95.0%** (n=20) vs all **−95.0%** (n=24); GO fell 90%+ **70%**;
DSR of 24h GO Sharpe **0.0**. Sell-sim and holders unavailable PIT. Prior that
graduates are brutal at 24h — not a substitute for paper outcomes.

## Status (honest)

- Early paper P&L is **more negative** than the AM harvest on the growing book
  (1h median −22.9% → −37.5%; PnL −0.45 → −1.05 SOL).
- NEW-since-AM GO 1h median (−40.1%) is worse than the AM cohort remeasured (−24.6%).
- **24h/72h still pending**; do not read 1h/6h as the strategy’s terminal P&L.
- `max_order_pct_5` held a true OOS median edge vs baseline but remains a losing book —
  **confidence low; not a recommendation**.
- New combos look better in-sample; they have **not** cleared a future holdout.
- Dead rows are reported (269 at 1h overall; 1 on a GO mint). Primary cells exclude them;
  rugged counts include GO-dead.
- Fees beyond sell-sim, priority fees, slippage, and unreliable memecoin / Jupiter quotes
  remain open. Package code unchanged at **alphalab 0.15.1**.
- Reproduce: `python3 analyze_paper_dump.py` in this directory.

## Caveats (open)

- Gate 5 still has no creator-history source — every GO is size-halved.
- Infra (51, 5.5% of checks) must stay out of gate reject stats.
- Four liquidity rejects later ran ≥2× — watch whether that rate grows.
- Next harvest: 24h/72h separation of GO vs reject; replicate `max_order_pct_5` on a
  **later** window before any claim stronger than “weak curiosity”.
