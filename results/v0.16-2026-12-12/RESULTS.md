# v0.16 — grok-preflight opening night (Solana memecoin paper trading)

*Research output, not advice. This repo is an alpha research lab, not a trading system.
Nothing here places orders.*

**Claim tier: none.** There is no P&L, no outcome-priced GO book, and no evidence of alpha.
The sample is a few dozen coins on the first evening of a paper run.

## What was tested, and how

**Strategy.** `grok-preflight` is a 7-gate GO/NO-GO safety filter for Solana memecoins
(pass/fail only; any error counts as NO):

| # | Gate | Role |
|---|---|---|
| 1 | authority | mint/freeze authorities and dangerous extensions |
| 2 | sell sim | Jupiter buy→sell round-trip must route within loss cap |
| 3 | liquidity | real quote-side pool depth, LP lock/burn, order size vs pool |
| 4 | holders | concentration after merging same-funder wallets |
| 5 | creator | creator history (absent → size ×0.5, not a hard NO) |
| 6 | chase / impact | price move since signal and buy impact |
| 7 | freshness | data age inside the freshness window |

**Paper harness.** Started 2026-12-12 around 23:00 GMT on Helius RPC. Signals from
DexScreener latest token profiles and RugCheck `new_tokens`, polled every ~2 minutes.
Paper size 0.1 SOL, halved for DLMM pools and again when creator history is missing.
Outcomes are Jupiter sell quotes at +1h / +6h / +24h / +72h; no route counts as dead.
First +24h outcomes land on 2026-12-13.

**This snapshot.** Source of truth is the SQLite dump in
`sources/paper-db-dump.sql` (SHA-256 `6f9d3d29e1446d0f172817cbb71fe2b9b8c56c59fdc573871f6e2cd2e9a6fd8a`),
taken at **2026-12-12 23:44:08 UTC** (max `checks.ts`). Tables: 70 `checks`, 71 `signals`,
280 `outcomes`. Figures below were recomputed from that dump; they are not copied from the
bot's earlier status report.

## Funnel (recomputed from the dump)

| | count |
|---|---|
| Coins checked | **70** |
| GO | **8** |
| Rejected by a gate | **56** |
| Infra failures (timeouts / RPC errors; kept out of gate stats) | **6** |
| GO rate of coins a gate actually judged (`go / (go + reject)`) | **12.5%** |

### NO-GO by failing gate (rejects only)

| Gate | Rejects |
|---|---|
| 3_liquidity | 29 |
| 2_sell_sim | 18 |
| 4_holders | 6 |
| 1_authority | 2 |
| 6_chase_impact | 1 |
| 5_creator | 0 |
| 7_freshness | 0 |

### Infra failures by gate

| Gate | Infra |
|---|---|
| 4_holders | 5 |
| 3_liquidity_recheck | 1 |

Liquidity and sell-sim dominate rejections. Of the 18 sell-sim rejects, **16** are
`jupiter: NO_ROUTES_FOUND`, and all 16 are from the RugCheck `new_tokens` feed — brand-new
listings often have no Jupiter route yet. All **8** GOs came from DexScreener profiles
(DexScreener among checked: 8 GO / 19 reject / 6 infra; RugCheck: 0 GO / 37 reject).

Every GO paper size is **0.05 SOL** (base 0.1 × creator-history half). Gate 5 never hard-failed;
on every GO it recorded `no history: gate couldn't run, size x0.5`.

### Outcomes and P&L (nulls, not zeros pretending to be results)

| Metric | Value |
|---|---|
| Positions with a priced outcome | **0** |
| Paper P&L (SOL) | **null** (no priced outcomes) |
| Win rate / median % / worst % | **null** |
| Outcome rows pending | **268** |
| Outcome rows `no_position` | **12** (non-GO mints) |
| GO outcome rows pending (8 × 4 horizons) | **32** |
| Rejected-then-ran-2× / GO-then-fell-90% | **null** (horizons not elapsed) |

Machine-readable copy: `summary.json`, `funnel.csv`.

## Difference from the bot's 23:37 GMT status report

`sources/paper-report-2026-12-12.txt` and `sources/INSIGHTS.md` report an earlier cut
(~23:37 GMT, ~35 minutes in): **54** checked, **6** GO, **44** rejected, **4** infra,
GO rate of judged **12%**, pending outcomes **208**. The dump is ~7 minutes later and is
larger on every count. Directionally the same story (liquidity and sell-sim lead; no P&L);
do not mix the two snapshots.

