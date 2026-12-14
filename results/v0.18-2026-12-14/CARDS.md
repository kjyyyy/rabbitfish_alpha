# Validity cards — grok-preflight paper (v0.18 PM) + hypothesis log

*Claim tiers follow `docs/validity-card.md` / The Alpha Illusion. This is paper
trading research, not an equity-factor library entry. Morning cards are the AM
entry in `JOURNAL.md` and `sources/summary-am.json`.*

### grok_preflight_live_limits  —  tier: **none**

> A 7-gate Solana memecoin safety filter under paper trading. Priced outcomes
> are negative at 1h, 6h and 24h. Two of 55 GO 24h marks are positive. Allowed
> wording: descriptive funnel and P&L only — **not** “an edge”.

| Check | OK | Detail |
|---|---|---|
| paper_only | yes | No execution code in this repo; outcomes from a separate paper harness |
| source_dump_hashed | yes | SHA-256 `ededd494…efb4` (`sources/paper-db-dump.sql.gz`) |
| primary_cell_ok_only | yes | pending/dead/no_position excluded from n; dead counted separately |
| costs_modelled | partial | Sell-sim loss cap only; priority fees / full slippage not a full execution model |
| multiple_testing_DSR | NO | Cumulative **55** distinct tweaks; no Deflated Sharpe ≥ 0.95 on the GO book |
| holdout_clean | partial | Prior tweaks retested on post-AM checks; 72h still pending |
| forward_evidence | NO | Not an alphalab forward-week preregistration |

Paper GO 1h (PM): n=164, win 12.8%, median **−42.1%**, mean −32.0%, worst −99.3%,
best +728.2%, total **−2.6200 SOL**. GO 6h: n=125, median **−56.9%**,
total **−3.0487 SOL**. GO 24h: n=55, win **3.6%**, median **−65.5%**,
total **−1.5004 SOL**. Longest-elapsed: n=165, median −57.1%, total −3.8838 SOL.

### tweak_max_order_pct_5  —  tier: **none** (Δ median held again; book still loses)

> Loosen live order-cap 2% → 5%. Post-AM 1h median −27.0% vs baseline −38.4%
> (n=67, Δ +11.4). Morning post-PM Δ was +21.3. Standardised PnL on this window
> **−0.9581 SOL**, worse than the baseline **−0.8115**. **Not promoted.**

| Check | OK | Detail |
|---|---|---|
| mechanism | weak | More depth tolerance; hard LP/no-pool fails unchanged |
| prior_oos | yes | v0.17 NEW and v0.18 AM post-PM both had Δ median > 0 |
| v018_post_am_oos | partial | Δ median > 0; absolute median negative; PnL worse than baseline |
| multiple_testing | NO | One of 55 cumulative trials; √(2 log 55) ≈ 2.83 |
| promotion | NO | Confidence **low**, lower than the morning note |

### tweak_max_order_pct_5_holders_20  —  tier: **none**

> Post-AM: 1h median −23.2% vs −38.4% (n=30), Δ +15.2, PnL −0.3769 SOL.
> Full-sample median −18.0% (n=103). Absolute median still negative.
> **Not promoted** (n=30, 55-trial budget).

### exit_sl50_else_24h  —  tier: **none** (new this evening; worse than baseline)

> If the 1h mark is ≤ −50%, take it; otherwise hold to 24h. Full median −57.1%
> (Δ −15.0). Post-AM median −44.9% (Δ −6.5). Same direction as the older
> 6h exit rules.

### pm_partial_promotions  —  tier: **none** (not eligible)

> `promote_lp_lock_rejects` hurt (full Δ −17.0; post-AM Δ −9.0).
> `promote_pool_pair_rejects` shows a large Δ only as a partial mix-in
> (full partial count 161). Excluded by the promotion rule.

### H1_liquidity_gate_inversion_audit  —  tier: **none** (remeasured)

> Priced liquidity median −3.6% (n=844) vs GO −42.1% (n=164). lp_lock −99.9%
> (n=103). Frozen depth floor at the AM GO median of $1710 **hurt** on post-AM
> checks (median −40.9% vs −38.4%). Not inversion evidence. Confidence **low**.

### H2_random_entry_null  —  tier: **none** (remeasured)

> Full: GO −42.1% vs null −5.4%; beat rate 26.8%; p(GO better)=1.0 (n=164).
> Post-AM: −38.4% vs −5.8%; beat rate 31.5%; p=0.998 (n=54).
> Age/run-up arm still queued (`pairCreatedAt` not in the dump).

### H8_pump_suffix  —  tier: **none** (tested_partial this evening)

> Mint suffix `pump` vs not. 1h medians −42.1% (n=128) and −42.5% (n=36).
> Curve stage and launch era are still not in the dump. One tweak trial
> (`exclude_pump_suffix`) does not beat the full-sample baseline.

### H10_btc_funding_decile  —  tier: **none** (tested; not a memecoin tweak)

> Binance public vision zips, one pre-registered decile, test 2024-01-01 through
> 2026-11-30 16:00 UTC (December 2026 funding files were not published).
> Low-decile 24h gross mean +0.245% vs unconditional +0.061% (n=438).
> Net of an assumed 20 bp round trip: mean +0.045%, median −0.033%, NW t 0.31.
> High-decile gross mean +0.307% is larger, which cuts against the stated asymmetry.
> Not counted in the 55 paper-gate trials.

### H3–H7, H9, H11–H14  —  status: **queued**

| ID | Title | Why still queued |
|---|---|---|
| H3 | EUA April surrender-month premium | No free licence-clean EUA futures curve |
| H4 | Coordinated-holder / bundle gate | Needs an early-tx graph beyond merged top-10 |
| H5 | NG EIA announcement-day | Free Yahoo+EIA possible; not started after H10 |
| H6 | Commodity futures skewness | Yahoo continuous roll artefacts contaminate skew |
| H7 | EUA COT fund positioning | Same free-price constraint as H3 |
| H9 | CFTC hedging pressure | Free COT+futures possible; Yahoo roll problem |
| H11 | SolRPDS offline rug-label validation | Needs the dataset plus PIT gate reconstruction |
| H12 | Token-unlock avoidance overlay | DefiLlama emissions + multi-alt klines |
| H13 | MOM-TOM commodity TSMOM | Free Yahoo panel; roll/TOM overlap risk |
| H14 | EUA auction surprise → futures | Binding: no free futures series |

Sources: `sources/ideas-2026-12-14.md` (H1–H10), `sources/ideas-2026-12-14-b.md` (H11–H14).

### external_pumpfun_graduates_last7d  —  tier: **historical-backtest context only**

> Unchanged attachment. GO 24h median −95.2% (n=22), DSR 0.0.
> Two gates unavailable point-in-time.
