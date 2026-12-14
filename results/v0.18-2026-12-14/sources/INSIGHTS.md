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

## Paper numbers (refreshed 2026-12-14 09:15 GMT, about 34h in)
- Coins checked: 2,092 in total, 1,831 since the 13 Dec 09:00 GMT report (261 then). GO 107, rejected by a gate 1,867, infra failures 118 (5.6%).
- GO rate, of the coins a gate actually judged: 5.4% (10.0% on 13 Dec). About 4.8% for the 1,723 coins judged since yesterday.
- NO-GO by gate: sell sim 813, liquidity 687, authority 270, holders 46, chase/impact 46, creator 3, liquidity recheck 2.
- Liquidity rejections by reason: order over 2% of pool 487, no SOL/USDC/USDT-paired pool or unclear sides 104, LP not burned/locked 96, other 3.
- Sell-sim rejections by reason: 735 of 813 are Jupiter "no routes found".
- Infra failures: liquidity 76 (58 "no markets in report"), authority 23 (all "mint account not found"), holders 18 (mostly Helius 429s), liquidity recheck 1.
- P&L on GO buys (99 with an outcome): total -2.691 SOL, win rate 4.0% (4 wins), median -63.6%, worst -97.3%. Latest horizon reached is +6h for 60 of the 99, +24h for 25, +1h for 14.
- Rejected then ran 2x+: 22 in the list, 21 of them gate rejections: liquidity 14, holders 4, sell sim 2, chase/impact 1. The 22nd was an infra failure (holders, Helius 429), 7.81x. By liquidity reason: LP not burned/locked 8, no paired pool/unclear sides 5, order 2.4% of pool vs 2% cap 1.
- GO then fell 90%+: 13 (of 99 with an outcome). All 13 came from DexScreener profiles.
- Signals: RugCheck new 1,846, DexScreener profiles 247. GO by source: DexScreener 86, RugCheck 21. All 107 GOs are sized at 0.05 SOL (halved for no creator history).

## New findings (2026-12-13)
- Early paper P&L is negative: 2 of 20 GO buys won, median -27.7%, and one GO coin fell 90%+ (a leak signal, but the sample is small). Matches the backtests, where GO medians sat near -95% at 24h.
- Liquidity is the biggest rejecter (96), then sell sim (89), mostly "no Jupiter route" on brand-new RugCheck coins (see finding 5). The only 2x+ runner a gate blocked was a liquidity reject (1 coin), so no sign of a gate being too tight yet.
- Infra failures are low (3.8%), mostly holder scans.

## New findings (2026-12-14)
- **Liquidity gate now dominates the rejected-then-ran list (too-tight signal):** 14 of the 21 gate-rejected coins that later ran 2x+ were liquidity rejections, up from 1 on 13 Dec. 8 of those 14 failed on "only 0.0% of LP burned/locked" and 5 on "no pool paired with SOL/USDC/USDT, or sides of the main pool unclear". Only 1 was a near miss on pool depth (order 2.4% of pool vs the 2% cap), even though order-too-big is the most common liquidity rejection overall (487). So the candidates to review are the LP-lock rule and the pool-pairing rule, not the 2% depth cap. Caveat: the 2x is the best horizon reached, and 5 of the 14 liquidity runners had fallen back below 2x (3 to zero) by their latest quote.
- **Holders gate:** 4 rejected-then-ran coins, all with top-10 holdings of 59.8% to 99.9% against the 30% cap, so these were not near misses.
- **GO coins are leaking:** 13 GO coins fell 90%+ (1 on 13 Dec), all from DexScreener profiles. GO win rate is 4.0%, median -63.6%, total -2.691 SOL. Fixed-horizon GO medians: 0.55x at +1h, 0.37x at +6h, 0.35x at +24h (n=25). Rejected coins do far worse (median 0.0x at +1h and +6h, about 58-60% at or below 0.1x), so the filter still separates, but passing it does not make a coin safe.
- **Feed quality:** infra failures rose to 5.6% (3.8% on 13 Dec). The biggest cause is liquidity "no markets in report" (58), then authority "mint account not found" (23). One holders infra failure (Helius 429) later ran 7.81x, so rate limiting is costing checks.
- Reporting note: the "Rejected then ran 2x+" count (22) includes 1 infra failure, but the by-gate breakdown counts only the 21 gate rejections.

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

## Backtest findings (2026-12-13)

Source: `/workspace/grok-preflight-paper/exports/backtests/2026-12-13/RESULTS.md`. 24h net returns, pumpfun_graduates, T = graduation + 5 min.

- pumpfun_graduates__week_2026-11-09: GO median -98.3% (n=19) vs all -98.4% (n=30); GO fell 90%+: +78.9%; gate blocking most 2x winners alone: 6_chase_impact (0).
- pumpfun_graduates__week_2026-11-16: GO median -95.2% (n=21) vs all -96.0% (n=30); GO fell 90%+: +66.7%; gate blocking most 2x winners alone: 6_chase_impact (1).
- pumpfun_graduates__week_2026-11-23: GO median -95.4% (n=19) vs all -97.2% (n=30); GO fell 90%+: +63.2%; gate blocking most 2x winners alone: 6_chase_impact (0).
- pumpfun_graduates__week_2026-11-30: GO median -96.2% (n=27) vs all -96.0% (n=30); GO fell 90%+: +92.6%; gate blocking most 2x winners alone: 3_liquidity (0).
- pumpfun_graduates__month_2026-09: GO median -98.3% (n=20) vs all -97.8% (n=30); GO fell 90%+: +70.0%; gate blocking most 2x winners alone: 3_liquidity (0).
- pumpfun_graduates__month_2026-10: GO median -92.7% (n=23) vs all -95.8% (n=30); GO fell 90%+: +56.5%; gate blocking most 2x winners alone: 6_chase_impact (0).
- pumpfun_graduates__month_2026-11: GO median -98.6% (n=21) vs all -97.8% (n=30); GO fell 90%+: +85.7%; gate blocking most 2x winners alone: 3_liquidity (0).
- Caveat: sell-sim and holder gates are unavailable point-in-time; samples are small (see CIs in RESULTS.md).

## Backtest findings (2026-12-14)

Source: `/workspace/grok-preflight-paper/exports/backtests/2026-12-14/RESULTS.md`. 24h net returns, pumpfun_graduates, T = graduation + 5 min.

- pumpfun_graduates__last7d: GO median -95.2% (n=22) vs all -95.2% (n=26); GO fell 90%+: +63.6%; gate blocking most 2x winners alone: 6_chase_impact (0).
- Caveat: sell-sim and holder gates are unavailable point-in-time; samples are small (see CIs in RESULTS.md).