| | INSIGHTS / paper-report (~23:37 GMT) | Dump (23:44:08 UTC) |
|---|---|---|
| Checked | 54 | 70 |
| GO | 6 | 8 |
| Rejected | 44 | 56 |
| Infra | 4 | 6 |
| GO rate (judged) | 12.0% | 12.5% |
| Liquidity rejects | 24 | 29 |
| Sell-sim rejects | 14 | 18 |
| Outcomes pending | 208 | 268 |

## Design findings (with evidence)

These are checker-engineering findings from the opening night, recorded in
`sources/INSIGHTS.md` and the checker commit log `sources/grok-preflight-gitlog.txt`.
They are not alpha.

1. **Live field shapes broke Gate 4 before any real coin could pass.** RugCheck sends
   `liquidityAAccount` / `liquidityBAccount` as objects, not strings; the original code crashed
   on every live coin. Lesson: validate shapes against live data before trusting a backtest
   (`INSIGHTS.md` finding 1; checker commits on 2026-12-12).
2. **RugCheck reports are cached for minutes** with no computed-at timestamp; one identical
   report spanned ~2+ minutes and was ~2% off Jupiter. Liquidity is now cross-checked against
   the live vault balance (reject if the vault holds >20% less than reported)
   (`INSIGHTS.md` finding 2; gitlog: vault cross-check in the "Fixes" commit).
3. **Decoy pools can outrank the real pool.** Example cited by the bot: an Orca pool with
   ~$12 of real quote and ~$5.5M of worthless "base" outranked WIF's ~$1.6M Raydium pool.
   Ranking now uses the non-coin side, paired with SOL / USDC / USDT only
   (`INSIGHTS.md` finding 3).
4. **Meteora DLMM ownership is not in RugCheck lock %.** DLMM position ownership is read
   on-chain; a check of 210 positions explained 98.9% of pool value. Paper size is halved for
   DLMM and depth/impact thresholds are stricter (gitlog: "Part A: Meteora DLMM…";
   `INSIGHTS.md` finding 4). This dump's GO set is pump.fun / pump.fun AMM only — no DLMM row
   appears in `gates_json` here.
5. **No-route answers are common on RugCheck-new.** Matches the dump: 16/18 sell-sim rejects
   are `NO_ROUTES_FOUND`, all RugCheck-sourced (`INSIGHTS.md` finding 5; gitlog: "Jupiter
   no-route is a rejection, not infra").
6. **Holder scans broke on Solana v1 transactions** until
   `maxSupportedTransactionVersion` was handled (gitlog: "first_funder: accept v1
   transactions"; infra rows in this dump still include `-32015` and public-RPC 429s).

## Status (honest)

- **No P&L. No outcome prices. No forward evidence.**
- **n = 70 checks on one evening** — too small for any rate, threshold, or gate calibration claim.
- **Nothing here is evidence of alpha.** A safety-filter funnel is not a return distribution.
- This lab's own crypto/futures review already says validation machinery ports and wide
  expression search does not (`docs/crypto-and-futures.md`,
  `docs/research/05-crypto-and-futures-alpha-fit.md`). A memecoin pre-buy filter is a
  *different* research object: instrumentation and leakage in the checker itself, then —
  only after outcomes exist — whether GO vs NO-GO separates +24h / +72h wealth.
- Package code is unchanged at **alphalab 0.15.1**. This folder is a research snapshot only.

## Caveats (open)

- Memecoin prices and reported liquidity are unreliable (wash trading, decoy pools, stale
  aggregator reports) — several design findings above are instances of that.
- Fees, priority fees, and slippage beyond the Jupiter sell-sim loss cap are **not** a full
  execution model; paper size is not a capacity claim.
- Gate 5 has no creator-history source yet, so every GO in this dump is size-halved by
  construction.
- DLMM ownership thresholds (creator ≤5%, top wallet ≤25%, top 3 ≤50%) are judgment calls,
  not calibrated (`INSIGHTS.md` open questions).
- Infra noise (Helius/public RPC 429, historical `-32015`) still contaminates holder checks.
- Open harvest questions (need elapsed outcomes): which gates block coins that later run 2×+;
  do GO coins later fall ≥90%?
