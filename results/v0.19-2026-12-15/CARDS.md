# Validity cards — grok-preflight paper (v0.19 PM) + hypothesis log

*Claim tiers follow `docs/validity-card.md` / The Alpha Illusion. This is paper
trading research, not an equity-factor library entry. Morning cards are the AM
entry in `JOURNAL.md` and `sources/paper-db-dump-am.sql.gz`.*

### grok_preflight_live_limits  —  tier: **none**

> A 7-gate Solana memecoin safety filter under paper trading. Priced outcomes
> are negative at 1h, 6h and 24h. Allowed wording: descriptive funnel and P&L
> only — **not** “an edge”.

| Check | OK | Detail |
|---|---|---|
| paper_only | yes | No execution code in this repo; outcomes from a separate paper harness |
| source_dump_hashed | yes | SHA-256 `c6d16bc8…0d931` (`sources/paper-db-dump.sql.gz`) |
| primary_cell_ok_only | yes | pending/dead/no_position excluded from n; dead counted separately |
| costs_modelled | partial | Sell-sim loss cap only; priority fees / full slippage not a full execution model |
| multiple_testing_DSR | NO | Cumulative **63** distinct tweaks; no Deflated Sharpe ≥ 0.95 on the GO book |
| holdout_clean | partial | Prior tweaks retested on post-AM checks; 72h still pending |
| forward_evidence | NO | Not an alphalab forward-week preregistration |

Paper GO 1h (PM): n=255, win 13.7%, median **−40.0%**, mean −29.3%, worst −99.3%,
best +728.2%, total **−3.7353 SOL**. GO 6h: n=226, median **−55.2%**,
total **−5.1521 SOL**. GO 24h: n=170, win **5.3%**, median **−67.4%**,
total **−4.7955 SOL**. Longest-elapsed: n=256, median −59.1%, total −6.2564 SOL.

### tweak_max_order_pct_5  —  tier: **none** (Δ median held; book still loses)

> Loosen live order-cap 2% → 5%. Post-AM 1h median −32.4% vs baseline −42.1%
> (n=59, Δ **+9.7**). AM morning's post-PM Δ was only +0.9. Standardised PnL on
> this window **−0.8496 SOL**, worse than the baseline **−0.7594**. Absolute
> median still negative. **Not promoted.**

| Check | OK | Detail |
|---|---|---|
| mechanism | weak | More depth tolerance; hard LP/no-pool fails unchanged |
| prior_oos | yes | Several earlier windows had Δ median > 0 |
| v019_post_am_oos | partial | Δ median +9.7; absolute median negative; PnL worse than baseline |
| multiple_testing | NO | One of 63 cumulative trials; √(2 log 63) ≈ 2.88 |
| promotion | NO | Confidence **low** |

### tweak_max_order_pct_5_holders_20  —  tier: **none**

> Post-AM: 1h median −19.5% vs −42.1% (n=21), Δ +22.6, PnL −0.0797 SOL.
> Full-sample median −17.2% (n=151). Absolute medians still negative.
> **Not promoted** (n=21 OOS, 63-trial budget).

### pm_new_ideas  —  tier: **none** (new this evening; not adopted)

> `max_order_pct_4`: full −26.9 / +13.1 (n=318); post-AM −35.0 / +7.1 (n=57).
> `max_order_pct_5_holders_25`: full −22.6 / +17.4 (n=253); post-AM −28.7 / +13.4 (n=47).
> `sell_sim_5_order_5_holders_20`: full −17.1 / +22.9 (n=150); post-AM −19.5 / +22.6 (n=21)
> — best partial=0 full-sample, still a losing book.
> `exit_sl40_else_24h`: full −55.0 / −15.0 (n=255); post-AM −45.2 / −3.1 (n=48) — worse.
> None clear the promotion rule.

### exit_always_24h  —  tier: **none** (AM idea; failed this holdout)

> Post-AM Δ **−10.7**. Holding to 24h does not beat the 1h baseline.

### am_near_miss_promotions  —  tier: **none** (AM ideas; not better OOS)

> `chase_near_miss_15_to_20` post-AM Δ 0.0. `holders_near_miss_30_to_35` not better.
> `rugcheck_source_only` full-sample invention Δ ≤ 0.

### H1_liquidity_gate_inversion_audit  —  tier: **none** (remeasured)

> Priced liquidity median −3.6% (n=1077) vs GO −40.0% (n=255). lp_lock −99.9%
> (n=130); order_cap −3.2% (n=751); pool_pair −5.5% (n=192). Not inversion
> evidence. Confidence **low**.

### H2_random_entry_null  —  tier: **none** (remeasured)

> Full: GO −40.0% vs null −5.7%; beat rate 31.4%; p(GO better)=1.0 (n=255).
> Post-AM: −42.1% vs −6.8%; beat rate 29.2%; p=0.998 (n=48).
> Age/run-up arm still queued.

### H5_ng_eia_announcement_day  —  tier: **none** (tested; prior record)

> Yahoo NG=F + EIA calendar. OOS failed. Not counted in the 63 paper-gate trials.

### H8_pump_suffix  —  tier: **none** (remeasured)

> Mint suffix `pump` vs not. 1h medians −43.1% (n=196) and −28.7% (n=59).

### H10_btc_funding_decile  —  tier: **none** (prior test; record unchanged)

> See v0.18 / `h10_results.json`. Low-decile net of 20 bp is not an edge.

### H13_mom_tom_commodity_tsmom  —  tier: **none** (tested this evening; fail)

> Yahoo continuous panel (11 commodities), equal-weight 252d-sign TSMOM.
> OOS 2014-04+: TOM-day mean **−0.0657%** vs other **+0.0264%** (spread
> **−0.0921** pp, n_TOM=459, NW t −1.376). TOM-only share of OOS cum book return
> **−0.7128**. Opposite of published MOM-TOM concentration. Roll/TOM contamination
> open. Not a memecoin tweak; not counted in the 63 paper-gate trials.
> Script: `h13_mom_tom.py`. Results: `h13_results.json`.

### H3–H4, H6–H7, H9, H11–H12, H14  —  status: **queued**

| ID | Title | Why still queued |
|---|---|---|
| H3 | EUA April surrender-month premium | No free licence-clean EUA futures curve |
| H4 | Coordinated-holder / bundle gate | Needs an early-tx graph beyond merged top-10 |
| H6 | Commodity futures skewness | Yahoo continuous roll artefacts contaminate skew |
| H7 | EUA COT fund positioning | Same free-price constraint as H3 |
| H9 | CFTC hedging pressure | Free COT+futures possible; Yahoo roll problem |
| H11 | SolRPDS offline rug-label validation | Needs the dataset plus PIT gate reconstruction |
| H12 | Token-unlock avoidance overlay | DefiLlama emissions + multi-alt klines (next free crypto after H13 miss) |
| H14 | EUA auction surprise → futures | Binding: no free futures series |

Sources: `sources/ideas-2026-12-14.md` (H1–H10), `sources/ideas-2026-12-14-b.md` (H11–H14).

### external_pumpfun_graduates_last7d  —  tier: **historical-backtest context only**

> Unchanged attachment. GO 24h median −95.9% (n=21). Two gates unavailable
> point-in-time.
