# Validity cards — grok-preflight paper (v0.19 AM) + hypothesis log

*Claim tiers follow `docs/validity-card.md` / The Alpha Illusion. This is paper
trading research, not an equity-factor library entry.*

### grok_preflight_live_limits  —  tier: **none**

> A 7-gate Solana memecoin safety filter under paper trading. Priced outcomes
> are negative at 1h, 6h and 24h. Six of 110 GO 24h marks are positive. Allowed
> wording: descriptive funnel and P&L only — **not** “an edge”.

| Check | OK | Detail |
|---|---|---|
| paper_only | yes | No execution code in this repo; outcomes from a separate paper harness |
| source_dump_hashed | yes | SHA-256 `bc109110…c80e` (`sources/paper-db-dump.sql.gz`) |
| primary_cell_ok_only | yes | pending/dead/no_position excluded from n; dead counted separately |
| costs_modelled | partial | Sell-sim loss cap only; priority fees / full slippage not a full execution model |
| multiple_testing_DSR | NO | Cumulative **59** distinct tweaks; no Deflated Sharpe ≥ 0.95 on the GO book |
| holdout_clean | partial | Prior tweaks retested on post-v0.18-PM checks; 72h still pending |
| forward_evidence | NO | Not an alphalab forward-week preregistration |

Paper GO 1h (AM): n=204, win 13.7%, median **−39.5%**, mean −29.2%, worst −99.3%,
best +728.2%, total **−2.9834 SOL**. GO 6h: n=186, median **−59.1%**,
total **−4.3202 SOL**. GO 24h: n=110, win **5.5%**, median **−66.6%**,
total **−2.9425 SOL**. Longest-elapsed: n=205, median −61.6%, total −4.6368 SOL.

### tweak_max_order_pct_5  —  tier: **none** (Δ median barely held; book still loses)

> Loosen live order-cap 2% → 5%. Post-PM 1h median −13.7% vs baseline −14.6%
> (n=42, Δ **+0.9**). Prior post-AM Δ was +11.4. Standardised PnL on this window
> **−0.2664 SOL**, worse than the baseline **−0.2214**. Full-sample 24h median
> −43.7% (n=155) vs GO −66.6% (n=110) — less bad, still negative.
> **Not promoted.**

| Check | OK | Detail |
|---|---|---|
| mechanism | weak | More depth tolerance; hard LP/no-pool fails unchanged |
| prior_oos | yes | Several earlier windows had Δ median > 0 |
| v019_post_pm_oos | partial | Δ median ≈ 0; absolute median negative; PnL worse than baseline |
| multiple_testing | NO | One of 59 cumulative trials; √(2 log 59) ≈ 2.86 |
| promotion | NO | Confidence **low**, lower than the v0.18 PM note |

### tweak_max_order_pct_5_holders_20  —  tier: **none**

> Post-PM: 1h median −5.3% vs −14.6% (n=21), Δ +9.3, PnL +0.0171 SOL.
> Full-sample median −16.5% (n=127); 24h median −21.1% (n=73). Absolute medians
> still negative on the full book. **Not promoted** (n=21 OOS, 59-trial budget).

### exit_always_24h  —  tier: **none** (new this morning; worse than baseline)

> Mark at 24h when quoted. Full median −61.6% (Δ −22.1). Post-PM falls back to
> the 1h mark (24h still pending on NEW GOs). Does not beat the 1h baseline.

### am_near_miss_promotions  —  tier: **none** (new; not adopted)

> `holders_near_miss_30_to_35` full Δ −2.9 (partial 23).
> `chase_near_miss_15_to_20` full Δ +0.2 (partial 1).
> `rugcheck_source_only` full Δ −3.5 (n=36). None clear the promotion rule.

### H1_liquidity_gate_inversion_audit  —  tier: **none** (remeasured)

> Priced liquidity median −3.6% (n=908) vs GO −39.5% (n=204). lp_lock −99.9%
> (n=107). Not inversion evidence. Confidence **low**.

### H2_random_entry_null  —  tier: **none** (remeasured)

> Full: GO −39.5% vs null −5.7%; beat rate 32.8%; p(GO better)=1.0 (n=204).
> Post-PM: −14.6% vs −17.5%; beat rate 58.8%; p=0.19 (n=34) — not significant
> either way. Age/run-up arm still queued.

### H5_ng_eia_announcement_day  —  tier: **none** (tested; not a memecoin tweak)

> Yahoo NG=F + pre-specified EIA Thursday calendar. OOS 2020+: announcement-day
> mean **−0.128%** vs other-day **+0.225%** (spread **−0.353** pp, n=363, NW t −0.51).
> Net of an assumed 10 bp round trip: mean −0.228%. Opposite of the published
> claim on this free continuous series. Roll artefacts remain open.
> Not counted in the 59 paper-gate trials.

### H8_pump_suffix  —  tier: **none** (remeasured)

> Mint suffix `pump` vs not. 1h medians −40.2% (n=159) and −30.8% (n=45).

### H10_btc_funding_decile  —  tier: **none** (prior test; record unchanged)

> See v0.18 / `h10_results.json`. Low-decile net of 20 bp is not an edge.

### H3–H4, H6–H7, H9, H11–H14  —  status: **queued**

| ID | Title | Why still queued |
|---|---|---|
| H3 | EUA April surrender-month premium | No free licence-clean EUA futures curve |
| H4 | Coordinated-holder / bundle gate | Needs an early-tx graph beyond merged top-10 |
| H6 | Commodity futures skewness | Yahoo continuous roll artefacts contaminate skew |
| H7 | EUA COT fund positioning | Same free-price constraint as H3 |
| H9 | CFTC hedging pressure | Free COT+futures possible; Yahoo roll problem |
| H11 | SolRPDS offline rug-label validation | Needs the dataset plus PIT gate reconstruction |
| H12 | Token-unlock avoidance overlay | DefiLlama emissions + multi-alt klines |
| H13 | MOM-TOM commodity TSMOM | Free Yahoo panel; roll/TOM overlap risk |
| H14 | EUA auction surprise → futures | Binding: no free futures series |

Sources: `sources/ideas-2026-12-14.md` (H1–H10), `sources/ideas-2026-12-14-b.md` (H11–H14).

### external_pumpfun_graduates_last7d  —  tier: **historical-backtest context only**

> 15 Dec attachment. GO 24h median −95.9% (n=21). Two gates unavailable
> point-in-time.
