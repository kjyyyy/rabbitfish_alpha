# Validity cards — grok-preflight paper (v0.18 AM) + hypothesis log

*Claim tiers follow `docs/validity-card.md` / The Alpha Illusion. This is paper
trading research, not an equity-factor library entry.*

### grok_preflight_live_limits  —  tier: **none** (below research-aid performance claim)

> A 7-gate Solana memecoin safety filter under paper trading. Priced outcomes are
> negative at 1h, 6h, and the first 24h cell (win 0%). Allowed wording: descriptive
> funnel and P&L only — **not** “an edge”.

| Check | OK | Detail |
|---|---|---|
| paper_only | yes | No execution code in this repo; outcomes from separate Crypto Trading bot |
| source_dump_hashed | yes | SHA-256 `5008420c…1b7e` (`sources/paper-db-dump.sql.gz`) |
| primary_cell_ok_only | yes | pending/dead/no_position excluded from n; dead counted separately |
| costs_modelled | partial | Sell-sim loss cap only; priority fees / full slippage not a full execution model |
| multiple_testing_DSR | NO | Cumulative **50** distinct tweaks; no Deflated Sharpe ≥ 0.95 on GO book |
| holdout_clean | partial | Prior tweaks retested on post-PM checks; 72h still pending |
| forward_evidence | NO | Not an alphalab forward-week preregistration |

Paper GO 1h (AM): n=101, win 9.9%, median **−44.7%**, mean −33.6%, worst −97.1%,
best +728.2%, total **−1.6980 SOL**. GO 6h: n=85, median **−62.8%**,
total **−2.2354 SOL**. GO 24h: n=27, win **0%**, median **−67.3%**,
total **−0.8252 SOL**. Longest-elapsed: n=102, median −63.6%, total −2.3914 SOL.

### tweak_max_order_pct_5  —  tier: **none** (weak OOS-consistent curiosity)

> Loosen live order-cap 2% → 5%. Beat AM baseline in-sample; kept positive Δ median
> on NEW-since-AM (v0.17) and again on post-PM (v0.18). Absolute median still ~−28%
> on the latest holdout. **Not promoted.**

| Check | OK | Detail |
|---|---|---|
| mechanism | weak | More depth tolerance; hard LP/no-pool fails unchanged |
| prior_oos | yes | v0.17 NEW Δ +17.5 pp |
| v018_post_pm_oos | yes | post-PM 1h med −28.0% vs −49.3% (n=50), Δ +21.3 pp |
| absolute_edge | NO | Still largely negative returns |
| multiple_testing | NO | One of 50 cumulative trials |
| promotion | NO | Confidence **low** |

### tweak_max_order_pct_5_holders_20  —  tier: **none** (first calendar OOS hold; still none)

> PM combo. First true calendar holdout (post-PM): 1h med −18.5% vs −49.3% (n=22),
> Δ +30.8; standardised PnL +0.1066 SOL. Absolute median still negative.
> **Not promoted** (small n, 50-trial budget).

| Check | OK | Detail |
|---|---|---|
| invented_at | v0.17-PM | Not AM-preregistered |
| v018_post_pm_oos | yes | Δ median ≥ 0 |
| absolute_edge | NO | Median still negative |
| promotion | NO | Wait for a later harvest |

### exit_rules_tp_sl_horizon  —  tier: **none** (falsified on v0.17; still worse here)

> Take-profit / stop / prefer-6h / prefer-24h rules using discrete Jupiter quotes.
> Still underperform the baseline 1h mark on full and post-PM books.

### H1_liquidity_gate_inversion_audit  —  tier: **none** (tested_partial)

> Hypothesis (Alpha Harvest 2026-12-14 rank 1): apparent “liquidity rejects ran 2×”
> is partly measurement asymmetry; capacity-adjusted liquidity should separate better
> than raw depth once both books use the same executable exit.

| Check | OK | Detail |
|---|---|---|
| tested | partial | Same Jupiter `%` returns for GO vs liquidity rejects; sub-reason split |
| free_data | yes | paper.db only |
| inversion_proven | NO | Priced liquidity median −3.5% vs GO −44.7%, but selection + lp_lock −99.8% |
| capacity_holdout | NO | Bucket freeze + later days still queued |
| claim_tier | none | Confidence **low** |

### H2_random_entry_null  —  tier: **none** (tested_partial)

> Hypothesis (rank 2): GO loses because of late / promoted-feed entry; random entry
> from the same feed does about as badly (or better).

| Check | OK | Detail |
|---|---|---|
| tested | partial | 30-min window random peers with 1h `ok` (seed 20261214, k=5) |
| go_vs_null_1h | GO worse | med −44.7% vs −5.1%; beat rate 25.7%; perm p(GO better)=1.0 |
| age_runup_arm | queued | Needs DexScreener `pairCreatedAt` (free; not in dump) |
| claim_tier | none | Confidence **low** |

### H3–H14  —  status: **queued** (not tested this harvest)

| ID | Title | Why queued |
|---|---|---|
| H3 | EUA April surrender-month premium | No free licence-clean EUA futures curve |
| H4 | Coordinated-holder / bundle gate | Needs early-tx graph / MELT labels beyond merged top-10 |
| H5 | NG EIA announcement-day | Free Yahoo+EIA possible; deferred for ranked crypto tests |
| H6 | Commodity futures skewness | Yahoo continuous roll artefacts contaminate skew |
| H7 | EUA COT fund positioning | Same free-price constraint as H3 |
| H8 | Pump.fun era / curve-stage | Bonding-curve state not in this dump |
| H9 | CFTC hedging pressure | Free COT+futures possible; out of AM paper scope |
| H10 | Extreme-negative BTC funding | Binance public zips free; ranked LOW / contested |
| H11 | SolRPDS offline rug-label validation | Needs dataset + PIT RPC reconstruction |
| H12 | Token-unlock avoidance overlay | DefiLlama emissions + multi-alt klines; not memecoin paper.db |
| H13 | MOM-TOM commodity TSMOM | Free Yahoo panel; roll/TOM overlap risk — queued |
| H14 | EUA auction surprise → futures | Binding: no free futures series |

Sources: `sources/ideas-2026-12-14.md` (H1–H10), `sources/ideas-2026-12-14-b.md` (H11–H14).
Dedup: none of H1–H14 were present in prior `results/` cards.

### external_pumpfun_graduates_last7d  —  tier: **historical-backtest context only**

> Attached PIT backtest 2026-12-14 (not paper.db). GO 24h median −95.2% (n=22),
> DSR 0.0. Two gates unavailable PIT. Prior that graduates are brutal — not live evidence.
