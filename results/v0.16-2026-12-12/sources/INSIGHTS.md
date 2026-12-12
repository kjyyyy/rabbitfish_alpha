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

## First paper numbers (2026-12-12 23:37 GMT, about 35 minutes in)
- Coins checked: 54. GO 6, rejected by a gate 44, infra failures 4.
- GO rate, of the coins a gate actually judged: 12%.
- NO-GO by gate: liquidity 24, sell sim 14, holders 4, chase/impact 1, authority 1.
- P&L: none yet, with 208 outcome quotes pending.

## Open questions worth harvesting
- Which gate blocks coins that later run 2x or more? This is a sign the gate is too tight.
- Do GO coins later rug (fall 90% or more)? That would be a leak.
- The DLMM thresholds (creator ≤5%, top wallet ≤25%, top 3 ≤50%) are judgment calls, not calibrated.
- Gate 5 has no creator-history source, so every GO is halved.
