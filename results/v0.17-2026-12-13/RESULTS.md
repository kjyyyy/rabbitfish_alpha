# v0.17 — grok-preflight paper trading, first outcomes (~10h)

*Research output, not advice. This repo is an alpha research lab, not a trading system.
Nothing here places orders.*

**Claim tier: none.** Early paper P&L on GO buys is negative. The sample is still tiny
(tens of GO positions, one night + morning). **Nothing here is evidence of alpha**, and
the best in-sample gate tweak is an overfitting risk, not a promotion.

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

**This snapshot.** Source of truth is the SQLite dump in
`sources/paper-db-dump.sql` (SHA-256
`73792b5632f665758d05394c05bf1c096f1102ed2cc857b5409294ffe5cca638`),
taken with max `checks.ts` **2026-12-13 09:17:19 UTC**. Tables: **266** `checks`,
**268** `signals`, **1064** `outcomes`. Figures below were recomputed by
`analyze_paper_dump.py`; they are not copied from the bot status report.

### How pending / dead / no_position are handled

| Status | Meaning in this dump | Primary metrics | Sensitivity |
|---|---|---|---|
| `ok` | Jupiter sell quote returned a value | **Included**: `ret_pct = 100*(value_sol − size_sol)/size_sol` | — |
| `pending` | Horizon not yet priced | **Excluded** from n and returns | counted separately |
| `dead` | No sell route at the horizon | **Excluded** from primary cells; counted in `dead_count` | optional cell treats as **−100%** / `−size_sol` |
| `no_position` | No paper position for that mint | **Excluded** | common on authority rejects |

Reject rows store a **0.1 SOL** counterfactual `size_sol`; GO rows are **0.05 SOL**.
Return **percentages** are comparable; raw SOL sums are not mixed in variant PnL
(variants standardise to 0.05 SOL notional).

## Funnel (recomputed from the dump)

| | count |
|---|---|
| Coins checked | **266** |
| GO | **27** |
| Rejected by a gate | **228** |
| Infra failures (timeouts / RPC errors; kept out of gate stats) | **11** |
| GO rate of coins a gate actually judged (`go / (go + reject)`) | **10.6%** |

### NO-GO by failing gate (rejects only)

| Gate | Rejects |
|---|---|
| 3_liquidity | 97 |
| 2_sell_sim | 89 |
| 1_authority | 24 |
| 4_holders | 14 |
| 6_chase_impact | 4 |
| 5_creator | 0 |
| 7_freshness | 0 |

### Infra failures by gate

| Gate | Infra |
|---|---|
| 4_holders | 7 |
| 3_liquidity | 2 |
| 3_liquidity_recheck | 1 |
| 1_authority | 1 |

Liquidity and sell-sim still dominate. Of the 89 sell-sim rejects, **82** are
`jupiter: NO_ROUTES_FOUND` (nearly all RugCheck-new). DexScreener among checked:
25 GO / 44 reject / 10 infra; RugCheck: 2 GO / 184 reject / 1 infra.

## Outcome metrics (recomputed)

### GO — primary cells (`ok` only)

| Horizon | n | win rate | median % | mean % | worst % | best % | total PnL (SOL) | pending | dead |
|---|---|---|---|---|---|---|---|---|---|
| 1h | **25** | 8.0% | **−22.9** | −36.3 | −90.3 | +38.8 | **−0.4537** | 2 | 0 |
| 6h | **12** | 0.0% | **−55.2** | −53.7 | −90.3 | −14.8 | **−0.3225** | 15 | 0 |
| 24h | 0 | — | — | — | — | — | — | 27 | 0 |
| 72h | 0 | — | — | — | — | — | — | 27 | 0 |

Bot-style **longest elapsed `ok` horizon** per GO (mix of 1h and 6h): **n=25**,
win 8.0%, median **−30.2%**, mean −41.4%, worst −90.3%, best +38.8%,
total **−0.5178 SOL**.

**GO then fell ≥90%:** **1** mint (`9gpUapKi…pump`) at 1h (−90.3%). Safety-filter leak
candidate, but n=1.

Outcome row statuses overall: `pending` 545, `ok` 234, `no_position` 148, `dead` 137.
No GO mint has a `dead` row yet; dead rows are concentrated on sell-sim rejects
(still no Jupiter route at the horizon).

### Rejected coins — returns by failing gate (1h, `ok` only)

| Failing gate | checks | n (1h ok) | median % | win % | dead (1h) | no_position (1h) | pending (1h) |
|---|---|---|---|---|---|---|---|
| 1_authority | 24 | 0 | — | — | 0 | 24 | 0 |
| 2_sell_sim | 89 | 2 | −100.0 | 0.0 | **70** | 12 | 5 |
| 3_liquidity | 97 | 88 | −3.6 | 6.8 | 3 | 0 | 6 |
| 4_holders | 14 | 12 | −42.0 | 16.7 | 2 | 0 | 0 |
| 6_chase_impact | 4 | 4 | −52.6 | 0.0 | 0 | 0 | 0 |

**Rejected-then-ran ≥2×** (any `ok` horizon, `value_sol / size_sol ≥ 2`): **1** mint,
failed gate **3_liquidity**, max **4.21×** at 6h
(`9fHs9QZn…Hv8S2`). No sign yet that a gate is systematically blocking runners
(n=1).

