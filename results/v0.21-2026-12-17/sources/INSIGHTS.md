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

## Paper numbers (refreshed 2026-12-17 09:12 GMT, about 106h in)
- Coins checked: 4,907 in total, 628 since the 16 Dec 09:07 GMT report (4,279 then). GO 362, rejected by a gate 4,162, infra failures 383 (7.8%).
- GO rate, of the coins a gate actually judged: 8.0% (7.7% on 16 Dec). 10.4% for the 560 coins judged since yesterday (58 GO).
- NO-GO by gate: sell sim 1,794, liquidity 1,536, authority 625, holders 127, chase/impact 68, creator 8, liquidity recheck 3, sell-sim recheck 1. Since yesterday: sell sim 194, liquidity 191, authority 86, holders 26, chase/impact 4, liquidity recheck 1.
- Liquidity rejections by reason: order over 2% of pool 1,076, no SOL/USDC/USDT-paired pool or unclear sides 224, LP not burned/locked 225 (209 of them 0.0%), other 15.
- Sell-sim rejections by reason: 1,607 of 1,795 are Jupiter "no routes found" (sell sim plus sell-sim recheck).
- Infra failures: liquidity 208 (186 "no markets in report"), authority 118 (114 "mint account not found"), holders 52 (46 Helius 429s), authority recheck 4, liquidity recheck 1. Since yesterday, authority "mint account not found" was the largest share (29 of 68), then liquidity "no markets in report" (22).
- P&L on GO buys (360 with an outcome): total -8.289 SOL, win rate 9.2% (33 wins), median -65.4%, worst -100.0%. On 16 Dec: -6.769 SOL, 8.9% wins, median -59.1%, worst -100.0%.
- Rejected then ran 2x+: 60 in the list, 55 of them gate rejections: liquidity 33, holders 10, authority 5, sell sim 3, chase/impact 3, creator 1. The other 5 were infra failures (3 on 16 Dec). By liquidity reason: LP 0.0% burned/locked 17, no paired pool/unclear sides 11, order over the 2% cap 3, LP partly burned/locked (68.1%) 1, DLMM positions unexplained 1.
- GO then fell 90%+: 57 (of 360 with an outcome, 15.8%). All 57 came from DexScreener profiles.
- Signals: RugCheck new 4,165, DexScreener profiles 743. GO by source: DexScreener 301, RugCheck 61. 360 of 362 GOs are sized at 0.05 SOL; two GOs (checked 16 Dec 03:17 and 15:30 GMT) were sized at 0.025 SOL.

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

## New findings (2026-12-15)
- **Liquidity gate still dominates the rejected-then-ran list (too-tight signal, continuing from 14 Dec):** 21 of the 37 gate-rejected coins that later ran 2x+ were liquidity rejections (14 of 21 on 14 Dec). Of those 21, 12 failed on "only 0.0% of LP burned/locked" (8 on 14 Dec) and 7 on "no pool paired with SOL/USDC/USDT, or sides of the main pool unclear" (5 on 14 Dec). Only 2 were over the 2% pool-depth cap (order 2.4% and 8.0% of pool), while order-too-big is still the most common liquidity rejection overall (723). The LP-lock rule and the pool-pairing rule remain the candidates to review, not the depth cap. Caveat: 14 of the 21 liquidity runners were back below 2x at their latest quote, 8 of them at or near zero, and 23 of all 37 gate-rejected runners were back below 2x.
- **Authority and creator gates now appear on the rejected-then-ran list:** 4 authority rejections later ran 2x+ (15.99x, 15.87x, 3.02x, 2.39x), all for "freeze authority live", and all 4 were at 0.0x by their latest quote, so the spike did not last. 1 creator rejection ("creator unknown") ran 6.79x and was still 3.07x at its latest quote. One holders runner was a near miss (top-10 30.5% vs the 30% cap); the other 5 holders runners had top-10 holdings of 59.8% to 99.9%. One chase/impact runner was a near miss (+15.8% over signal vs the 15% cap) and was still 3.09x later.
- **GO coins are still leaking, at about the same rate:** 27 GO coins fell 90%+ (13 on 14 Dec), 13.2% of the 204 GO buys with an outcome (13.1% on 14 Dec). All 27 came from DexScreener profiles. Win rate rose to 8.3% from 4.0%, but the median is still -62.6% and the worst is now a total loss (-100.0%). Total paper P&L -4.607 SOL. Fixed-horizon GO medians: 0.60x at +1h, 0.41x at +6h, 0.33x at +24h (n=107). Rejected coins stay far worse (median 0.0x at +1h, +6h and +24h), so the filter still separates, but a GO is not safe to hold.
- **Feed quality:** infra failures 6.0% (5.6% on 14 Dec), and 6.6% of the coins checked since yesterday. Since yesterday the biggest cause shifted to authority "mint account not found" (39 of 75 infra failures), ahead of liquidity "no markets in report". Two holders infra failures from Helius 429s later ran 2x+ (7.81x and 2.52x), and one liquidity infra failure (RugCheck report error) ran 3.77x.
- Reporting note: the "Rejected then ran 2x+" count (40) includes 3 infra failures, but the by-gate breakdown counts only the 37 gate rejections. One more GO outcome landed just after the saved report (205 with an outcome, total -4.620 SOL); the figures above use the saved 09:15 report.

