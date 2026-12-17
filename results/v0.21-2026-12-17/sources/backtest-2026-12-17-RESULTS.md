# grok-preflight backtest, 2026-12-17

Command: `python -m preflight backtest-grid --last-days 7 --max-coins 30`  Runtime: 2.8 min. Per-coin rows: `*.coins.csv`. Full numbers: `results.json`.

## Headline (24h net return after fees + slippage at 0.1 SOL; dead/no data = -100%)

| run | coins | GO n | GO median | GO mean [95% CI] | ALL median | ALL mean [95% CI] | GO fell 90%+ | rejected ran 2x+ | no price data |
|---|---|---|---|---|---|---|---|---|---|
| pumpfun_graduates__last7d | 30 | 15 | -97.5% | -72.4% [-93.7%, -47.8%] | -97.4% | -81.8% [-94.9%, -64.8%] | +60.0% | 0/9 | 0 |

n counts only coins whose 24h horizon is already in the past.

## Gates: what removing each one would do (24h)

| run | gate | coins only this gate blocked | their median | 2x+ winners it alone blocked | GO median without it |
|---|---|---|---|---|---|
| pumpfun_graduates__last7d | 3_liquidity | 0 | n/a | 0 | -97.5% |
| pumpfun_graduates__last7d | 6_chase_impact | 7 | -96.7% | 0 | -97.0% |

## All horizons (GO vs ALL, median)

| run | 1h GO / ALL (n) | 6h GO / ALL (n) | 24h GO / ALL (n) | 72h GO / ALL (n) | 168h GO / ALL (n) |
|---|---|---|---|---|---|
| pumpfun_graduates__last7d | -34.8% / -81.1% (20/30) | -95.8% / -96.7% (19/29) | -97.5% / -97.4% (15/24) | -95.5% / -96.2% (11/15) | +107.0% / +107.0% (1/1) |

## Multiple testing

8 Sharpe-like ratios were computed (cohorts x horizons x {all, GO}). Deflated Sharpe (Bailey & Lopez de Prado) of the 24h GO per-trade Sharpe, deflated by all of them:

- pumpfun_graduates__last7d: n=15, SR/trade=-1.591, DSR=0.0

A DSR below 0.95 means the result is not distinguishable from the best of that many unskilled tries.

## Methods

- Universe: Every successful transaction touching the pump.fun migration account in the window (Helius getSignaturesForAddress, paged), shuffled with a fixed seed, parsed until N distinct coins whose post balances show a new PumpSwap pool (one owner holding the coin + >= 10 WSOL). Includes coins that died later.
- Decision time T = graduation + 5 min; signal price = close of the first full minute after graduation. Every decision input is filtered to candles that closed at or before T (`closed_before`).
- Returns: buy 0.1 SOL at T and sell at T+h into a constant-product pool rebuilt from the migration reserves and the price, with a 0.30% fee each side. No trade for max(2h, h/2) before T+h, or no candles at all = -100%.
- Thresholds are the live filter's `Limits` (order <= 2% of pool, chase <= 15%, impact <= 3%).

### Gate reconstruction

- **1_authority**: point-in-time (exact by irreversibility): a mint/freeze authority set to None can never be re-enabled, and pump.fun mints are created with both None; so 'None today' => 'None at T', 'set today' => 'set at T'. Token-2022 extensions are fixed at mint creation; their state is read today (same as live).
- **2_sell_sim**: UNAVAILABLE (assumed pass): a Jupiter quote can't be replayed. Pump.fun graduates carry no transfer fee or hook (checked by gate 1), so a sell revert is not expected, but this gate does not discriminate in the backtest.
- **3_liquidity**: point-in-time approximation: LP is burned at migration (protocol rule, pass). Depth at T is the PumpSwap pool's SOL reserve, reconstructed as sqrt(k * price_T) from the reserves in the migration transaction (ignores fees and later LP adds). Rule: order <= Limits.max_order_pct_of_pool.
- **4_holders**: UNAVAILABLE (assumed pass): rebuilding holders at T needs every transfer before T (thousands of calls per coin on the free tier). Not filled with today's holders.
- **5_creator**: same as live: no creator-history source, so size x Limits.no_history_size_multiplier.
- **6_chase_impact**: point-in-time approximation: chase = executed price at T vs signal price; impact from the constant-product pool at T for the order size. Rule: Limits.max_chase_pct / max_impact_pct.
- **7_freshness**: not applicable (no live fetches).

## Biases and caveats

- Graduates only (survived the bonding curve: already a strong filter). Prices from GeckoTerminal: a pool it never indexed has no candles and is scored -100% (counted under no_price_data), which can overstate losses. Random sample of N per cohort, not the full population.
- Two gates (sell sim, holders) are unavailable, so the backtest GO set is looser than the live GO set; results say how the *reconstructable* gates behave, not the whole filter.
- Pool depth assumes the pool's k is unchanged since migration (no LP adds/removals; LP is burned at migration).
- GeckoTerminal minute candles are trade-based; a quiet minute has no candle, so the price at T may be up to a few minutes old.
- Small samples per cohort: read the confidence intervals, not the point estimates.

## Universes not implemented

- pumpswap: Same pools as pumpfun_graduates for pump.fun coins; user-created PumpSwap pools would need program-wide CreatePool scanning (every swap touches the program: too many signatures for the free tier).
- raydium_new_pools: Needs program-wide pool-creation scanning (same problem).
- meteora_dlmm: Same; DLMM pairs are created permissionlessly for existing coins, so 'new pool' != 'new coin'.
- dexscreener_trending: No historical snapshot API: today's list would be pure survivorship bias.