Machine-readable copy: `summary.json`, `funnel.csv`, `outcomes.csv`, `variants.csv`.

## Difference from the bot's 09:15 GMT status report

`sources/paper-report-2026-12-13.txt` / `sources/INSIGHTS.md` are an earlier cut
(~09:00–09:15 GMT). The dump is ~17 minutes later on `max_check_ts` and is larger on
every funnel count. **Directionally the same story** (liquidity + sell-sim lead;
negative early GO P&L; one 2× reject; one ≥90% GO fall).

| | Bot report (~09:00–09:15) | Dump (max check 09:17:19 UTC) |
|---|---|---|
| Checked | 261 | **266** |
| GO | 25 | **27** |
| Rejected | 226 | **228** |
| Infra | 10 | **11** |
| GO rate (judged) | 10.0% | **10.6%** |
| Outcomes pending | 563 | **545** |
| GO P&L headline | n=20, −0.399 SOL, win 10%, med −27.7%, worst −90.3% | see below |

**Bot headline reproduced.** Using the first **20** GOs by check time that already had a
priced `ok` horizon, and taking each mint's **longest elapsed** `ok` horizon (8×1h +
12×6h), the dump yields: **n=20, total −0.399333 SOL, win 10.0%, median −27.7%,
worst −90.3%, best +38.8%** — matches the bot report. At dump time five more GOs have
a 1h quote, so dump primary 1h cell is **n=25, median −22.9%, total −0.4537 SOL,
win 8.0%**. Do not mix the two headlines without saying which set.

## Gate / threshold variants (same coins & horizons)

`analyze_paper_dump.py` replayed **28** variants against recorded `gates_json` metrics
and outcomes:

- **7** ignore-gate (treat that failing gate as pass — **partial**: later gates often
  never ran)
- **20** one-lever threshold grids: sell-sim loss cap {5,10,15,20}, max order % of pool
  {1,2,3,5}, holders top-10 {20,30,40,50}, max impact % {1,3,5,8}, max chase %
  {5,10,15,25}
- **1** baseline (recorded live Limits)

Hard fails (no Jupiter route, no pool, LP unlocked, live mint authority, missing
metrics) are **not** flipped by threshold relaxation.

### Baseline vs best honest (no partial promotions) on 1h `ok`

| | baseline | best partial=0 |
|---|---|---|
| Variant | live Limits | `max_order_pct_5` (order cap 2% → 5%) |
| n GO (replay) | 27 | 42 |
| n with 1h `ok` | 25 | 38 |
| median % | **−22.9** | **−16.4** |
| mean % | −36.3 | −18.6 |
| win rate | 8.0% | 10.5% |
| total PnL @ 0.05 SOL notional | −0.4537 | −0.3543 |
| Δ median / Δ PnL | — | +6.5 pp / +0.099 SOL |

**Confidence: very low.** Still deeply negative; n is tiny; this is the winner among
**28** in-sample tries on the same morning. Multiple-testing / overfitting risk is the
point — López de Prado's warning that ~20 iterations can manufacture a false edge
applies directly. **Do not promote a looser order cap from this.**

The raw median leader is `ignore_gate_3_liquidity` (median −4.3% on n=113) but it
promotes **97** rejects whose later gates were never evaluated and **worsens**
standardised total PnL to **−1.11 SOL**. That is not a usable policy result.

Full table: `variants.csv`.

## External historical backtest (attached, not this paper.db)

`sources/backtest-2026-12-13-RESULTS.md` / `results.json` is a **point-in-time**
`pumpfun_graduates` grid (`python -m preflight backtest-grid --last-days 7`), T =
graduation + 5 min, 24h net after fee/slippage at 0.1 SOL. Headline:
`pumpfun_graduates__last7d` GO median **−95.0%** (n=20) vs all **−95.0%** (n=24);
GO fell 90%+ **70%**; DSR of 24h GO Sharpe **0.0**. Sell-sim and holders are
**unavailable** PIT (assumed pass), so that GO set is looser than live paper.
It is a prior that memecoin graduates are brutal at 24h — **not** a substitute for the
paper outcomes above, and not evidence the live filter has edge.

## Status (honest)

- **Early paper P&L is negative** on every primary GO cell that has data.
- **n is tiny**; 24h/72h are still all pending.
- **28 variants on one sample** — any “best” tweak is an in-sample curiosity.
- Fees beyond the sell-sim loss cap, priority fees, and slippage are not a full
  execution model; memecoin quotes are unreliable (wash trading, decoy pools, stale
  aggregator reports — see `sources/INSIGHTS.md`).
- Survivorship: paper tracks what the feeds emitted; the attached graduates backtest
  already conditions on bonding-curve survival.
- Package code is unchanged at **alphalab 0.15.1**. This folder is a research snapshot
  only. Reproduce with `python3 analyze_paper_dump.py` in this directory.

## Caveats (open)

- Gate 5 still has no creator-history source — every GO is size-halved by construction.
- Reject counterfactuals use 0.1 SOL notional in the dump; compare **percent** returns
  across GO vs reject, or the script’s standardised 0.05 SOL variant PnL.
- Infra noise (holder RPC) is tracked separately and must stay out of gate stats.
- Open harvest questions: after +24h/+72h, do GO vs reject distributions separate;
  does any gate concentrate ≥2× runners beyond n=1; does the ≥90% GO leak recur.
