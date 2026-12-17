# Validity cards — grok-preflight paper (v0.21 AM) + hypothesis log

*Claim tiers follow `docs/validity-card.md` / The Alpha Illusion. This is paper
trading research, not an equity-factor library entry. Evening run will update
this folder in place.*

### grok_preflight_live_limits  —  tier: **none**

> A 7-gate Solana memecoin safety filter under paper trading. Priced outcomes
> are negative at 1h, 6h, 24h and 72h (GO 72h win 1.9%, n=107, median −74.0%).
> Allowed wording: descriptive funnel and P&L only — **not** “an edge”.

| Check | OK | Detail |
|---|---|---|
| paper_only | yes | No execution code in this repo; outcomes from a separate paper harness |
| source_dump_hashed | yes | SHA-256 `fee16bb2…eef8f` (`sources/paper-db-dump.sql.gz`, uncompressed) |
| primary_cell_ok_only | yes | pending/dead/no_position excluded from n; dead counted separately |
| costs_modelled | partial | Sell-sim loss cap only; priority fees / full slippage not a full execution model |
| multiple_testing_DSR | NO | Cumulative **75** distinct tweaks; no Deflated Sharpe ≥ 0.95 on the GO book |
| holdout_clean | partial | Prior tweaks retested on post-v0.20-PM checks (n=18 GO 1h — tiny) |
| forward_evidence | NO | Not an alphalab forward-week preregistration |

Paper GO 1h (AM): n=359, win 17.5%, median **-37.5%**,
mean -25.0%, worst -99.3%, best +728.2%,
total **-4.486575 SOL**. GO 6h: n=345, median **-50.2%**,
total **-5.964538 SOL**. GO 24h: n=304, win **8.6%**,
median **-65.2%**, total **-6.708922 SOL**.
GO 72h: n=107, win **1.9%**, median **-74.0%**,
total **-3.316320 SOL**. Longest-elapsed: n=360,
median -65.2%, total -8.262613 SOL.

### tweak_max_order_pct_5  —  tier: **none** (Δ held on tiny OOS; book still loses)

> Loosen live order-cap 2% → 5%. Post-PM 1h median -30.7%
> vs baseline -36.0%
> (n=20, Δ **+5.3**).
> Absolute median still negative. Recovered from last night’s +0.4 on a different
> cut. **Not promoted.**

| Check | OK | Detail |
|---|---|---|
| mechanism | weak | More depth tolerance; hard LP/no-pool fails unchanged |
| prior_oos | mixed | Several earlier windows Δ>0; last night’s post-AM was +0.4 |
| v021_post_pm_oos | partial | Δ median +5.3 on n=20; absolute median negative |
| multiple_testing | NO | One of 75 cumulative trials; √(2 log 75) ≈ 2.94 |
| promotion | NO | Confidence **low** |

### max_order_pct_4 / max_order_pct_6  —  tier: **none**

> `max_order_pct_4` post-PM Δ **+4.6** (n=19) after failing last night — flip-flop.
> `max_order_pct_6` first true OOS Δ **+9.0** (n=23). Absolute medians negative.
> **Not promoted.**

### dex_only_order_5_holders_25  —  tier: **none** (OOS failed this window)

> First-look post-AM last night Δ +10.3; true post-PM OOS Δ **−10.7**
> (n=12). **Not promoted.**

### am_new_ideas  —  tier: **none** (new this morning; not adopted)

> `sell_sim_5_order_5_holders_25`: full Δ +18.0; post-PM Δ **−8.3** (failed first look).
> `max_order_pct_7`: full Δ +16.7; post-PM Δ +9.0.
> `dex_only_sell_sim_5_order_5`: full Δ +16.3; post-PM Δ +5.3.
> `exit_sl30_else_6h`: post-PM Δ −3.4.
> None clear the promotion rule under I=75 / tiny OOS.

### H1_liquidity_gate_inversion_audit  —  tier: **none** (remeasured)

> Priced liquidity median -3.6%
> (n=1363) vs GO -37.5%
> (n=359). lp_lock -99.8%.
> Not inversion evidence. Confidence **low**.

### H2_random_entry_null  —  tier: **none** (remeasured)

> Full: GO -37.9% vs null -5.1%;
> beat rate 31.7%; p(GO better)=1.0.

### H5 / H9 / H10 / H12 / H13  —  tier: **none** (prior tests; records unchanged)

> See prior `h*_results.json`. Not counted in the 75 paper-gate trials.

### H8_pump_suffix  —  tier: **none** (remeasured)

> Mint suffix `pump` vs not. 1h medians -38.9%
> (n=282) and -29.8%
> (n=77).

### H16_entry_hour  —  tier: **none** (tested this morning)

> Four UTC buckets; GO−null Δ range 10.6 pp; perm p=0.6412. Fails.
> Not a memecoin gate-threshold tweak; not counted in the 75 paper-gate trials.
> Script: `h16_entry_hour.py`. Results: `h16_results.json`.

### H18_slow_doy_etf  —  tier: **none** (tested this morning)

> Yahoo ETF DOY seasonality. OOS net ann ≈ −26.2% (NW t −9.78); fails vs flat
> and does not beat DOY-shuffle placebo. Stooq CSV was JS-blocked; Yahoo used
> as the free fallback named in the ideas card.
> Script: `h18_slow_seasonality.py`. Results: `h18_results.json`.

### H3–H4, H6–H7, H11, H14, H15, H17  —  status: **queued**

| ID | Title | Why still queued |
|---|---|---|
| H3 | EUA April surrender-month premium | No free licence-clean EUA futures curve |
| H4 | Coordinated-holder / bundle gate | Needs an early-tx graph beyond merged top-10; H15 targets this |
| H6 | Commodity futures skewness | Yahoo continuous roll artefacts contaminate skew |
| H7 | EUA COT fund positioning | Same free-price constraint as H3 |
| H11 | SolRPDS offline rug-label validation | Needs the dataset plus PIT gate reconstruction; H15 is the closer offline path |
| H14 | EUA auction surprise → futures | Binding: no free futures series |
| H15 | MELT offline gate / bundle-holder validation | CC BY-NC research-only; Drive bulk files — queue pending size/licence check |
| H17 | Henry Hub winter-vs-summer held-to-expiry | Free EIA contract 1–4 + storage; not run this AM (quota used on H16/H18) |

Sources: `sources/ideas-2026-12-14.md` (H1–H10), `sources/ideas-2026-12-14-b.md` (H11–H14),
`sources/ideas-2026-12-17.md` (H15–H18).

### external_pumpfun_graduates_last7d  —  tier: **historical-backtest context only**

> Attached `sources/backtest-2026-12-17-RESULTS.md`. GO 24h median −97.5% (n=15).
> Two gates unavailable point-in-time. DSR 0.0.
