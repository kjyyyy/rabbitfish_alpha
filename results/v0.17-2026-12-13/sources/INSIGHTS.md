# Crypto Trading bot: grok-preflight insights (Solana memecoins)

The Crypto Trading bot keeps this file updated. The daily raw reports sit next to it as paper-report-YYYY-MM-DD.txt.
Code is in /workspace/grok-preflight (git history). Live data samples are in /workspace/grok-preflight-notes/. The paper database is /workspace/grok-preflight-paper/paper.db (SQLite).

## Setup
- **Strategy:** a 7-gate pre-buy safety filter: authority, sell sim, liquidity, holders, creator, chase/impact, freshness. Every gate is pass/fail with no scoring, and any error counts as NO.
- **Paper run:** started 2026-12-12 around 23:00 GMT, on Helius RPC. Signals come from DexScreener's latest token profiles and RugCheck new_tokens, polled every 2 minutes. Paper size is 0.1 SOL, halved for DLMM pools and again when there's no creator history.
- **Outcomes:** prices at +1h, +6h, +24h and +72h, priced with a Jupiter sell quote. No route counts as dead.
- **Tests:** 83, all passing.

## Findings so far (2026-12-12)
1. **The original code would have rejected every coin.** RugCheck sends `liquidityAAccount` and `liquidityBAccount` as objects, not strings, so Gate 4 crashed on every real coin. Lesson: check field shapes against live data before trusting a backtest.
2. **RugCheck reports are cached for minutes.** One identical report was served across about 2+ minutes, and its price was about 2% off Jupiter's. It has no computed-at timestamp, so liquidity is now cross-checked against the live vault balance (rejected if the vault holds >20% less than reported).
3. **Decoy pools can hide the real pool.** A fake pool stuffed with worthless tokens can outrank the real one. Live example: an Orca pool with $12 of real quote and $5.5M of "base" outranked WIF's $1.6M Raydium pool. Pools are now ranked by the side that isn't the coin, paired with SOL, USDC or USDT only.
4. **Concentrated liquidity:** RugCheck does report lock % for Meteora DAMM v2, Raydium CLMM and Orca, but not for Meteora DLMM. DLMM ownership is now read on-chain; a check of 210 positions explained 98.9% of the pool's value.
5. **No-route answers are common.** Brand-new RugCheck coins often have no Jupiter route yet, so that feed produces mostly sell-sim rejections. DexScreener signals are more tradable.
6. **Holder scans broke on newer transactions.** Solana's version-1 transactions broke them until maxSupportedTransactionVersion was handled.

## Paper numbers (refreshed 2026-12-13 09:15 GMT, about 10h in)
- Coins checked: 261 (54 at the first check). GO 25, rejected by a gate 226, infra failures 10 (3.8%).
- GO rate, of the coins a gate actually judged: 10.0%.
- NO-GO by gate: liquidity 96, sell sim 89, authority 23, holders 14, chase/impact 4.
- Infra failures: holders 6, liquidity 2, liquidity recheck 1, authority 1.
- P&L on GO buys (20 with an outcome): total -0.399 SOL, win rate 10%, median -27.7%, worst -90.3%. 563 outcome quotes pending.
- Rejected then ran 2x+: 1 (liquidity, 4.21x). GO then fell 90%+: 1.
- Signals: RugCheck new 187, DexScreener profiles 75.

## New findings (2026-12-13)
- Early paper P&L is negative: 2 of 20 GO buys won, median -27.7%, and one GO coin fell 90%+ (a leak signal, but the sample is small). Matches the backtests, where GO medians sat near -95% at 24h.
- Liquidity is the biggest rejecter (96), then sell sim (89), mostly "no Jupiter route" on brand-new RugCheck coins (see finding 5). The only 2x+ runner a gate blocked was a liquidity reject (1 coin), so no sign of a gate being too tight yet.
- Infra failures are low (3.8%), mostly holder scans.

## Open questions worth harvesting
- Which gate blocks coins that later run 2x or more? This is a sign the gate is too tight.
- Do GO coins later rug (fall 90% or more)? That would be a leak.
- The DLMM thresholds (creator ≤5%, top wallet ≤25%, top 3 ≤50%) are judgment calls, not calibrated.
- Gate 5 has no creator-history source, so every GO is halved.

## Backtest findings (2026-12-12)

Source: `/workspace/grok-preflight-paper/exports/backtests/2026-12-12/RESULTS.md`. 24h net returns, pumpfun_graduates, T = graduation + 5 min.

- pumpfun_graduates__week_2026-11-09: GO median -98.3% (n=19) vs all -98.4% (n=30); GO fell 90%+: +78.9%; gate blocking most 2x winners alone: 6_chase_impact (0).
- pumpfun_graduates__week_2026-11-16: GO median -95.2% (n=21) vs all -96.0% (n=30); GO fell 90%+: +66.7%; gate blocking most 2x winners alone: 6_chase_impact (1).
- pumpfun_graduates__week_2026-11-23: GO median -95.4% (n=19) vs all -97.2% (n=30); GO fell 90%+: +63.2%; gate blocking most 2x winners alone: 6_chase_impact (0).
- pumpfun_graduates__week_2026-11-30: GO median -96.2% (n=27) vs all -96.0% (n=30); GO fell 90%+: +92.6%; gate blocking most 2x winners alone: 3_liquidity (0).
- pumpfun_graduates__month_2026-09: GO median -98.3% (n=20) vs all -97.8% (n=30); GO fell 90%+: +70.0%; gate blocking most 2x winners alone: 3_liquidity (0).
- pumpfun_graduates__month_2026-10: GO median -92.7% (n=23) vs all -95.8% (n=30); GO fell 90%+: +56.5%; gate blocking most 2x winners alone: 6_chase_impact (0).
- pumpfun_graduates__month_2026-11: GO median -98.6% (n=21) vs all -97.8% (n=30); GO fell 90%+: +85.7%; gate blocking most 2x winners alone: 3_liquidity (0).
- Caveat: sell-sim and holder gates are unavailable point-in-time; samples are small (see CIs in RESULTS.md).

## Backtest findings (2026-12-13)

Source: `/workspace/grok-preflight-paper/exports/backtests/2026-12-13/RESULTS.md`. 24h net returns, pumpfun_graduates, T = graduation + 5 min.

- pumpfun_graduates__last7d: GO median -95.0% (n=20) vs all -95.0% (n=24); GO fell 90%+: +70.0%; gate blocking most 2x winners alone: 6_chase_impact (0).
- Caveat: sell-sim and holder gates are unavailable point-in-time; samples are small (see CIs in RESULTS.md).
