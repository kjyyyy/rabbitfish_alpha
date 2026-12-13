# Gate / strategy tweak ledger (grok-preflight paper)

*Research ledger, not advice. Nothing here places orders.*

Every threshold / ignore-gate / exit / sizing idea tried against recorded `gates_json` + Jupiter outcome quotes. **Cumulative distinct trials: 42** (28 AM gate/threshold variants in v0.17 AM, + 14 new PM ideas). Re-measuring an earlier tweak on newer data is an out-of-sample check, not a new trial.

## Multiple-testing caveat

With **I = 42** trials on overlapping paper samples, the expected max Sharpe under pure noise is roughly √(2 log I) (≈ 2.73 in Sharpe-like units). López de Prado notes ~20 iterations can manufacture a false edge at conventional significance. **No tweak is promoted** unless it beats baseline on a pre-registered later window; even then confidence stays low while n is tens of GO positions, fees/slippage are incomplete, and memecoin Jupiter quotes are unreliable.

## How to read columns

| Column | Meaning |
|---|---|
| AM 1h | In-sample on AM dump (max check 09:17 UTC) |
| PM full 1h | Same variant on the full PM dump (all checks through ~21:45 UTC) |
| OOS NEW 1h | Checks with `ts` **after** AM max only (true post-AM sample) |
| Held OOS? | Did Δ median vs NEW baseline stay ≥ 0 when AM Δ median was > 0? |

Primary cell: 1h `ok` only (pending/dead/no_position excluded from n).
Variant PnL standardised to **0.05 SOL** notional.

## AM cohort (28 variants from v0.17 AM harvest)

| variant | AM n | AM med% | AM Δmed | PM full n | PM full med% | OOS n | OOS med% | OOS Δmed vs NEW baseline | held_oos |
|---|---|---|---|---|---|---|---|---|---|
| `baseline_live_limits` | 25 | -22.9 | 0.0 | 59 | -37.5 | 32 | -40.1 | 0.0 | — |
| `ignore_gate_1_authority` | 25 | -22.9 | 0.0 | 59 | -37.5 | 32 | -40.1 | 0.0 | was_not_better_AM |
| `ignore_gate_2_sell_sim` | 27 | -24.6 | -1.7 | 82 | -54.5 | 53 | -61.2 | -21.1 | was_not_better_AM |
| `ignore_gate_3_liquidity` | 113 | -4.3 | 18.6 | 310 | -4.2 | 189 | -4.0 | 36.1 | yes |
| `ignore_gate_4_holders` | 37 | -24.6 | -1.7 | 78 | -40.1 | 39 | -41.3 | -1.2 | was_not_better_AM |
| `ignore_gate_5_creator` | 25 | -22.9 | 0.0 | 59 | -37.5 | 32 | -40.1 | 0.0 | was_not_better_AM |
| `ignore_gate_6_chase_impact` | 29 | -24.6 | -1.7 | 76 | -41.1 | 45 | -42.9 | -2.8 | was_not_better_AM |
| `ignore_gate_7_freshness` | 25 | -22.9 | 0.0 | 59 | -37.5 | 32 | -40.1 | 0.0 | was_not_better_AM |
| `sell_sim_max_loss_5` | 24 | -22.7 | 0.2 | 58 | -36.4 | 32 | -40.1 | 0.0 | yes |
| `sell_sim_max_loss_10` | 25 | -22.9 | 0.0 | 59 | -37.5 | 32 | -40.1 | 0.0 | was_not_better_AM |
| `sell_sim_max_loss_15` | 25 | -22.9 | 0.0 | 62 | -36.4 | 35 | -39.3 | 0.8 | was_not_better_AM |
| `sell_sim_max_loss_20` | 25 | -22.9 | 0.0 | 62 | -36.4 | 35 | -39.3 | 0.8 | was_not_better_AM |
| `max_order_pct_1` | 18 | -45.9 | -23.0 | 46 | -45.9 | 26 | -49.7 | -9.6 | was_not_better_AM |
| `max_order_pct_2` | 25 | -22.9 | 0.0 | 59 | -37.5 | 32 | -40.1 | 0.0 | was_not_better_AM |
| `max_order_pct_3` | 30 | -20.8 | 2.1 | 72 | -24.1 | 40 | -26.8 | 13.3 | yes |
| `max_order_pct_5` | 38 | -16.4 | 6.5 | 87 | -20.3 | 46 | -22.6 | 17.5 | yes |
| `holders_top10_20` | 7 | -20.3 | 2.6 | 17 | -24.6 | 9 | -30.2 | 9.9 | yes |
| `holders_top10_30` | 25 | -22.9 | 0.0 | 59 | -37.5 | 32 | -40.1 | 0.0 | was_not_better_AM |
| `holders_top10_40` | 34 | -31.2 | -8.3 | 72 | -40.1 | 36 | -41.1 | -1.0 | was_not_better_AM |
| `holders_top10_50` | 34 | -31.2 | -8.3 | 74 | -40.1 | 38 | -41.1 | -1.0 | was_not_better_AM |
| `max_impact_pct_1` | 13 | -17.9 | 5.0 | 28 | -38.3 | 15 | -59.1 | -19.0 | no |
| `max_impact_pct_3` | 25 | -22.9 | 0.0 | 59 | -37.5 | 32 | -40.1 | 0.0 | was_not_better_AM |
| `max_impact_pct_5` | 27 | -22.9 | 0.0 | 63 | -37.4 | 34 | -38.4 | 1.7 | was_not_better_AM |
| `max_impact_pct_8` | 28 | -23.8 | -0.9 | 64 | -37.5 | 34 | -38.4 | 1.7 | was_not_better_AM |
| `max_chase_pct_5` | 25 | -22.9 | 0.0 | 57 | -37.5 | 30 | -40.1 | 0.0 | was_not_better_AM |
| `max_chase_pct_10` | 25 | -22.9 | 0.0 | 57 | -37.5 | 30 | -40.1 | 0.0 | was_not_better_AM |
| `max_chase_pct_15` | 25 | -22.9 | 0.0 | 59 | -37.5 | 32 | -40.1 | 0.0 | was_not_better_AM |
| `max_chase_pct_25` | 25 | -22.9 | 0.0 | 59 | -37.5 | 32 | -40.1 | 0.0 | was_not_better_AM |

