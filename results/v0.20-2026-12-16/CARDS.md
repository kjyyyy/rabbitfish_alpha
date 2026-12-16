# Validity cards — grok-preflight paper (v0.20 PM) + hypothesis log

*Claim tiers follow `docs/validity-card.md` / The Alpha Illusion. This is paper
trading research, not an equity-factor library entry. Same-day AM figures are in
`JOURNAL.md` and `sources/*-am*`.*

### grok_preflight_live_limits  —  tier: **none**

> A 7-gate Solana memecoin safety filter under paper trading. Priced outcomes
> are negative at 1h, 6h, 24h and 72h (GO 72h win 0%, n=61). Allowed wording:
> descriptive funnel and P&L only — **not** “an edge”.

| Check | OK | Detail |
|---|---|---|
| paper_only | yes | No execution code in this repo; outcomes from a separate paper harness |
| source_dump_hashed | yes | SHA-256 `6d002650…9ee10` (`sources/paper-db-dump.sql.gz`, uncompressed); AM dump at `paper-db-dump-am.sql.gz` |
| primary_cell_ok_only | yes | pending/dead/no_position excluded from n; dead counted separately |
| costs_modelled | partial | Sell-sim loss cap only; priority fees / full slippage not a full execution model |
| multiple_testing_DSR | NO | Cumulative **71** distinct tweaks; no Deflated Sharpe ≥ 0.95 on the GO book |
| holdout_clean | partial | Prior tweaks retested on post-v0.20-AM checks; GO 72h n=61 still small/censored |
| forward_evidence | NO | Not an alphalab forward-week preregistration |

Paper GO 1h (PM): n=336, win 17.0%, median **-37.7%**,
mean -24.4%, worst -99.3%, best +728.2%,
total **-4.103568 SOL**. GO 6h: n=312, median **-49.6%**,
total **-5.188025 SOL**. GO 24h: n=255, win **6.7%**,
median **-67.0%**, total **-6.764905 SOL**.
GO 72h: n=61, win **0%**, median **-76.4%**,
total **-2.028323 SOL**. Longest-elapsed: n=337,
median -61.9%, total -6.517025 SOL.

### tweak_max_order_pct_5  —  tier: **none** (Δ barely held; book still loses)

> Loosen live order-cap 2% → 5%. Post-AM 1h median -16.1%
> vs baseline -16.5%
> (n=44, Δ **+0.4**).
> Absolute median still negative. Soft post-AM baseline. **Not promoted.**

| Check | OK | Detail |
|---|---|---|
| mechanism | weak | More depth tolerance; hard LP/no-pool fails unchanged |
| prior_oos | yes | Several earlier windows had Δ median > 0 |
| v020_post_am_oos | partial | Δ median +0.4; absolute median negative |
| multiple_testing | NO | One of 71 cumulative trials; √(2 log 71) ≈ 2.92 |
| promotion | NO | Confidence **low** |

### sell_sim_5_order_5 / sell_sim_5_order_5_holders_20  —  tier: **none**

> Post-AM: sell_sim_5_order_5 Δ +4.3
> (n=40); holders_20 combo Δ
> +1.7
> (n=21). Absolute medians still
> negative. **Not promoted.**

### max_order_pct_4 / max_order_pct_5_holders_25  —  tier: **none** (OOS failed this window)

> First held on AM's post-PM cut; on this post-AM cut Δ
> -2.0 /
> -0.8.
> Flip-flop under I=71. **Not promoted.**

### holders_near_miss_30_to_31  —  tier: **none** (partial; flat OOS)

> Post-AM Δ 0.0
> (partial promotions). Excluded by the lab rule.

### pm_new_ideas  —  tier: **none** (new this evening; not adopted)

> `max_order_pct_6`: full Δ +16.2;
> post-AM Δ +2.6.
> `max_order_pct_5_impact_1_holders_25`: post-AM Δ
> -2.5 (failed first look).
> `exit_tp10_sl40_else_72h`: post-AM Δ
> -10.8.
> `dex_only_order_5_holders_25`: post-AM Δ
> +10.3 (best Δ;
> absolute still negative). None clear the promotion rule.

### H1_liquidity_gate_inversion_audit  —  tier: **none** (remeasured)

> Priced liquidity median -3.6%
> (n=1318) vs GO -37.7%
> (n=336). lp_lock -99.9%.
> Not inversion evidence. Confidence **low**.

### H2_random_entry_null  —  tier: **none** (remeasured)

> Full: GO -38.0% vs null -5.2%;
> beat rate 31.7%; p(GO better)=1.0.

### H5 / H10 / H12 / H13  —  tier: **none** (prior tests; records unchanged)

> See prior `h*_results.json`. Not counted in the 71 paper-gate trials.

### H8_pump_suffix  —  tier: **none** (remeasured)

> Mint suffix `pump` vs not. 1h medians -39.0%
> (n=261) and -28.7%
> (n=75).

### H9_cftc_hedging_pressure  —  tier: **none** (tested this evening)

> CFTC COT + Yahoo panel. OOS mean daily L/S **-0.0137%**
> (ann -3.45%; NW t -0.32).
> Fails vs flat. Yahoo roll + carry overlap unresolved. **Not a claim.**
> Not a memecoin tweak; not counted in the 71 paper-gate trials.
> Script: `h9_hedging_pressure.py`. Results: `h9_results.json`.

### H3–H4, H6–H7, H11, H14  —  status: **queued**

| ID | Title | Why still queued |
|---|---|---|
| H3 | EUA April surrender-month premium | No free licence-clean EUA futures curve |
| H4 | Coordinated-holder / bundle gate | Needs an early-tx graph beyond merged top-10 |
| H6 | Commodity futures skewness | Yahoo continuous roll artefacts contaminate skew |
| H7 | EUA COT fund positioning | Same free-price constraint as H3 |
| H11 | SolRPDS offline rug-label validation | Needs the dataset plus PIT gate reconstruction |
| H14 | EUA auction surprise → futures | Binding: no free futures series |

Sources: `sources/ideas-2026-12-14.md` (H1–H10), `sources/ideas-2026-12-14-b.md` (H11–H14).

### external_pumpfun_graduates_last7d  —  tier: **historical-backtest context only**

> Attached `sources/backtest-2026-12-16-RESULTS.md`. GO 24h median −95.8% (n=18).
> Two gates unavailable point-in-time. DSR 0.0.