## New findings (2026-12-16)
- **Liquidity gate still dominates the rejected-then-ran list (too-tight signal, continuing from 14 and 15 Dec):** 27 of the 46 gate-rejected coins that later ran 2x+ were liquidity rejections (21 of 37 on 15 Dec). Of those 27, 16 failed on "only 0.0% of LP burned/locked" (12 on 15 Dec) and 9 on "no pool paired with SOL/USDC/USDT, or sides of the main pool unclear" (7 on 15 Dec). Still only 2 were over the 2% pool-depth cap, while order-too-big remains the most common liquidity rejection overall (938). Of the 9 newly listed runners, 6 were liquidity rejections (4 LP-lock, 2 pool-pairing). The LP-lock rule and the pool-pairing rule remain the candidates to review, not the depth cap. Caveat: 20 of the 27 liquidity runners were back below 2x at their latest quote, 11 of them at or near zero, and 29 of all 46 gate-rejected runners were back below 2x.
- **Holders near misses are adding up:** 2 new holders rejections later ran 2x+ and were still there at the latest quote: top-10 30.8% (4.27x) and 30.9% (2.45x), against the 30% cap. With the earlier 30.5% near miss, 3 of the 8 holders runners were within 1 percentage point of the cap. The other 5 holders runners were far over it (59.8% to 99.9%). Both new ones only have a +1h quote so far, so this is a watch item, not yet a case for changing the cap.
- **One authority rejection is still up:** a freeze-authority rejection checked 15 Dec 11:10 GMT reached 43.35x and was still 43.35x at its latest quote (+6h). The 4 earlier freeze-authority runners had all fallen to 0.0x. One coin is not a reason to loosen the authority gate, but it is the first authority runner that held its gain.
- **GO coins are still leaking, at the same rate:** 40 GO coins fell 90%+ (27 on 15 Dec), 13.2% of the 302 GO buys with an outcome (13.2% on 15 Dec). All 40 came from DexScreener profiles. Win rate 8.9% (8.3% on 15 Dec), median -59.1%, worst -100.0%, total -6.769 SOL. Fixed-horizon GO medians: 0.61x at +1h, 0.46x at +6h, 0.34x at +24h (n=207), 0.34x at +72h (n=25). Rejected coins stay far worse (median 0.0x at +1h, +6h and +24h), so the filter still separates, but a GO is not safe to hold.
- **Feed quality worsened:** infra failures are 7.4% of all checks (6.0% on 15 Dec) and 11.6% of the 1,048 coins checked since yesterday. The rise is almost all liquidity "no markets in report" (85 of the 122 infra failures since yesterday), ahead of authority "mint account not found" (23). No new infra failure joined the rejected-then-ran list.
- Reporting note: the "Rejected then ran 2x+" count (49) includes 3 infra failures, but the by-gate breakdown counts only the 46 gate rejections.