## New PM ideas (first tried on this harvest)

The NEW column for these rows is a **same-day cohort split**, not a discovery holdout — these ideas were invented with the PM dump visible. True OOS for them requires a later harvest.

| variant | family | rationale / source | full n | full med% | full Δmed | OOS n | OOS med% | OOS Δmed | notes |
|---|---|---|---|---|---|---|---|---|---|
| `max_order_pct_5_impact_1` | combo_threshold | Combine AM median leader (order cap 5%) with AM runner-up flavour (impact ≤ 1%). | 56 | -13.7 | 23.8 | 29 | -19.7 | 20.4 | First combo try — counts as a new trial. |
| `max_order_pct_5_holders_20` | combo_threshold | Looser order cap + tighter holder concentration (liquidity vs insider risk). | 45 | -10.6 | 26.9 | 23 | -15.9 | 24.2 | From AM: holders_top10_20 had better median but tiny n=7. |
| `max_order_pct_3_impact_1` | combo_threshold | Milder order relaxation (3%) with tight impact. | 41 | -19.3 | 18.2 | 23 | -21.6 | 18.5 | Less aggressive than order=5 combo. |
| `sell_sim_5_order_5` | combo_threshold | Tighter round-trip loss cap (5%) with looser order cap (5%). | 86 | -20.2 | 17.3 | 46 | -22.6 | 17.5 | Trade sell-sim strictness for more depth tolerance. |
| `tight_order1_impact1_holders20` | combo_threshold | Very tight liquidity + impact + holders bundle. | 2 | -73.9 | -36.4 | 2 | -73.9 | -33.8 | Safety-first stack; expect fewer GOs. |
| `dexscreener_source_only` | source_filter | Keep only DexScreener-profile GOs / promotions. Bot finding: RugCheck new is mostly Jupiter NO_ROUTES (INSIGHTS.md). | 51 | -30.2 | 7.3 | 26 | -34.7 | 5.4 | Selection filter on recorded source, not a gate threshold. |
| `size_half_0.025` | sizing | Halve paper notional to 0.025 SOL (percent returns unchanged; PnL scales). | 59 | -37.5 | 0.0 | 32 | -40.1 | 0.0 | Risk budget / Kelly-style smaller bets under uncertainty. |
| `exit_always_1h` | exit | Holding-horizon choice: mark-to-market at +1h only (memecoin half-life often < few hours; cf. graduates backtest 1h vs 24h decay). | 59 | -37.5 | 0.0 | 32 | -40.1 | 0.0 | Compare to baseline 1h cell (identical selection). |
| `exit_always_6h` | exit | Holding-horizon choice: prefer +6h quote when present else +1h. | 60 | -51.5 | -14.0 | 33 | -49.0 | -8.9 | Tests whether waiting helps on this book. |
| `exit_prefer_longest_1h6h` | exit | Bot-style longest elapsed among 1h/6h on the GO book. | 60 | -51.5 | -14.0 | 33 | -49.0 | -8.9 | Same selection as baseline; different exit mark. |
| `exit_tp20_sl40_else_6h` | exit | Take-profit +20% / stop −40% at 1h using available quote; else hold to 6h. Classic discretionary exit scaffolding; not path-dependent intrabar. | 59 | -45.8 | -8.3 | 32 | -46.9 | -6.8 | Counterfactual on discrete Jupiter prints only. |
| `exit_sl50_else_6h` | exit | Stop −50% at 1h else hold to 6h — cut left-tail early. | 59 | -51.7 | -14.2 | 32 | -50.3 | -10.2 | Inspired by large left-tail in memecoin returns (backtest fell-90% ~70%). |
| `exit_tp10_else_6h` | exit | Take +10% at 1h else hold to 6h — bank small winners in a negative-drift book. | 59 | -51.7 | -14.2 | 32 | -50.3 | -10.2 | Symmetric to stop idea; low bar given negative median. |
| `exit_dead_1h_as_m100` | exit_sensitivity | Treat 1h `dead` (no Jupiter sell route) as −100% on the GO book. | 60 | -38.4 | -0.9 | 33 | -40.9 | -0.8 | Honest dead handling; primary cells still exclude dead. |

## Promotion rule (this lab)

A tweak may be labelled **candidate** only if: (1) Δ median vs baseline ≥ 0 on the OOS NEW window, (2) n_OOS is not trivially smaller in a way that selects away the left tail without a mechanism, (3) partial ignore-gate promotions are excluded, and (4) the cumulative trial count is disclosed. Even then confidence is **low** until 24h/72h outcomes exist and a later harvest replicates.

Generated by `v0.17-2026-12-13` / `PM` via `analyze_paper_dump.py`. Baseline NEW median (OOS): **-40.1**%.
