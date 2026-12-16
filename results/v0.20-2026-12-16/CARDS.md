# Validity cards — grok-preflight paper (v0.20 AM) + hypothesis log

*Claim tiers follow `docs/validity-card.md` / The Alpha Illusion. This is paper
trading research, not an equity-factor library entry. An evening run today will
update this folder in place.*

### grok_preflight_live_limits  —  tier: **none**

> A 7-gate Solana memecoin safety filter under paper trading. Priced outcomes
> are negative at 1h, 6h, 24h and the first 72h GO cell (win 0%). Allowed wording:
> descriptive funnel and P&L only — **not** “an edge”.

| Check | OK | Detail |
|---|---|---|
| paper_only | yes | No execution code in this repo; outcomes from a separate paper harness |
| source_dump_hashed | yes | SHA-256 `97b0d31d…a5cdb` (`sources/paper-db-dump.sql.gz`, uncompressed) |
| primary_cell_ok_only | yes | pending/dead/no_position excluded from n; dead counted separately |
| costs_modelled | partial | Sell-sim loss cap only; priority fees / full slippage not a full execution model |
| multiple_testing_DSR | NO | Cumulative **67** distinct tweaks; no Deflated Sharpe ≥ 0.95 on the GO book |
| holdout_clean | partial | Prior tweaks retested on post-v0.19-PM checks; GO 72h still tiny (n=27) |
| forward_evidence | NO | Not an alphalab forward-week preregistration |

Paper GO 1h (AM): n=301, win 14.6%, median **−38.2%**, mean −25.2%, worst −99.3%,
best +728.2%, total **−3.7901 SOL**. GO 6h: n=283, median **−49.0%**,
total **−5.6322 SOL**. GO 24h: n=207, win **7.7%**, median **−65.5%**,
total **−5.2771 SOL**. GO 72h: n=27, win **0%**, median **−67.6%**,
total **−0.8629 SOL**. Longest-elapsed: n=302, median −59.1%, total −6.6780 SOL.

### tweak_max_order_pct_5  —  tier: **none** (Δ median held; book still loses)

> Loosen live order-cap 2% → 5%. Post-PM 1h median −8.7% vs baseline −19.5%
> (n=64, Δ **+10.8**). Standardised PnL on this window **−0.0864 SOL**, worse than
> baseline **−0.0580**. Absolute median still negative. Soft post-PM baseline.
> **Not promoted.**

| Check | OK | Detail |
|---|---|---|
| mechanism | weak | More depth tolerance; hard LP/no-pool fails unchanged |
| prior_oos | yes | Several earlier windows had Δ median > 0 |
| v020_post_pm_oos | partial | Δ median +10.8; absolute median negative; PnL worse than baseline |
| multiple_testing | NO | One of 67 cumulative trials; √(2 log 67) ≈ 2.90 |
| promotion | NO | Confidence **low** |

### tweak_max_order_pct_5_holders_20 / sell_sim_5_order_5  —  tier: **none**

> Post-PM: holders_20 combo −3.4% vs −19.5% (n=31, Δ +16.1). sell_sim_5_order_5
> −7.5% (n=62, Δ +12.0). Absolute medians still negative. **Not promoted.**

### v019_pm_ideas_first_oos  —  tier: **none**

> First calendar holdout after v0.19 PM invention:
> `max_order_pct_4` Δ +9.8 (n=60); `max_order_pct_5_holders_25` Δ +15.1 (n=44,
> PnL +0.283); `sell_sim_5_order_5_holders_20` Δ +16.1 (n=31);
> `exit_sl40_else_24h` Δ −2.1 (failed). Soft baseline; **not promoted.**

### am_new_72h_exits  —  tier: **none** (new this morning; not adopted)

> `exit_always_72h` / `exit_prefer_longest_1h6h24h72h`: full −59.1 / −20.9;
> post-PM −21.6 / −2.1 (no 72h GO quotes yet on the holdout — fallback marks).
> `exit_sl40_else_72h`: full −52.8 / −14.6; post-PM −21.6 / −2.1.
> None clear the promotion rule.

### holders_near_miss_30_to_31  —  tier: **none** (partial; not promotable)

> INSIGHTS 2026-12-16 near misses at 30.8%/30.9%. Full Δ +0.1 (partial=11);
> post-PM Δ +3.3 (partial=4). Partial promotions excluded by the lab rule.

### H1_liquidity_gate_inversion_audit  —  tier: **none** (remeasured)

> Priced liquidity median −3.6% (n=1191) vs GO −38.2% (n=301). lp_lock −99.9%
> (n=151); order_cap −3.2% (n=832); pool_pair −5.3% (n=204). Not inversion
> evidence. Confidence **low**.

### H2_random_entry_null  —  tier: **none** (remeasured)

> Full: GO −38.5% vs null −5.4%; beat rate 30.7%; p(GO better)=1.0 (n=300).
> Post-PM: −21.2% vs −4.0%; beat rate 33.3%; p=0.997 (n=45).

### H5_ng_eia_announcement_day  —  tier: **none** (tested; prior record)

> Yahoo NG=F + EIA calendar. OOS failed. Not counted in the 67 paper-gate trials.

### H8_pump_suffix  —  tier: **none** (remeasured)

> Mint suffix `pump` vs not. 1h medians −40.0% (n=231) and −28.6% (n=70).

### H10_btc_funding_decile  —  tier: **none** (prior test; record unchanged)

> See v0.18 / `h10_results.json`. Low-decile net of 20 bp is not an edge.

### H13_mom_tom_commodity_tsmom  —  tier: **none** (prior test; record unchanged)

> See v0.19 / `h13_results.json`. TOM underperformed other days OOS. Not counted
> in the 67 paper-gate trials.

### H12_token_unlock_avoidance  —  tier: **none** (tested this morning)

> DefiLlama emissions + Yahoo `*-USD` panel (5 of 8 requested names loaded).
> Pre-registered >1% unlock, ±7d; OOS from 2024-10-01. OOS CAR[−7,+7] mean
> **−2.07%** (n=54). Overlay gross OOS mean **+0.0015%**/day vs baseline
> **−0.0503%** (lift +0.052 pp); net of stated 10 bp RT ≈ flat. IS overlay
> **hurt** (−0.039 pp/day). Material schedule look-ahead (file as-of today).
> **Not a claim.** Not a memecoin tweak; not counted in the 67 paper-gate trials.
> Script: `h12_token_unlock.py`. Results: `h12_results.json`.

### H3–H4, H6–H7, H9, H11, H14  —  status: **queued**

| ID | Title | Why still queued |
|---|---|---|
| H3 | EUA April surrender-month premium | No free licence-clean EUA futures curve |
| H4 | Coordinated-holder / bundle gate | Needs an early-tx graph beyond merged top-10 |
| H6 | Commodity futures skewness | Yahoo continuous roll artefacts contaminate skew |
| H7 | EUA COT fund positioning | Same free-price constraint as H3 |
| H9 | CFTC hedging pressure | Free COT+futures possible; Yahoo roll problem (next free commodity candidate) |
| H11 | SolRPDS offline rug-label validation | Needs the dataset plus PIT gate reconstruction |
| H14 | EUA auction surprise → futures | Binding: no free futures series |

Sources: `sources/ideas-2026-12-14.md` (H1–H10), `sources/ideas-2026-12-14-b.md` (H11–H14).

### external_pumpfun_graduates_last7d  —  tier: **historical-backtest context only**

> Attached `sources/backtest-2026-12-16-RESULTS.md`. GO 24h median −95.8% (n=18).
> Two gates unavailable point-in-time. DSR 0.0.