## New findings (2026-12-17)
- **Liquidity gate still dominates the rejected-then-ran list (too-tight signal, continuing from 14-16 Dec):** 33 of the 55 gate-rejected coins that later ran 2x+ were liquidity rejections (27 of 46 on 16 Dec). Of those 33, 17 failed on "only 0.0% of LP burned/locked" and 1 more on LP only 68.1% burned/locked, 11 on "no pool paired with SOL/USDC/USDT, or sides of the main pool unclear" (9 on 16 Dec), and 3 on the 2% pool-depth cap (2 on 16 Dec). Of the 6 newly listed liquidity runners, 2 were pool-pairing rejections and both were still above 3x at +24h (4.93x and 3.21x); the LP 68.1% one was still 3.08x at +6h. The LP-lock rule and the pool-pairing rule remain the candidates to review, not the depth cap. Caveat: 27 of the 33 liquidity runners were back below 2x at their latest quote, 12 of them at or near zero, and 43 of all 55 gate-rejected runners were back below 2x.
- **GO coins leaking more:** 57 GO coins fell 90%+ (40 on 16 Dec), 15.8% of the 360 GO buys with an outcome, up from 13.2% on 15 and 16 Dec. All 57 came from DexScreener profiles. Win rate 9.2%, median -65.4% (worse than -59.1%), worst -100.0%, total -8.289 SOL. Fixed-horizon GO medians: 0.62x at +1h, 0.50x at +6h, 0.35x at +24h (n=304), 0.26x at +72h (n=107). Rejected coins stay far worse (median 0.0x at every horizon), so the filter still separates, but a GO is not safe to hold, and the leak is growing.
- **The one authority runner kept climbing:** the freeze-authority rejection checked 15 Dec 11:10 GMT reached 130.95x at +24h (43.35x at +6h on 16 Dec). The other 4 freeze-authority runners have all since fallen to 0.0x. Still one coin, so not a reason to loosen the authority gate.
- **Holders near misses faded:** the two holders near misses from 16 Dec (top-10 30.8% and 30.9%) were down to 0.14x and 0.16x by +24h. The 2 new holders runners were further over the cap (33.8%, still 2.03x at +6h; 39.9%, 0.63x at +6h). The 16 Dec watch item on the 30% holders cap looks weaker now.
- **Feed quality:** infra failures are 7.8% of all checks (7.4% on 16 Dec) and 10.8% of the 628 coins checked since yesterday. The biggest cause since yesterday shifted back to authority "mint account not found" (29 of 68), ahead of liquidity "no markets in report" (22) and holders Helius 429s (10). Two infra failures joined the rejected-then-ran list: a liquidity RugCheck report error from 13 Dec (3.0x) and a holders Helius 429 (2.1x, still 2.1x at +6h).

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

## Backtest findings (2026-12-15)

Source: `/workspace/grok-preflight-paper/exports/backtests/2026-12-15/RESULTS.md`. 24h net returns, pumpfun_graduates, T = graduation + 5 min.

- pumpfun_graduates__last7d: GO median -95.9% (n=21) vs all -96.1% (n=26); GO fell 90%+: +81.0%; gate blocking most 2x winners alone: 6_chase_impact (0).
- Caveat: sell-sim and holder gates are unavailable point-in-time; samples are small (see CIs in RESULTS.md).

## Backtest findings (2026-12-16)

Source: `/workspace/grok-preflight-paper/exports/backtests/2026-12-16/RESULTS.md`. 24h net returns, pumpfun_graduates, T = graduation + 5 min.

- pumpfun_graduates__last7d: GO median -95.8% (n=18) vs all -96.4% (n=26); GO fell 90%+: +66.7%; gate blocking most 2x winners alone: 6_chase_impact (0).
- Caveat: sell-sim and holder gates are unavailable point-in-time; samples are small (see CIs in RESULTS.md).

## Backtest findings (2026-12-17)

Source: `/workspace/grok-preflight-paper/exports/backtests/2026-12-17/RESULTS.md`. 24h net returns, pumpfun_graduates, T = graduation + 5 min.

- pumpfun_graduates__last7d: GO median -97.5% (n=15) vs all -97.4% (n=24); GO fell 90%+: +60.0%; gate blocking most 2x winners alone: 3_liquidity (0).
- Caveat: sell-sim and holder gates are unavailable point-in-time; samples are small (see CIs in RESULTS.md).
