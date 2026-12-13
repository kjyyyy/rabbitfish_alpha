# Validity cards — grok-preflight paper (v0.17 PM)

*Claim tiers follow `docs/validity-card.md` / The Alpha Illusion. This is paper
trading research, not an equity-factor library entry.*

### grok_preflight_live_limits  —  tier: **none** (below research-aid performance claim)

> A 7-gate Solana memecoin safety filter under paper trading. Early priced outcomes
> are negative. Allowed wording: descriptive funnel and P&L only — **not** “an edge”.

| Check | OK | Detail |
|---|---|---|
| paper_only | yes | No execution code in this repo; outcomes from separate Crypto Trading bot |
| source_dump_hashed | yes | PM SHA-256 `ac63d5…a1`; AM dump archived `paper-db-dump-am.sql` |
| primary_cell_ok_only | yes | pending/dead/no_position excluded from n; dead counted separately |
| costs_modelled | partial | Sell-sim loss cap only; priority fees / full slippage not a full execution model |
| multiple_testing_DSR | NO | Cumulative **42** distinct tweaks; no Deflated Sharpe ≥ 0.95 on GO book |
| holdout_clean | partial | AM tweaks retested on NEW-since-AM checks; 24h/72h still pending |
| forward_evidence | NO | Not an alphalab forward-week preregistration |

Paper GO 1h (PM): n=59, win 10.2%, median **−37.5%**, mean −35.7%, worst −97.1%,
best +135.8%, total **−1.0525 SOL**. GO 6h: n=45, median **−51.7%**,
total **−1.1484 SOL**. Longest-elapsed: n=60, median −51.5%, total −1.3855 SOL.

### tweak_max_order_pct_5  —  tier: **none** (weak OOS-consistent curiosity)

> Loosen live order-cap 2% → 5%. Beat AM baseline in-sample and kept positive
> Δ median on NEW-since-AM checks. Absolute median still ~−23%. **Not promoted.**

| Check | OK | Detail |
|---|---|---|
| mechanism | weak | More depth tolerance; hard LP/no-pool fails unchanged |
| am_in_sample | yes | 1h med −16.4% vs baseline −22.9% (n=38), Δ +6.5 pp |
| true_oos_new | yes | NEW 1h med −22.6% vs NEW baseline −40.1% (n=46), Δ +17.5 pp |
| absolute_edge | NO | Still largely negative returns |
| multiple_testing | NO | One of 42 cumulative trials |
| promotion | NO | Confidence **low** |

### tweak_max_order_pct_5_holders_20  —  tier: **none** (in-sample only)

> Combo first tried at PM. Best full-sample 1h median among partial=0 variants
> (−10.6%, Δ +26.9). **Not a holdout** — invented with PM dump visible.

| Check | OK | Detail |
|---|---|---|
| am_preregistered | NO | New at PM |
| same_day_new_split | descriptive | NEW Δ +24.2 pp — not discovery OOS |
| absolute_edge | NO | Median still negative |
| promotion | NO | Wait for a later harvest |

### exit_rules_tp_sl_horizon  —  tier: **none** (falsified on this dump)

> Take-profit / stop / prefer-6h rules using discrete Jupiter 1h/6h quotes.
> All underperformed the baseline 1h mark on full and NEW GO books.

| Check | OK | Detail |
|---|---|---|
| tested | yes | `exit_tp20_sl40_else_6h`, `exit_sl50_else_6h`, `exit_tp10_else_6h`, `exit_always_6h` |
| beat_baseline_1h | NO | Δ median negative on full and NEW |
| path_dependent | NO | Counterfactual on horizon prints only, not intrabar path |

### external_pumpfun_graduates_last7d  —  tier: **historical-backtest context only**

> Attached PIT backtest (not paper.db). GO 24h median −95.0% (n=20), DSR 0.0.
> Two gates unavailable PIT. Prior that graduates are brutal — not live evidence.
