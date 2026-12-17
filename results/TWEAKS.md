# Gate / strategy tweak ledger (grok-preflight paper)

*Research ledger, not advice. Nothing here places orders.*

Every threshold / ignore-gate / exit / sizing idea tried against recorded `gates_json` + Jupiter outcome quotes. **Cumulative distinct trials: 75** (71 prior through v0.20 PM, + 4 new in v0.21 AM). Re-measuring an earlier tweak on newer data is an out-of-sample check, not a new trial. v0.18 AM, v0.18 PM, v0.19 AM, v0.19 PM, v0.20 AM, and v0.20 PM ledger columns are **frozen** (`sources/variants-am.csv`, `variants_oos-am.csv`, `variants-pm.csv`, `variants_oos-pm.csv`, `variants-v019-am.csv`, `variants_oos-v019-am.csv`, `variants-v019-pm.csv`, `variants_oos-v019-pm.csv`, `variants-v020-am.csv`, `variants_oos-v020-am.csv`, `variants-v020-pm.csv`, `variants_oos-v020-pm.csv`).

## Multiple-testing caveat

With **I = 75** trials on overlapping paper samples, the expected max Sharpe under pure noise is roughly √(2 log I) (≈ 2.94 in Sharpe-like units). López de Prado notes ~20 iterations can manufacture a false edge at conventional significance. **No tweak is promoted** unless it beats baseline on a pre-registered later window; even then confidence stays low while n is tens–low hundreds of GO positions, fees/slippage are incomplete, and memecoin Jupiter quotes are unreliable.

## How to read columns

| Column | Meaning |
|---|---|
| AM 1h | In-sample on v0.17 AM dump (max check 09:17 UTC 13 Dec) |
| PM 1h | Full v0.17 PM dump (~21:45 UTC 13 Dec) |
| v0.18 AM 1h | Full AM dump through 09:39 UTC 14 Dec (frozen) |
| OOS post-PM 1h | Checks after v0.17 PM max, scored at the v0.18 AM harvest (frozen) |
| v0.18 PM 1h | Full evening dump through ~21:42 UTC 14 Dec (frozen) |
| OOS post-AM 1h | Checks after v0.18 AM max, scored at the v0.18 PM harvest (frozen) |
| v0.19 AM 1h | Full morning dump through ~09:43 UTC 15 Dec (frozen) |
| OOS post-v018-PM 1h | Checks after v0.18 PM max, scored at the v0.19 AM harvest (frozen) |
| v0.19 PM 1h | Full evening dump through ~21:40 UTC 15 Dec (frozen) |
| OOS post-v019-AM 1h | Checks after v0.19 AM max, scored at the v0.19 PM harvest (frozen) |
| v0.20 AM 1h | Full morning dump through ~09:35 UTC 16 Dec (frozen) |
| OOS post-v019-PM 1h | Checks after v0.19 PM max, scored at the v0.20 AM harvest (frozen) |
| v0.20 PM 1h | Full evening dump through ~21:43 UTC 16 Dec (frozen) |
| OOS post-v020-AM 1h | Checks after v0.20 AM max, scored at the v0.20 PM harvest (frozen) |
| v0.21 AM 1h | Full morning dump through ~09:18 UTC 17 Dec |
| OOS post-v020-PM 1h | Checks with `ts` **after** v0.20 PM max (2026-12-16T21:43:17.513350+00:00). True holdout for tweaks invented through the evening harvest, including the four v0.20 PM ideas. |
| Held? | Δ median vs that window's baseline ≥ 0, and only if the variant was already better than baseline when it was invented. |

Primary cell: 1h `ok` only (pending/dead/no_position excluded from n).
Variant PnL standardised to **0.05 SOL** notional (except sizing variants).
24h / 72h cells are reported in `variants.csv` / RESULTS when n is large enough.

## Prior AM cohort (28 variants from v0.17 AM)

| variant | AM n | AM med% | AM Δmed | PM n | PM med% | v0.18 n | v0.18 med% | OOS n | OOS med% | OOS Δmed | held_oos_post_PM |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `baseline_live_limits` | 25 | -22.9 | 0.0 | 59 | -37.5 | 101 | -44.7 | 34 | -49.3 | 0.0 | — |
| `ignore_gate_1_authority` | 25 | -22.9 | 0.0 | 59 | -37.5 | 103 | -43.1 | 36 | -46.7 | 2.6 | was_not_better_AM |
| `ignore_gate_2_sell_sim` | 27 | -24.6 | -1.7 | 82 | -54.5 | 151 | -62.1 | 59 | -63.1 | -13.8 | was_not_better_AM |
| `ignore_gate_3_liquidity` | 113 | -4.3 | 18.6 | 310 | -4.2 | 696 | -4.0 | 339 | -3.9 | 45.4 | yes |
| `ignore_gate_4_holders` | 37 | -24.6 | -1.7 | 78 | -40.1 | 142 | -45.3 | 55 | -50.8 | -1.5 | was_not_better_AM |
| `ignore_gate_5_creator` | 25 | -22.9 | 0.0 | 59 | -37.5 | 104 | -45.3 | 37 | -50.9 | -1.6 | was_not_better_AM |
| `ignore_gate_6_chase_impact` | 29 | -24.6 | -1.7 | 76 | -41.1 | 147 | -44.7 | 60 | -46.7 | 2.6 | was_not_better_AM |
| `ignore_gate_7_freshness` | 25 | -22.9 | 0.0 | 59 | -37.5 | 101 | -44.7 | 34 | -49.3 | 0.0 | was_not_better_AM |
| `sell_sim_max_loss_5` | 24 | -22.7 | 0.2 | 58 | -36.4 | 100 | -43.9 | 34 | -49.3 | 0.0 | yes |
| `sell_sim_max_loss_10` | 25 | -22.9 | 0.0 | 59 | -37.5 | 101 | -44.7 | 34 | -49.3 | 0.0 | was_not_better_AM |
| `sell_sim_max_loss_15` | 25 | -22.9 | 0.0 | 62 | -36.4 | 106 | -43.9 | 36 | -49.3 | 0.0 | was_not_better_AM |
| `sell_sim_max_loss_20` | 25 | -22.9 | 0.0 | 62 | -36.4 | 106 | -43.9 | 36 | -49.3 | 0.0 | was_not_better_AM |
| `max_order_pct_1` | 18 | -45.9 | -23.0 | 46 | -45.9 | 81 | -54.7 | 27 | -58.4 | -9.1 | was_not_better_AM |
| `max_order_pct_2` | 25 | -22.9 | 0.0 | 59 | -37.5 | 101 | -44.7 | 34 | -49.3 | 0.0 | was_not_better_AM |
| `max_order_pct_3` | 30 | -20.8 | 2.1 | 72 | -24.1 | 122 | -33.6 | 42 | -38.9 | 10.4 | yes |
| `max_order_pct_5` | 38 | -16.4 | 6.5 | 87 | -20.3 | 146 | -24.6 | 50 | -28.0 | 21.3 | yes |
| `holders_top10_20` | 7 | -20.3 | 2.6 | 17 | -24.6 | 23 | -24.6 | 6 | -20.8 | 28.5 | yes |
| `holders_top10_30` | 25 | -22.9 | 0.0 | 59 | -37.5 | 101 | -44.7 | 34 | -49.3 | 0.0 | was_not_better_AM |
| `holders_top10_40` | 34 | -31.2 | -8.3 | 72 | -40.1 | 124 | -46.1 | 43 | -52.6 | -3.3 | was_not_better_AM |
| `holders_top10_50` | 34 | -31.2 | -8.3 | 74 | -40.1 | 129 | -46.0 | 46 | -51.9 | -2.6 | was_not_better_AM |
| `max_impact_pct_1` | 13 | -17.9 | 5.0 | 28 | -38.3 | 56 | -50.9 | 23 | -50.9 | -1.6 | no |
| `max_impact_pct_3` | 25 | -22.9 | 0.0 | 59 | -37.5 | 101 | -44.7 | 34 | -49.3 | 0.0 | was_not_better_AM |
| `max_impact_pct_5` | 27 | -22.9 | 0.0 | 63 | -37.4 | 109 | -44.7 | 38 | -50.0 | -0.7 | was_not_better_AM |
| `max_impact_pct_8` | 28 | -23.8 | -0.9 | 64 | -37.5 | 114 | -43.9 | 41 | -49.1 | 0.2 | was_not_better_AM |
| `max_chase_pct_5` | 25 | -22.9 | 0.0 | 57 | -37.5 | 98 | -44.9 | 33 | -50.8 | -1.5 | was_not_better_AM |
| `max_chase_pct_10` | 25 | -22.9 | 0.0 | 57 | -37.5 | 98 | -44.9 | 33 | -50.8 | -1.5 | was_not_better_AM |
| `max_chase_pct_15` | 25 | -22.9 | 0.0 | 59 | -37.5 | 101 | -44.7 | 34 | -49.3 | 0.0 | was_not_better_AM |
| `max_chase_pct_25` | 25 | -22.9 | 0.0 | 59 | -37.5 | 101 | -44.7 | 34 | -49.3 | 0.0 | was_not_better_AM |

## Prior PM ideas (14 from v0.17 PM) — first true OOS on post-PM window

These were invented with the PM dump visible. The OOS column here is the first **calendar holdout** after that invention (checks after 2026-12-13 21:45:04 UTC).

| variant | PM n | PM med% | v0.18 n | v0.18 med% | OOS n | OOS med% | OOS Δmed | held_oos_post_PM |
|---|---|---|---|---|---|---|---|---|
| `max_order_pct_5_impact_1` | 56 | -13.7 | 101 | -20.3 | 39 | -27.4 | 21.9 | yes |
| `max_order_pct_5_holders_20` | 45 | -10.6 | 68 | -15.2 | 22 | -18.5 | 30.8 | yes |
| `max_order_pct_3_impact_1` | 41 | -19.3 | 77 | -27.4 | 31 | -45.5 | 3.8 | yes |
| `sell_sim_5_order_5` | 86 | -20.2 | 145 | -24.5 | 50 | -28.0 | 21.3 | yes |
| `tight_order1_impact1_holders20` | 2 | -73.9 | 3 | -83.2 | 1 | -83.2 | -33.9 | was_not_better_PM |
| `dexscreener_source_only` | 51 | -30.2 | 81 | -45.5 | 23 | -50.8 | -1.5 | no |
| `size_half_0.025` | 59 | -37.5 | 101 | -44.7 | 34 | -49.3 | 0.0 | was_not_better_PM |
| `exit_always_1h` | 59 | -37.5 | 101 | -44.7 | 34 | -49.3 | 0.0 | was_not_better_PM |
| `exit_always_6h` | 60 | -51.5 | 102 | -58.7 | 34 | -50.7 | -1.4 | was_not_better_PM |
| `exit_prefer_longest_1h6h` | 60 | -51.5 | 102 | -58.7 | 34 | -50.7 | -1.4 | was_not_better_PM |
| `exit_tp20_sl40_else_6h` | 59 | -45.8 | 101 | -50.9 | 34 | -50.9 | -1.6 | was_not_better_PM |
| `exit_sl50_else_6h` | 59 | -51.7 | 101 | -58.4 | 34 | -50.9 | -1.6 | was_not_better_PM |
| `exit_tp10_else_6h` | 59 | -51.7 | 101 | -58.4 | 34 | -50.7 | -1.4 | was_not_better_PM |
| `exit_dead_1h_as_m100` | 60 | -38.4 | 102 | -44.9 | 34 | -49.3 | 0.0 | was_not_better_PM |

## New AM ideas (first tried on v0.18 AM harvest) — frozen

Invented at AM time with the growing dump visible; the post-PM OOS split for these is a **same-morning cohort split**, not a discovery holdout. Frozen from `sources/variants-am.csv` / `variants_oos-am.csv`.

| variant | family | rationale / source | full n | full med% | full Δmed | OOS n | OOS med% | OOS Δmed | notes |
|---|---|---|---|---|---|---|---|---|---|
| `chase_nonpositive` | chase_filter | Keep recorded GOs only when chase_pct ≤ 0 at entry (source: H2 entry-lag / late-buyer mechanism; Gafarov). | 87 | -40.3 | 4.4 | 29 | -45.5 | 3.8 | Uses recorded chase metric; ~85% of GOs already ≤ 0. |
| `dex_only_max_order_5` | combo_source_threshold | DexScreener-only GOs under max_order_pct=5 (source: combine PM dexscreener_source_only with AM OOS curiosity). | 100 | -24.1 | 20.6 | 26 | -46.7 | 2.6 | New combo trial. |
| `exit_prefer_longest_1h6h24h` | exit | Bot-style longest elapsed among 1h/6h/24h now that 24h quotes exist (source: first 24h ok rows in this dump). | 102 | -63.6 | -18.9 | 34 | -50.7 | -1.4 | Exit mark only; same GO selection as baseline. |
| `holders_top10_25` | threshold | Interpolate holders cap between live 30% and prior curiosity 20% (source: holders_top10_20 tiny-n OOS hold in v0.17). | 66 | -41.1 | 3.6 | 23 | -39.7 | 9.6 | New grid point. |
| `max_order_5_holders_20_chase0` | combo_threshold | PM best combo + non-positive chase (source: max_order_pct_5_holders_20 + H2 lag filter). | 21 | -22.9 | 21.8 | 6 | -20.8 | 28.5 | New combo; invented at AM. |
| `max_order_pct_8` | threshold | Further loosen order cap beyond the AM/PM curiosity at 5% (source: extend max_order_pct_5 ladder). | 160 | -21.4 | 23.3 | 55 | -24.8 | 24.5 | Counts as a new trial even though family continues an earlier lever. |
| `pool_quote_usd_min_1000` | depth_floor | Keep recorded GOs only when pool_quote_usd ≥ 1000 (source: H1 capacity theme + INSIGHTS thin-pool runners). | 66 | -64.3 | -19.6 | 23 | -63.0 | -13.7 | Selection filter on GO book; does not promote rejects. |
| `promote_order_near_miss_2_to_5` | threshold_promote | Promote liquidity rejects whose recorded order_pct_of_pool is in (2%, 5%] (INSIGHTS 2026-12-14: only 1 of 14 liquidity 2x-runners was a depth near-miss; still the cleanest numeric replay of the depth cap). | 146 | -24.6 | 20.1 | 50 | -28.0 | 21.3 | Hard LP-lock / unpaired-pool fails stay out. |

## v0.18 PM remeasure and post-AM holdout (frozen; not new trials)

Full evening dump through 2026-12-14T21:42:10, and checks after 2026-12-14T09:39:18. Frozen from `sources/variants-pm.csv` / `variants_oos-pm.csv`. Not recomputed on the v0.19 dump.

| variant | PM n | PM med% | PM Δmed | post-AM n | post-AM med% | post-AM Δmed | partial | held_post_AM |
|---|---|---|---|---|---|---|---|---|
| `baseline_live_limits` | 164 | -42.1 | 0.0 | 54 | -38.4 | 0.0 | 0 | — |
| `ignore_gate_1_authority` | 168 | -40.6 | 1.5 | 56 | -35.6 | 2.8 | 367 | was_not_better_before |
| `ignore_gate_2_sell_sim` | 233 | -54.7 | -12.6 | 71 | -47.4 | -9.0 | 1181 | was_not_better_before |
| `ignore_gate_3_liquidity` | 1008 | -4.1 | 38.0 | 278 | -4.4 | 34.0 | 991 | yes |
| `ignore_gate_4_holders` | 227 | -45.5 | -3.4 | 74 | -46.9 | -8.5 | 73 | was_not_better_before |
| `ignore_gate_5_creator` | 170 | -43.3 | -1.2 | 57 | -38.9 | -0.5 | 6 | was_not_better_before |
| `ignore_gate_6_chase_impact` | 215 | -43.1 | -1.0 | 59 | -42.3 | -3.9 | 53 | was_not_better_before |
| `ignore_gate_7_freshness` | 164 | -42.1 | 0.0 | 54 | -38.4 | 0.0 | 0 | was_not_better_before |
| `sell_sim_max_loss_5` | 163 | -41.3 | 0.8 | 54 | -38.4 | 0.0 | 0 | yes |
| `sell_sim_max_loss_10` | 164 | -42.1 | 0.0 | 54 | -38.4 | 0.0 | 0 | was_not_better_before |
| `sell_sim_max_loss_15` | 171 | -41.3 | 0.8 | 56 | -38.4 | 0.0 | 0 | was_not_better_before |
| `sell_sim_max_loss_20` | 171 | -41.3 | 0.8 | 56 | -38.4 | 0.0 | 0 | was_not_better_before |
| `max_order_pct_1` | 132 | -48.5 | -6.4 | 44 | -46.2 | -7.8 | 0 | was_not_better_before |
| `max_order_pct_2` | 164 | -42.1 | 0.0 | 54 | -38.4 | 0.0 | 0 | was_not_better_before |
| `max_order_pct_3` | 187 | -33.6 | 8.5 | 56 | -35.6 | 2.8 | 0 | yes |
| `max_order_pct_5` | 222 | -25.3 | 16.8 | 67 | -27.0 | 11.4 | 0 | yes |
| `holders_top10_20` | 45 | -27.7 | 14.4 | 17 | -29.8 | 8.6 | 0 | yes |
| `holders_top10_30` | 164 | -42.1 | 0.0 | 54 | -38.4 | 0.0 | 0 | was_not_better_before |
| `holders_top10_40` | 198 | -45.9 | -3.8 | 63 | -45.0 | -6.6 | 0 | was_not_better_before |
| `holders_top10_50` | 207 | -46.0 | -3.9 | 67 | -47.4 | -9.0 | 0 | was_not_better_before |
| `max_impact_pct_1` | 77 | -45.5 | -3.4 | 16 | -27.3 | 11.1 | 0 | yes |
| `max_impact_pct_3` | 164 | -42.1 | 0.0 | 54 | -38.4 | 0.0 | 0 | was_not_better_before |
| `max_impact_pct_5` | 174 | -42.7 | -0.6 | 56 | -40.6 | -2.2 | 0 | was_not_better_before |
| `max_impact_pct_8` | 180 | -42.7 | -0.6 | 57 | -42.3 | -3.9 | 0 | was_not_better_before |
| `max_chase_pct_5` | 156 | -42.1 | 0.0 | 49 | -37.9 | 0.5 | 0 | was_not_better_before |
| `max_chase_pct_10` | 159 | -41.3 | 0.8 | 52 | -35.6 | 2.8 | 0 | was_not_better_before |
| `max_chase_pct_15` | 164 | -42.1 | 0.0 | 54 | -38.4 | 0.0 | 0 | was_not_better_before |
| `max_chase_pct_25` | 164 | -42.1 | 0.0 | 54 | -38.4 | 0.0 | 0 | was_not_better_before |
| `max_order_pct_5_impact_1` | 135 | -20.5 | 21.6 | 29 | -18.0 | 20.4 | 0 | yes |
| `max_order_pct_5_holders_20` | 103 | -18.0 | 24.1 | 30 | -23.2 | 15.2 | 0 | yes |
| `max_order_pct_3_impact_1` | 100 | -27.2 | 14.9 | 18 | -26.9 | 11.5 | 0 | yes |
| `sell_sim_5_order_5` | 221 | -25.3 | 16.8 | 67 | -27.0 | 11.4 | 0 | yes |
| `tight_order1_impact1_holders20` | 5 | -60.5 | -18.4 | 1 | -43.0 | -4.6 | 0 | was_not_better_before |
| `dexscreener_source_only` | 129 | -40.9 | 1.2 | 42 | -31.6 | 6.8 | 0 | yes |
| `size_half_0.025` | 164 | -42.1 | 0.0 | 54 | -38.4 | 0.0 | 0 | was_not_better_before |
| `exit_always_1h` | 164 | -42.1 | 0.0 | 54 | -38.4 | 0.0 | 0 | was_not_better_before |
| `exit_always_6h` | 165 | -51.7 | -9.6 | 54 | -44.9 | -6.5 | 0 | was_not_better_before |
| `exit_prefer_longest_1h6h` | 165 | -51.7 | -9.6 | 54 | -44.9 | -6.5 | 0 | was_not_better_before |
| `exit_tp20_sl40_else_6h` | 164 | -46.6 | -4.5 | 54 | -40.9 | -2.5 | 0 | was_not_better_before |
| `exit_sl50_else_6h` | 164 | -51.5 | -9.4 | 54 | -44.9 | -6.5 | 0 | was_not_better_before |
| `exit_tp10_else_6h` | 164 | -49.6 | -7.5 | 54 | -41.8 | -3.4 | 0 | was_not_better_before |
| `exit_dead_1h_as_m100` | 165 | -43.0 | -0.9 | 54 | -38.4 | 0.0 | 0 | was_not_better_before |
| `promote_order_near_miss_2_to_5` | 222 | -25.3 | 16.8 | 67 | -27.0 | 11.4 | 64 | yes |
| `max_order_pct_8` | 242 | -23.6 | 18.5 | 72 | -25.7 | 12.7 | 0 | yes |
| `holders_top10_25` | 106 | -39.5 | 2.6 | 33 | -37.9 | 0.5 | 0 | yes |
| `pool_quote_usd_min_1000` | 110 | -62.5 | -20.4 | 40 | -40.9 | -2.5 | 0 | was_not_better_before |
| `chase_nonpositive` | 131 | -38.0 | 4.1 | 37 | -29.8 | 8.6 | 0 | yes |
| `dex_only_max_order_5` | 151 | -25.3 | 16.8 | 45 | -26.8 | 11.6 | 0 | yes |
| `max_order_5_holders_20_chase0` | 40 | -24.9 | 17.2 | 15 | -27.7 | 10.7 | 0 | yes |
| `exit_prefer_longest_1h6h24h` | 165 | -57.1 | -15.0 | 54 | -44.9 | -6.5 | 0 | was_not_better_before |

## New PM ideas (first tried on v0.18 PM harvest) — frozen

Specified from the morning INSIGHTS note, the H1 freeze-then-holdout step, and H8's pump.fun tag. Frozen numbers from the v0.18 PM harvest.

| variant | family | rationale / source | full n | full med% | full Δmed | post-AM n | post-AM med% | post-AM Δmed | notes |
|---|---|---|---|---|---|---|---|---|---|
| `exclude_pump_suffix` | source_tag | Drop GO mints ending in pump (source: H8 pump.fun origin tag; suffix is the only free proxy in this dump). | 36 | -42.5 | -0.4 | 14 | -27.6 | 10.8 | One trial. Complement (pump-only) is reported under H8, not a second trial. |
| `exit_sl50_else_24h` | exit | If 1h <= -50% take that mark, else hold to 24h when quoted (source: AM exit family sl50_else_6h, with 24h now the later mark). | 164 | -57.1 | -15.0 | 54 | -44.9 | -6.5 | Exit mark only. Same GO selection as baseline. |
| `pool_quote_usd_min_am_go_median` | depth_floor | Keep GO only when pool_quote_usd >= 1710, the median of the AM GO book (source: H1 freeze-threshold-then-holdout). | 89 | -62.1 | -20.0 | 32 | -40.9 | -2.5 | Second depth-floor trial after pool_quote_usd_min_1000 hurt at AM. |
| `promote_lp_lock_rejects` | partial_promote | Promote liquidity rejects failed only on LP not burned/locked (source: INSIGHTS 2026-12-14 — 8 of 14 liquidity 2x-runners were LP-lock; AM near-miss tweak deliberately left this hard fail out). | 267 | -59.1 | -17.0 | 77 | -47.4 | -9.0 | Later gates often did not run. Partial. Not promotable under the lab rule. |
| `promote_pool_pair_rejects` | partial_promote | Promote liquidity rejects with no SOL/USDC/USDT pair or unclear sides (source: same INSIGHTS note — 5 of 14 liquidity runners). | 384 | -12.8 | 29.3 | 105 | -21.0 | 17.4 | Partial. Not promotable under the lab rule. |

## v0.19 AM remeasure and post-v0.18-PM holdout (frozen; not new trials)

Full morning dump through 2026-12-15T09:43:59, and checks after 2026-12-14T21:42:10. Frozen from `sources/variants-v019-am.csv` / `variants_oos-v019-am.csv`. Not recomputed on the v0.21 AM dump.

| variant | AM n | AM med% | AM Δmed | post-PM n | post-PM med% | post-PM Δmed | partial | held_post_PM |
|---|---|---|---|---|---|---|---|---|
| `baseline_live_limits` | 204 | -39.5 | 0.0 | 34 | -14.6 | 0.0 | 0 | — |
| `ignore_gate_1_authority` | 208 | -38.6 | 0.9 | 34 | -14.6 | 0.0 | 398 | was_not_better_before |
| `ignore_gate_2_sell_sim` | 280 | -49.9 | -10.4 | 39 | -17.5 | -2.9 | 1266 | was_not_better_before |
| `ignore_gate_3_liquidity` | 1112 | -4.2 | 35.3 | 61 | -6.3 | 8.3 | 1048 | yes |
| `ignore_gate_4_holders` | 273 | -44.7 | -5.2 | 35 | -14.7 | -0.1 | 74 | was_not_better_before |
| `ignore_gate_5_creator` | 210 | -40.2 | -0.7 | 34 | -14.6 | 0.0 | 7 | was_not_better_before |
| `ignore_gate_6_chase_impact` | 258 | -41.0 | -1.5 | 35 | -14.5 | 0.1 | 55 | was_not_better_before |
| `ignore_gate_7_freshness` | 204 | -39.5 | 0.0 | 34 | -14.6 | 0.0 | 0 | was_not_better_before |
| `sell_sim_max_loss_5` | 202 | -39.1 | 0.4 | 33 | -14.5 | 0.1 | 0 | yes |
| `sell_sim_max_loss_10` | 204 | -39.5 | 0.0 | 34 | -14.6 | 0.0 | 0 | was_not_better_before |
| `sell_sim_max_loss_15` | 211 | -39.3 | 0.2 | 34 | -14.6 | 0.0 | 0 | was_not_better_before |
| `sell_sim_max_loss_20` | 211 | -39.3 | 0.2 | 34 | -14.6 | 0.0 | 0 | was_not_better_before |
| `max_order_pct_1` | 161 | -47.4 | -7.9 | 23 | -42.4 | -27.8 | 0 | was_not_better_before |
| `max_order_pct_2` | 204 | -39.5 | 0.0 | 34 | -14.6 | 0.0 | 0 | was_not_better_before |
| `max_order_pct_3` | 234 | -29.2 | 10.3 | 40 | -14.6 | 0.0 | 0 | yes |
| `max_order_pct_5` | 272 | -24.8 | 14.7 | 42 | -13.7 | 0.9 | 0 | yes |
| `holders_top10_20` | 59 | -23.5 | 16.0 | 13 | -2.9 | 11.7 | 0 | yes |
| `holders_top10_30` | 204 | -39.5 | 0.0 | 34 | -14.6 | 0.0 | 0 | was_not_better_before |
| `holders_top10_40` | 240 | -44.8 | -5.3 | 34 | -14.6 | 0.0 | 0 | was_not_better_before |
| `holders_top10_50` | 251 | -45.0 | -5.5 | 35 | -14.7 | -0.1 | 0 | was_not_better_before |
| `max_impact_pct_1` | 90 | -44.5 | -5.0 | 11 | -42.4 | -27.8 | 0 | no |
| `max_impact_pct_3` | 204 | -39.5 | 0.0 | 34 | -14.6 | 0.0 | 0 | was_not_better_before |
| `max_impact_pct_5` | 214 | -39.9 | -0.4 | 34 | -14.6 | 0.0 | 0 | was_not_better_before |
| `max_impact_pct_8` | 221 | -40.2 | -0.7 | 34 | -14.6 | 0.0 | 0 | was_not_better_before |
| `max_chase_pct_5` | 196 | -39.5 | 0.0 | 34 | -14.6 | 0.0 | 0 | was_not_better_before |
| `max_chase_pct_10` | 199 | -39.3 | 0.2 | 34 | -14.6 | 0.0 | 0 | was_not_better_before |
| `max_chase_pct_15` | 204 | -39.5 | 0.0 | 34 | -14.6 | 0.0 | 0 | was_not_better_before |
| `max_chase_pct_25` | 205 | -39.3 | 0.2 | 35 | -14.5 | 0.1 | 0 | was_not_better_before |
| `max_order_pct_5_impact_1` | 158 | -20.6 | 18.9 | 19 | -19.9 | -5.3 | 0 | no |
| `max_order_pct_5_holders_20` | 127 | -16.5 | 23.0 | 21 | -5.3 | 9.3 | 0 | yes |
| `max_order_pct_3_impact_1` | 120 | -27.4 | 12.1 | 17 | -27.3 | -12.7 | 0 | no |
| `sell_sim_5_order_5` | 270 | -24.7 | 14.8 | 41 | -12.8 | 1.8 | 0 | yes |
| `tight_order1_impact1_holders20` | 6 | -71.9 | -32.4 | 1 | -98.9 | -84.3 | 0 | was_not_better_before |
| `dexscreener_source_only` | 168 | -38.6 | 0.9 | 33 | -14.5 | 0.1 | 0 | yes |
| `size_half_0.025` | 204 | -39.5 | 0.0 | 34 | -14.6 | 0.0 | 0 | was_not_better_before |
| `exit_always_1h` | 204 | -39.5 | 0.0 | 34 | -14.6 | 0.0 | 0 | was_not_better_before |
| `exit_always_6h` | 205 | -51.9 | -12.4 | 34 | -14.6 | 0.0 | 0 | was_not_better_before |
| `exit_prefer_longest_1h6h` | 205 | -51.9 | -12.4 | 34 | -14.6 | 0.0 | 0 | was_not_better_before |
| `exit_tp20_sl40_else_6h` | 204 | -46.3 | -6.8 | 34 | -14.6 | 0.0 | 0 | was_not_better_before |
| `exit_sl50_else_6h` | 204 | -51.8 | -12.3 | 34 | -14.6 | 0.0 | 0 | was_not_better_before |
| `exit_tp10_else_6h` | 204 | -48.9 | -9.4 | 34 | -14.6 | 0.0 | 0 | was_not_better_before |
| `exit_dead_1h_as_m100` | 205 | -39.7 | -0.2 | 34 | -14.6 | 0.0 | 0 | was_not_better_before |
| `promote_order_near_miss_2_to_5` | 272 | -24.8 | 14.7 | 42 | -13.7 | 0.9 | 74 | yes |
| `max_order_pct_8` | 293 | -22.5 | 17.0 | 43 | -12.8 | 1.8 | 0 | yes |
| `holders_top10_25` | 133 | -33.2 | 6.3 | 22 | -5.2 | 9.4 | 0 | yes |
| `pool_quote_usd_min_1000` | 135 | -60.5 | -21.0 | 20 | -48.9 | -34.3 | 0 | was_not_better_before |
| `chase_nonpositive` | 164 | -31.3 | 8.2 | 27 | -10.0 | 4.6 | 0 | yes |
| `dex_only_max_order_5` | 197 | -23.6 | 15.9 | 40 | -11.4 | 3.2 | 0 | yes |
| `max_order_5_holders_20_chase0` | 53 | -20.5 | 19.0 | 12 | -2.9 | 11.7 | 0 | yes |
| `exit_prefer_longest_1h6h24h` | 205 | -61.6 | -22.1 | 34 | -14.6 | 0.0 | 0 | was_not_better_before |
| `promote_lp_lock_rejects` | 311 | -50.8 | -11.3 | 35 | -14.7 | -0.1 | 141 | was_not_better_before |
| `promote_pool_pair_rejects` | 447 | -12.6 | 26.9 | 45 | -12.8 | 1.8 | 176 | yes |
| `exclude_pump_suffix` | 45 | -30.8 | 8.7 | 8 | -16.3 | -1.7 | 0 | was_not_better_before |
| `pool_quote_usd_min_am_go_median` | 111 | -60.5 | -21.0 | 17 | -52.1 | -37.5 | 0 | was_not_better_before |
| `exit_sl50_else_24h` | 204 | -57.5 | -18.0 | 34 | -14.6 | 0.0 | 0 | was_not_better_before |

## New AM ideas (first tried on v0.19 AM harvest) — frozen

Specified from the 15 Dec INSIGHTS note and the newly thick 24h outcome cell. Frozen numbers from the v0.19 AM harvest (`sources/variants-v019-am.csv` / `variants_oos-v019-am.csv`).

| variant | family | rationale / source | full n | full med% | full Δmed | post-PM n | post-PM med% | post-PM Δmed | notes |
|---|---|---|---|---|---|---|---|---|---|
| `chase_near_miss_15_to_20` | threshold_promote | Promote chase rejects with chase_pct in (15%, 20%] (source: INSIGHTS 2026-12-15 — one chase runner at +15.8% vs 15% cap). | 205 | -39.3 | 0.2 | 35 | -14.5 | 0.1 | Impact still capped at live 3%. Partial if later gates unrun. |
| `exit_always_24h` | exit | Mark the GO book at the 24h quote when available (source: 24h ok cell grew to hundreds of rows; give the horizon proper attention). | 205 | -61.6 | -22.1 | 34 | -14.6 | 0.0 | Exit mark only. Same GO selection as baseline. |
| `holders_near_miss_30_to_35` | threshold_promote | Promote holders rejects with real_top10 in (30%, 35%] (source: INSIGHTS 2026-12-15 — one holders 2x-runner was a 30.5% near miss). | 227 | -42.4 | -2.9 | 34 | -14.6 | 0.0 | Later gates may not have run on pure near-miss promotes — counted as partial. |
| `rugcheck_source_only` | source_filter | Keep only RugCheck-new GOs (source: INSIGHTS 2026-12-15 — all GO fell-90%+ marks were DexScreener). | 36 | -43.0 | -3.5 | 1 | -30.8 | -16.2 | DexScreener still dominates GO count; this is a tiny book. |

## v0.19 PM remeasure and post-v0.19-AM holdout (frozen; not new trials)

Full evening dump through 2026-12-15T21:40:51, and checks after 2026-12-15T09:43:59. Frozen from `sources/variants-v019-pm.csv` / `variants_oos-v019-pm.csv`. Not recomputed on the v0.21 AM dump.

| variant | PM n | PM med% | PM Δmed | post-AM n | post-AM med% | post-AM Δmed | partial | held_post_AM |
|---|---|---|---|---|---|---|---|---|
| `baseline_live_limits` | 255 | -40.0 | 0.0 | 48 | -42.1 | 0.0 | 0 | — |
| `ignore_gate_1_authority` | 260 | -39.4 | 0.6 | 49 | -40.0 | 2.1 | 468 | was_not_better_before |
| `ignore_gate_2_sell_sim` | 349 | -51.2 | -11.2 | 61 | -51.2 | -9.1 | 1469 | was_not_better_before |
| `ignore_gate_3_liquidity` | 1332 | -4.2 | 35.8 | 195 | -4.6 | 37.5 | 1216 | yes |
| `ignore_gate_4_holders` | 337 | -43.5 | -3.5 | 61 | -43.4 | -1.3 | 87 | was_not_better_before |
| `ignore_gate_5_creator` | 263 | -40.9 | -0.9 | 49 | -44.3 | -2.2 | 8 | was_not_better_before |
| `ignore_gate_6_chase_impact` | 317 | -41.0 | -1.0 | 55 | -40.0 | 2.1 | 63 | was_not_better_before |
| `ignore_gate_7_freshness` | 255 | -40.0 | 0.0 | 48 | -42.1 | 0.0 | 0 | was_not_better_before |
| `sell_sim_max_loss_5` | 253 | -39.7 | 0.3 | 48 | -42.1 | 0.0 | 0 | yes |
| `sell_sim_max_loss_10` | 255 | -40.0 | 0.0 | 48 | -42.1 | 0.0 | 0 | was_not_better_before |
| `sell_sim_max_loss_15` | 262 | -39.8 | 0.2 | 48 | -42.1 | 0.0 | 0 | was_not_better_before |
| `sell_sim_max_loss_20` | 262 | -39.8 | 0.2 | 48 | -42.1 | 0.0 | 0 | was_not_better_before |
| `max_order_pct_1` | 204 | -47.4 | -7.4 | 41 | -45.4 | -3.3 | 0 | was_not_better_before |
| `max_order_pct_2` | 255 | -40.0 | 0.0 | 48 | -42.1 | 0.0 | 0 | was_not_better_before |
| `max_order_pct_3` | 288 | -32.8 | 7.2 | 51 | -39.4 | 2.7 | 0 | yes |
| `max_order_pct_5` | 336 | -25.2 | 14.8 | 59 | -32.4 | 9.7 | 0 | yes |
| `holders_top10_20` | 70 | -24.9 | 15.1 | 10 | -29.4 | 12.7 | 0 | yes |
| `holders_top10_30` | 255 | -40.0 | 0.0 | 48 | -42.1 | 0.0 | 0 | was_not_better_before |
| `holders_top10_40` | 295 | -44.3 | -4.3 | 52 | -43.9 | -1.8 | 0 | was_not_better_before |
| `holders_top10_50` | 311 | -44.7 | -4.7 | 57 | -44.3 | -2.2 | 0 | was_not_better_before |
| `max_impact_pct_1` | 106 | -43.2 | -3.2 | 16 | -29.2 | 12.9 | 0 | yes |
| `max_impact_pct_3` | 255 | -40.0 | 0.0 | 48 | -42.1 | 0.0 | 0 | was_not_better_before |
| `max_impact_pct_5` | 268 | -40.2 | -0.2 | 50 | -42.1 | 0.0 | 0 | was_not_better_before |
| `max_impact_pct_8` | 278 | -40.1 | -0.1 | 53 | -39.4 | 2.7 | 0 | was_not_better_before |
| `max_chase_pct_5` | 247 | -40.0 | 0.0 | 48 | -42.1 | 0.0 | 0 | was_not_better_before |
| `max_chase_pct_10` | 250 | -39.8 | 0.2 | 48 | -42.1 | 0.0 | 0 | was_not_better_before |
| `max_chase_pct_15` | 255 | -40.0 | 0.0 | 48 | -42.1 | 0.0 | 0 | was_not_better_before |
| `max_chase_pct_25` | 258 | -40.1 | -0.1 | 50 | -44.4 | -2.3 | 0 | was_not_better_before |
| `max_order_pct_5_impact_1` | 187 | -20.2 | 19.8 | 27 | -19.5 | 22.6 | 0 | yes |
| `max_order_pct_5_holders_20` | 151 | -17.2 | 22.8 | 21 | -19.5 | 22.6 | 0 | yes |
| `max_order_pct_3_impact_1` | 139 | -27.0 | 13.0 | 19 | -24.2 | 17.9 | 0 | yes |
| `sell_sim_5_order_5` | 334 | -25.1 | 14.9 | 59 | -32.4 | 9.7 | 0 | yes |
| `tight_order1_impact1_holders20` | 8 | -71.9 | -31.9 | 2 | -48.6 | -6.5 | 0 | was_not_better_before |
| `dexscreener_source_only` | 208 | -39.8 | 0.2 | 38 | -44.9 | -2.8 | 0 | no |
| `size_half_0.025` | 255 | -40.0 | 0.0 | 48 | -42.1 | 0.0 | 0 | was_not_better_before |
| `exit_always_1h` | 255 | -40.0 | 0.0 | 48 | -42.1 | 0.0 | 0 | was_not_better_before |
| `exit_always_6h` | 256 | -52.5 | -12.5 | 48 | -52.8 | -10.7 | 0 | was_not_better_before |
| `exit_prefer_longest_1h6h` | 256 | -52.5 | -12.5 | 48 | -52.8 | -10.7 | 0 | was_not_better_before |
| `exit_tp20_sl40_else_6h` | 255 | -46.0 | -6.0 | 48 | -44.4 | -2.3 | 0 | was_not_better_before |
| `exit_sl50_else_6h` | 255 | -52.1 | -12.1 | 48 | -52.8 | -10.7 | 0 | was_not_better_before |
| `exit_tp10_else_6h` | 255 | -48.9 | -8.9 | 48 | -42.5 | -0.4 | 0 | was_not_better_before |
| `exit_dead_1h_as_m100` | 256 | -40.1 | -0.1 | 48 | -42.1 | 0.0 | 0 | was_not_better_before |
| `promote_order_near_miss_2_to_5` | 336 | -25.2 | 14.8 | 59 | -32.4 | 9.7 | 86 | yes |
| `max_order_pct_8` | 362 | -23.0 | 17.0 | 63 | -30.0 | 12.1 | 0 | yes |
| `holders_top10_25` | 172 | -36.6 | 3.4 | 36 | -39.7 | 2.4 | 0 | yes |
| `pool_quote_usd_min_1000` | 175 | -56.2 | -16.2 | 38 | -48.3 | -6.2 | 0 | was_not_better_before |
| `chase_nonpositive` | 201 | -32.2 | 7.8 | 35 | -32.2 | 9.9 | 0 | yes |
| `dex_only_max_order_5` | 239 | -25.3 | 14.7 | 40 | -44.4 | -2.3 | 0 | no |
| `max_order_5_holders_20_chase0` | 62 | -22.9 | 17.1 | 8 | -26.9 | 15.2 | 0 | yes |
| `exit_prefer_longest_1h6h24h` | 256 | -59.1 | -19.1 | 48 | -52.8 | -10.7 | 0 | was_not_better_before |
| `promote_lp_lock_rejects` | 385 | -50.8 | -10.8 | 68 | -46.6 | -4.5 | 169 | was_not_better_before |
| `promote_pool_pair_rejects` | 580 | -8.9 | 31.1 | 125 | -4.5 | 37.6 | 199 | yes |
| `exclude_pump_suffix` | 59 | -28.7 | 11.3 | 14 | -23.6 | 18.5 | 0 | was_not_better_before |
| `pool_quote_usd_min_am_go_median` | 143 | -55.9 | -15.9 | 30 | -44.8 | -2.7 | 0 | was_not_better_before |
| `exit_sl50_else_24h` | 255 | -57.5 | -17.5 | 48 | -52.8 | -10.7 | 0 | was_not_better_before |
| `holders_near_miss_30_to_35` | 281 | -43.0 | -3.0 | 51 | -43.4 | -1.3 | 26 | was_not_better_before |
| `chase_near_miss_15_to_20` | 256 | -39.8 | 0.2 | 48 | -42.1 | 0.0 | 1 | yes |
| `rugcheck_source_only` | 47 | -40.0 | 0.0 | 10 | -37.1 | 5.0 | 0 | was_not_better_before |
| `exit_always_24h` | 256 | -59.1 | -19.1 | 48 | -52.8 | -10.7 | 0 | was_not_better_before |

## New PM ideas (first tried on v0.19 PM harvest) — frozen

Specified from the morning RESULTS / TWEAKS OOS decay notes and promising combos. Frozen numbers from the v0.19 PM harvest (`sources/variants-v019-pm.csv` / `variants_oos-v019-pm.csv`).

| variant | family | rationale / source | full n | full med% | full Δmed | post-AM n | post-AM med% | post-AM Δmed | notes |
|---|---|---|---|---|---|---|---|---|---|
| `exit_sl40_else_24h` | exit | If 1h ≤ −40% take that mark else hold to 24h when quoted (source: thick 24h cell + prior exit_sl50_else_24h family; tighter stop). | 255 | -55.0 | -15.0 | 48 | -45.2 | -3.1 | Exit mark only. Same GO selection as baseline. |
| `max_order_pct_4` | threshold | Interpolate order ladder between 3 and 5 because AM OOS Δ for max_order_pct_5 collapsed to +0.9 (source: v0.19 AM RESULTS / TWEAKS OOS decay note). | 318 | -26.9 | 13.1 | 57 | -35.0 | 7.1 | New grid point between existing ladder values. |
| `max_order_pct_5_holders_25` | combo_threshold | Soften holders from 20→25 with order-5 (source: holders_top10_20 tiny-n OOS; holders_top10_25 held at AM). | 253 | -22.6 | 17.4 | 47 | -28.7 | 13.4 | New combo trial. |
| `sell_sim_5_order_5_holders_20` | combo_threshold | Extend sell_sim_5_order_5 (held) with holders_top10_20 (source: TWEAKS promising combos). | 150 | -17.1 | 22.9 | 21 | -19.5 | 22.6 | New combo trial. |

## v0.20 AM remeasure and post-v0.19-PM holdout (frozen; not new trials)

Full morning dump through 2026-12-16T09:35:44, and checks after 2026-12-15T21:40:51. Frozen from `sources/variants-v020-am.csv` / `variants_oos-v020-am.csv`. Not recomputed on the v0.21 AM dump.

| variant | AM n | AM med% | AM Δmed | post-PM n | post-PM med% | post-PM Δmed | partial | held_post_PM |
|---|---|---|---|---|---|---|---|---|
| `baseline_live_limits` | 301 | -38.2 | 0.0 | 46 | -19.5 | 0.0 | 0 | — |
| `ignore_gate_1_authority` | 307 | -37.9 | 0.3 | 47 | -21.2 | -1.7 | 547 | was_not_better_before |
| `ignore_gate_2_sell_sim` | 404 | -47.4 | -9.2 | 55 | -27.8 | -8.3 | 1614 | was_not_better_before |
| `ignore_gate_3_liquidity` | 1492 | -4.2 | 34.0 | 158 | -4.0 | 15.5 | 1366 | yes |
| `ignore_gate_4_holders` | 396 | -40.2 | -2.0 | 59 | -17.7 | 1.8 | 101 | was_not_better_before |
| `ignore_gate_5_creator` | 309 | -39.0 | -0.8 | 46 | -19.5 | 0.0 | 8 | was_not_better_before |
| `ignore_gate_6_chase_impact` | 365 | -39.5 | -1.3 | 47 | -21.2 | -1.7 | 64 | was_not_better_before |
| `ignore_gate_7_freshness` | 301 | -38.2 | 0.0 | 46 | -19.5 | 0.0 | 0 | was_not_better_before |
| `sell_sim_max_loss_5` | 297 | -37.9 | 0.3 | 44 | -17.8 | 1.7 | 0 | yes |
| `sell_sim_max_loss_10` | 301 | -38.2 | 0.0 | 46 | -19.5 | 0.0 | 0 | was_not_better_before |
| `sell_sim_max_loss_15` | 308 | -38.1 | 0.1 | 46 | -19.5 | 0.0 | 0 | was_not_better_before |
| `sell_sim_max_loss_20` | 309 | -38.0 | 0.2 | 47 | -17.9 | 1.6 | 0 | was_not_better_before |
| `max_order_pct_1` | 240 | -45.9 | -7.7 | 36 | -25.0 | -5.5 | 0 | was_not_better_before |
| `max_order_pct_2` | 301 | -38.2 | 0.0 | 46 | -19.5 | 0.0 | 0 | was_not_better_before |
| `max_order_pct_3` | 343 | -28.7 | 9.5 | 55 | -11.2 | 8.3 | 0 | yes |
| `max_order_pct_5` | 400 | -23.6 | 14.6 | 64 | -8.7 | 10.8 | 0 | yes |
| `holders_top10_20` | 83 | -23.5 | 14.7 | 13 | -7.8 | 11.7 | 0 | yes |
| `holders_top10_30` | 301 | -38.2 | 0.0 | 46 | -19.5 | 0.0 | 0 | was_not_better_before |
| `holders_top10_40` | 349 | -40.9 | -2.7 | 54 | -16.2 | 3.3 | 0 | was_not_better_before |
| `holders_top10_50` | 367 | -41.3 | -3.1 | 56 | -17.8 | 1.7 | 0 | was_not_better_before |
| `max_impact_pct_1` | 129 | -42.4 | -4.2 | 23 | -17.9 | 1.6 | 0 | yes |
| `max_impact_pct_3` | 301 | -38.2 | 0.0 | 46 | -19.5 | 0.0 | 0 | was_not_better_before |
| `max_impact_pct_5` | 314 | -38.9 | -0.7 | 46 | -19.5 | 0.0 | 0 | was_not_better_before |
| `max_impact_pct_8` | 325 | -38.9 | -0.7 | 47 | -21.2 | -1.7 | 0 | was_not_better_before |
| `max_chase_pct_5` | 291 | -38.2 | 0.0 | 44 | -19.5 | 0.0 | 0 | was_not_better_before |
| `max_chase_pct_10` | 296 | -38.1 | 0.1 | 46 | -19.5 | 0.0 | 0 | was_not_better_before |
| `max_chase_pct_15` | 301 | -38.2 | 0.0 | 46 | -19.5 | 0.0 | 0 | was_not_better_before |
| `max_chase_pct_25` | 304 | -38.5 | -0.3 | 46 | -19.5 | 0.0 | 0 | was_not_better_before |
| `max_order_pct_5_impact_1` | 228 | -18.9 | 19.3 | 41 | -6.7 | 12.8 | 0 | yes |
| `max_order_pct_5_holders_20` | 182 | -15.9 | 22.3 | 31 | -3.4 | 16.1 | 0 | yes |
| `max_order_pct_3_impact_1` | 171 | -25.3 | 12.9 | 32 | -7.1 | 12.4 | 0 | yes |
| `sell_sim_5_order_5` | 396 | -23.0 | 15.2 | 62 | -7.5 | 12.0 | 0 | yes |
| `tight_order1_impact1_holders20` | 11 | -43.4 | -5.2 | 3 | -3.0 | 16.5 | 0 | was_not_better_before |
| `dexscreener_source_only` | 248 | -36.0 | 2.2 | 40 | -16.2 | 3.3 | 0 | yes |
| `size_half_0.025` | 301 | -38.2 | 0.0 | 46 | -19.5 | 0.0 | 0 | was_not_better_before |
| `exit_always_1h` | 301 | -38.2 | 0.0 | 46 | -19.5 | 0.0 | 0 | was_not_better_before |
| `exit_always_6h` | 302 | -49.6 | -11.4 | 46 | -21.6 | -2.1 | 0 | was_not_better_before |
| `exit_prefer_longest_1h6h` | 302 | -49.6 | -11.4 | 46 | -21.6 | -2.1 | 0 | was_not_better_before |
| `exit_tp20_sl40_else_6h` | 301 | -45.8 | -7.6 | 46 | -16.5 | 3.0 | 0 | was_not_better_before |
| `exit_sl50_else_6h` | 301 | -51.2 | -13.0 | 46 | -21.6 | -2.1 | 0 | was_not_better_before |
| `exit_tp10_else_6h` | 301 | -46.8 | -8.6 | 46 | -15.1 | 4.4 | 0 | was_not_better_before |
| `exit_dead_1h_as_m100` | 302 | -38.5 | -0.3 | 46 | -19.5 | 0.0 | 0 | was_not_better_before |
| `promote_order_near_miss_2_to_5` | 400 | -23.6 | 14.6 | 64 | -8.7 | 10.8 | 108 | yes |
| `max_order_pct_8` | 431 | -20.8 | 17.4 | 69 | -7.8 | 11.7 | 0 | yes |
| `holders_top10_25` | 198 | -31.5 | 6.7 | 26 | -9.5 | 10.0 | 0 | yes |
| `pool_quote_usd_min_1000` | 205 | -54.7 | -16.5 | 30 | -37.3 | -17.8 | 0 | was_not_better_before |
| `chase_nonpositive` | 239 | -30.2 | 8.0 | 38 | -19.5 | 0.0 | 0 | yes |
| `dex_only_max_order_5` | 296 | -21.9 | 16.3 | 57 | -6.7 | 12.8 | 0 | yes |
| `max_order_5_holders_20_chase0` | 75 | -20.5 | 17.7 | 13 | -7.8 | 11.7 | 0 | yes |
| `exit_prefer_longest_1h6h24h` | 302 | -58.9 | -20.7 | 46 | -21.6 | -2.1 | 0 | was_not_better_before |
| `promote_lp_lock_rejects` | 452 | -45.7 | -7.5 | 65 | -21.2 | -1.7 | 197 | was_not_better_before |
| `promote_pool_pair_rejects` | 669 | -6.7 | 31.5 | 89 | -4.0 | 15.5 | 213 | yes |
| `exclude_pump_suffix` | 70 | -28.6 | 9.6 | 11 | -27.8 | -8.3 | 0 | was_not_better_before |
| `pool_quote_usd_min_am_go_median` | 169 | -52.1 | -13.9 | 26 | -37.3 | -17.8 | 0 | was_not_better_before |
| `exit_sl50_else_24h` | 301 | -56.1 | -17.9 | 46 | -21.6 | -2.1 | 0 | was_not_better_before |
| `holders_near_miss_30_to_35` | 334 | -39.4 | -1.2 | 53 | -14.7 | 4.8 | 33 | was_not_better_before |
| `chase_near_miss_15_to_20` | 302 | -38.1 | 0.1 | 46 | -19.5 | 0.0 | 1 | yes |
| `rugcheck_source_only` | 53 | -40.9 | -2.7 | 6 | -47.9 | -28.4 | 0 | was_not_better_before |
| `exit_always_24h` | 302 | -58.9 | -20.7 | 46 | -21.6 | -2.1 | 0 | was_not_better_before |
| `max_order_pct_4` | 378 | -25.1 | 13.1 | 60 | -9.7 | 9.8 | 0 | yes |
| `max_order_pct_5_holders_25` | 297 | -20.0 | 18.2 | 44 | -4.4 | 15.1 | 0 | yes |
| `sell_sim_5_order_5_holders_20` | 181 | -15.8 | 22.4 | 31 | -3.4 | 16.1 | 0 | yes |
| `exit_sl40_else_24h` | 301 | -52.8 | -14.6 | 46 | -21.6 | -2.1 | 0 | was_not_better_before |

## New AM ideas (first tried on v0.20 AM harvest) — frozen

Specified from the first thick 72h outcome cell and the 16 Dec INSIGHTS holders near-miss note. Frozen numbers from the v0.20 AM harvest (`sources/variants-v020-am.csv` / `variants_oos-v020-am.csv`).

| variant | family | rationale / source | full n | full med% | full Δmed | post-PM n | post-PM med% | post-PM Δmed | notes |
|---|---|---|---|---|---|---|---|---|---|
| `exit_always_72h` | exit | Mark GO at the 72h quote when available (source: first 72h ok quotes arrived; ~150 ok). | 302 | -59.1 | -20.9 | 46 | -21.6 | -2.1 | Exit mark only. Same GO selection as baseline. |
| `exit_prefer_longest_1h6h24h72h` | exit | Bot-style longest elapsed among 1h/6h/24h/72h now that 72h quotes exist (source: extend prefer_longest_1h6h24h). | 302 | -59.1 | -20.9 | 46 | -21.6 | -2.1 | Exit mark only. Same GO selection as baseline. |
| `exit_sl40_else_72h` | exit | If 1h ≤ −40% take that mark else hold to 72h when quoted (source: extend exit_sl40_else_24h family to 72h hold). | 301 | -52.8 | -14.6 | 46 | -21.6 | -2.1 | Exit mark only. Same GO selection as baseline. |
| `holders_near_miss_30_to_31` | threshold_promote | Promote holders rejects with real_top10 in (30%, 31%] (source: INSIGHTS 2026-12-16 — new holders 2x-runners at top10 30.8% and 30.9%; tighter than prior 30_to_35). | 312 | -38.1 | 0.1 | 50 | -16.2 | 3.3 | Later gates may not have run on pure near-miss promotes — counted as partial. |

## v0.20 PM remeasure and post-AM holdout (frozen; not new trials)

Full evening dump through 2026-12-16T21:43:17, and checks after 2026-12-16T09:35:44. Frozen from `sources/variants-v020-pm.csv` / `variants_oos-v020-pm.csv`. Not recomputed on the v0.21 AM dump.

| variant | PM n | PM med% | PM Δmed | post-AM n | post-AM med% | post-AM Δmed | partial | held_post_AM |
|---|---|---|---|---|---|---|---|---|
| `baseline_live_limits` | 336 | -37.7 | 0.0 | 32 | -16.5 | 0.0 | 0 | — |
| `ignore_gate_1_authority` | 342 | -37.1 | 0.6 | 32 | -16.5 | 0.0 | 602 | was_not_better_before |
| `ignore_gate_2_sell_sim` | 448 | -46.3 | -8.6 | 41 | -27.4 | -10.9 | 1719 | was_not_better_before |
| `ignore_gate_3_liquidity` | 1654 | -4.2 | 33.5 | 137 | -3.4 | 13.1 | 1491 | yes |
| `ignore_gate_4_holders` | 444 | -39.7 | -2.0 | 45 | -27.3 | -10.8 | 116 | was_not_better_before |
| `ignore_gate_5_creator` | 344 | -38.5 | -0.8 | 32 | -16.5 | 0.0 | 8 | was_not_better_before |
| `ignore_gate_6_chase_impact` | 402 | -39.2 | -1.5 | 34 | -18.3 | -1.8 | 67 | was_not_better_before |
| `ignore_gate_7_freshness` | 336 | -37.7 | 0.0 | 32 | -16.5 | 0.0 | 0 | was_not_better_before |
| `sell_sim_max_loss_5` | 328 | -36.2 | 1.5 | 28 | -6.8 | 9.7 | 0 | yes |
| `sell_sim_max_loss_10` | 336 | -37.7 | 0.0 | 32 | -16.5 | 0.0 | 0 | was_not_better_before |
| `sell_sim_max_loss_15` | 344 | -37.7 | 0.0 | 33 | -24.9 | -8.4 | 0 | was_not_better_before |
| `sell_sim_max_loss_20` | 345 | -37.5 | 0.2 | 33 | -24.9 | -8.4 | 0 | was_not_better_before |
| `max_order_pct_1` | 270 | -45.7 | -8.0 | 27 | -24.9 | -8.4 | 0 | was_not_better_before |
| `max_order_pct_2` | 336 | -37.7 | 0.0 | 32 | -16.5 | 0.0 | 0 | was_not_better_before |
| `max_order_pct_3` | 384 | -27.6 | 10.1 | 36 | -20.4 | -3.9 | 0 | no |
| `max_order_pct_5` | 451 | -22.8 | 14.9 | 44 | -16.1 | 0.4 | 0 | yes |
| `holders_top10_20` | 93 | -23.5 | 14.2 | 10 | -17.7 | -1.2 | 0 | no |
| `holders_top10_30` | 336 | -37.7 | 0.0 | 32 | -16.5 | 0.0 | 0 | was_not_better_before |
| `holders_top10_40` | 390 | -39.8 | -2.1 | 38 | -18.1 | -1.6 | 0 | was_not_better_before |
| `holders_top10_50` | 412 | -40.2 | -2.5 | 42 | -26.1 | -9.6 | 0 | was_not_better_before |
| `max_impact_pct_1` | 146 | -41.8 | -4.1 | 15 | -27.4 | -10.9 | 0 | no |
| `max_impact_pct_3` | 336 | -37.7 | 0.0 | 32 | -16.5 | 0.0 | 0 | was_not_better_before |
| `max_impact_pct_5` | 350 | -38.1 | -0.4 | 33 | -24.9 | -8.4 | 0 | was_not_better_before |
| `max_impact_pct_8` | 362 | -38.1 | -0.4 | 34 | -18.3 | -1.8 | 0 | was_not_better_before |
| `max_chase_pct_5` | 324 | -37.3 | 0.4 | 30 | -6.8 | 9.7 | 0 | was_not_better_before |
| `max_chase_pct_10` | 331 | -37.5 | 0.2 | 32 | -16.5 | 0.0 | 0 | was_not_better_before |
| `max_chase_pct_15` | 336 | -37.7 | 0.0 | 32 | -16.5 | 0.0 | 0 | was_not_better_before |
| `max_chase_pct_25` | 339 | -37.9 | -0.2 | 32 | -16.5 | 0.0 | 0 | was_not_better_before |
| `max_order_pct_5_impact_1` | 261 | -19.0 | 18.7 | 27 | -18.0 | -1.5 | 0 | no |
| `max_order_pct_5_holders_20` | 208 | -16.0 | 21.7 | 22 | -16.1 | 0.4 | 0 | yes |
| `max_order_pct_3_impact_1` | 194 | -25.2 | 12.5 | 19 | -24.0 | -7.5 | 0 | no |
| `sell_sim_5_order_5` | 443 | -22.4 | 15.3 | 40 | -12.2 | 4.3 | 0 | yes |
| `tight_order1_impact1_holders20` | 14 | -52.0 | -14.3 | 3 | -84.3 | -67.8 | 0 | was_not_better_before |
| `dexscreener_source_only` | 278 | -32.9 | 4.8 | 28 | -4.7 | 11.8 | 0 | yes |
| `size_half_0.025` | 336 | -37.7 | 0.0 | 32 | -16.5 | 0.0 | 0 | was_not_better_before |
| `exit_always_1h` | 336 | -37.7 | 0.0 | 32 | -16.5 | 0.0 | 0 | was_not_better_before |
| `exit_always_6h` | 337 | -48.8 | -11.1 | 32 | -31.6 | -15.1 | 0 | was_not_better_before |
| `exit_prefer_longest_1h6h` | 337 | -48.8 | -11.1 | 32 | -31.6 | -15.1 | 0 | was_not_better_before |
| `exit_tp20_sl40_else_6h` | 336 | -45.5 | -7.8 | 32 | -31.6 | -15.1 | 0 | was_not_better_before |
| `exit_sl50_else_6h` | 336 | -50.6 | -12.9 | 32 | -31.6 | -15.1 | 0 | was_not_better_before |
| `exit_tp10_else_6h` | 336 | -46.0 | -8.3 | 32 | -27.3 | -10.8 | 0 | was_not_better_before |
| `exit_dead_1h_as_m100` | 337 | -37.9 | -0.2 | 32 | -16.5 | 0.0 | 0 | was_not_better_before |
| `promote_order_near_miss_2_to_5` | 451 | -22.8 | 14.9 | 44 | -16.1 | 0.4 | 122 | yes |
| `max_order_pct_8` | 487 | -20.2 | 17.5 | 49 | -9.7 | 6.8 | 0 | yes |
| `holders_top10_25` | 223 | -31.1 | 6.6 | 23 | -27.3 | -10.8 | 0 | no |
| `pool_quote_usd_min_1000` | 232 | -53.8 | -16.1 | 24 | -33.9 | -17.4 | 0 | was_not_better_before |
| `chase_nonpositive` | 266 | -29.3 | 8.4 | 24 | -3.3 | 13.2 | 0 | yes |
| `dex_only_max_order_5` | 332 | -21.2 | 16.5 | 33 | -3.5 | 13.0 | 0 | yes |
| `max_order_5_holders_20_chase0` | 83 | -20.5 | 17.2 | 8 | -17.7 | -1.2 | 0 | no |
| `exit_prefer_longest_1h6h24h` | 337 | -60.9 | -23.2 | 32 | -31.6 | -15.1 | 0 | was_not_better_before |
| `promote_lp_lock_rejects` | 507 | -45.4 | -7.7 | 49 | -27.4 | -10.9 | 220 | was_not_better_before |
| `promote_pool_pair_rejects` | 734 | -6.2 | 31.5 | 55 | -4.0 | 12.5 | 225 | yes |
| `exclude_pump_suffix` | 75 | -28.7 | 9.0 | 5 | -42.9 | -26.4 | 0 | was_not_better_before |
| `pool_quote_usd_min_am_go_median` | 193 | -51.7 | -14.0 | 22 | -13.0 | 3.5 | 0 | was_not_better_before |
| `exit_sl50_else_24h` | 336 | -56.9 | -19.2 | 32 | -31.6 | -15.1 | 0 | was_not_better_before |
| `holders_near_miss_30_to_35` | 374 | -39.0 | -1.3 | 37 | -24.9 | -8.4 | 38 | was_not_better_before |
| `chase_near_miss_15_to_20` | 337 | -37.5 | 0.2 | 32 | -16.5 | 0.0 | 2 | yes |
| `rugcheck_source_only` | 58 | -40.5 | -2.8 | 4 | -32.2 | -15.7 | 0 | was_not_better_before |
| `exit_always_24h` | 337 | -60.9 | -23.2 | 32 | -31.6 | -15.1 | 0 | was_not_better_before |
| `max_order_pct_4` | 425 | -24.7 | 13.0 | 40 | -18.5 | -2.0 | 0 | no |
| `max_order_pct_5_holders_25` | 338 | -19.6 | 18.1 | 35 | -17.3 | -0.8 | 0 | no |
| `sell_sim_5_order_5_holders_20` | 206 | -15.9 | 21.8 | 21 | -14.8 | 1.7 | 0 | yes |
| `exit_sl40_else_24h` | 336 | -54.5 | -16.8 | 32 | -31.6 | -15.1 | 0 | was_not_better_before |
| `holders_near_miss_30_to_31` | 347 | -37.5 | 0.2 | 32 | -16.5 | 0.0 | 11 | yes |
| `exit_always_72h` | 337 | -61.9 | -24.2 | 32 | -31.6 | -15.1 | 0 | was_not_better_before |
| `exit_prefer_longest_1h6h24h72h` | 337 | -61.9 | -24.2 | 32 | -31.6 | -15.1 | 0 | was_not_better_before |
| `exit_sl40_else_72h` | 336 | -54.7 | -17.0 | 32 | -31.6 | -15.1 | 0 | was_not_better_before |

## New PM ideas (first tried on v0.20 PM harvest) — frozen

Specified from the v0.20 AM TWEAKS / JOURNAL OOS hold-up notes and the thicker 72h GO cell. Frozen numbers from the v0.20 PM harvest (`sources/variants-v020-pm.csv` / `variants_oos-v020-pm.csv`).

| variant | family | rationale / source | full n | full med% | full Δmed | post-AM n | post-AM med% | post-AM Δmed | notes |
|---|---|---|---|---|---|---|---|---|---|
| `dex_only_order_5_holders_25` | combo_source_threshold | DexScreener-only + order 5% + holders 25% (source: dexscreener_source_only held in AM post-PM window; soften holders from prior dex_only_max_order_5). | 236 | -12.8 | 24.9 | 25 | -6.2 | 10.3 | New combo trial. |
| `exit_tp10_sl40_else_72h` | exit | Take +10% at 1h if hit else −40% stop else hold to 72h (source: first thick 72h GO cell + prior exit_tp10 / sl40 families). | 336 | -47.9 | -10.2 | 32 | -27.3 | -10.8 | Exit mark only. Same GO selection as baseline. |
| `max_order_pct_5_impact_1_holders_25` | combo_threshold | Combine held max_order_pct_5_impact_1 with the softer holders_25 from v0.19 PM's max_order_pct_5_holders_25 (source: v0.20 AM JOURNAL OOS table — both families held Δ). | 197 | -17.3 | 20.4 | 21 | -19.0 | -2.5 | New combo trial. |
| `max_order_pct_6` | threshold | Interpolate order ladder between 5 and 8 because max_order_pct_5 kept positive Δ OOS but absolute median still negative; try 6% as a midpoint (source: v0.20 AM TWEAKS / JOURNAL OOS hold-up for max_order_pct_5 family). | 466 | -21.5 | 16.2 | 46 | -13.9 | 2.6 | New grid point between existing ladder values. |

## v0.21 AM remeasure and post-v0.20-PM holdout

Full morning dump, and checks with `ts` after 2026-12-16T21:43:17.513350+00:00. That post-PM window is the out-of-sample check for tweaks invented at or before the evening harvest, including the four v0.20 PM ideas. It is **not** a discovery holdout for the new AM ideas below (those are first-look on this dump; the post-PM column is a temporal split of that first look).

| variant | AM n | AM med% | AM Δmed | post-PM n | post-PM med% | post-PM Δmed | partial | held_post_PM |
|---|---|---|---|---|---|---|---|---|
| `baseline_live_limits` | 359 | -37.5 | 0.0 | 18 | -36.0 | 0.0 | 0 | — |
| `ignore_gate_1_authority` | 365 | -37.0 | 0.5 | 18 | -36.0 | 0.0 | 627 | was_not_better_before |
| `ignore_gate_2_sell_sim` | 474 | -46.1 | -8.6 | 21 | -52.1 | -16.1 | 1800 | was_not_better_before |
| `ignore_gate_3_liquidity` | 1722 | -4.2 | 33.3 | 48 | -3.4 | 32.6 | 1542 | yes |
| `ignore_gate_4_holders` | 479 | -39.4 | -1.9 | 28 | -36.0 | 0.0 | 128 | was_not_better_before |
| `ignore_gate_5_creator` | 367 | -38.2 | -0.7 | 18 | -36.0 | 0.0 | 8 | was_not_better_before |
| `ignore_gate_6_chase_impact` | 426 | -39.1 | -1.6 | 18 | -36.0 | 0.0 | 68 | was_not_better_before |
| `ignore_gate_7_freshness` | 359 | -37.5 | 0.0 | 18 | -36.0 | 0.0 | 0 | was_not_better_before |
| `sell_sim_max_loss_5` | 351 | -35.3 | 2.2 | 18 | -36.0 | 0.0 | 0 | yes |
| `sell_sim_max_loss_10` | 359 | -37.5 | 0.0 | 18 | -36.0 | 0.0 | 0 | was_not_better_before |
| `sell_sim_max_loss_15` | 367 | -37.5 | 0.0 | 18 | -36.0 | 0.0 | 0 | was_not_better_before |
| `sell_sim_max_loss_20` | 368 | -37.3 | 0.2 | 18 | -36.0 | 0.0 | 0 | was_not_better_before |
| `max_order_pct_1` | 291 | -45.4 | -7.9 | 16 | -48.8 | -12.8 | 0 | was_not_better_before |
| `max_order_pct_2` | 359 | -37.5 | 0.0 | 18 | -36.0 | 0.0 | 0 | was_not_better_before |
| `max_order_pct_3` | 408 | -27.8 | 9.7 | 18 | -36.0 | 0.0 | 0 | yes |
| `max_order_pct_5` | 478 | -22.9 | 14.6 | 20 | -30.7 | 5.3 | 0 | yes |
| `holders_top10_20` | 99 | -24.6 | 12.9 | 5 | -70.3 | -34.3 | 0 | no |
| `holders_top10_30` | 359 | -37.5 | 0.0 | 18 | -36.0 | 0.0 | 0 | was_not_better_before |
| `holders_top10_40` | 421 | -39.7 | -2.2 | 25 | -40.6 | -4.6 | 0 | was_not_better_before |
| `holders_top10_50` | 445 | -40.0 | -2.5 | 26 | -36.0 | 0.0 | 0 | was_not_better_before |
| `max_impact_pct_1` | 153 | -40.2 | -2.7 | 5 | -27.0 | 9.0 | 0 | yes |
| `max_impact_pct_3` | 359 | -37.5 | 0.0 | 18 | -36.0 | 0.0 | 0 | was_not_better_before |
| `max_impact_pct_5` | 373 | -38.0 | -0.5 | 18 | -36.0 | 0.0 | 0 | was_not_better_before |
| `max_impact_pct_8` | 385 | -38.0 | -0.5 | 18 | -36.0 | 0.0 | 0 | was_not_better_before |
| `max_chase_pct_5` | 345 | -37.2 | 0.3 | 17 | -31.4 | 4.6 | 0 | was_not_better_before |
| `max_chase_pct_10` | 353 | -37.2 | 0.3 | 17 | -31.4 | 4.6 | 0 | was_not_better_before |
| `max_chase_pct_15` | 359 | -37.5 | 0.0 | 18 | -36.0 | 0.0 | 0 | was_not_better_before |
| `max_chase_pct_25` | 363 | -37.9 | -0.4 | 18 | -36.0 | 0.0 | 0 | was_not_better_before |
| `max_order_pct_5_impact_1` | 272 | -18.7 | 18.8 | 7 | -20.9 | 15.1 | 0 | yes |
| `max_order_pct_5_holders_20` | 218 | -16.1 | 21.4 | 7 | -57.1 | -21.1 | 0 | no |
| `max_order_pct_3_impact_1` | 202 | -25.0 | 12.5 | 5 | -27.0 | 9.0 | 0 | yes |
| `sell_sim_5_order_5` | 470 | -22.5 | 15.0 | 20 | -30.7 | 5.3 | 0 | yes |
| `tight_order1_impact1_holders20` | 16 | -52.0 | -14.5 | 1 | -70.3 | -34.3 | 0 | was_not_better_before |
| `dexscreener_source_only` | 299 | -32.4 | 5.1 | 16 | -36.0 | 0.0 | 0 | yes |
| `size_half_0.025` | 359 | -37.5 | 0.0 | 18 | -36.0 | 0.0 | 0 | was_not_better_before |
| `exit_always_1h` | 359 | -37.5 | 0.0 | 18 | -36.0 | 0.0 | 0 | was_not_better_before |
| `exit_always_6h` | 360 | -49.6 | -12.1 | 18 | -34.8 | 1.2 | 0 | was_not_better_before |
| `exit_prefer_longest_1h6h` | 360 | -49.6 | -12.1 | 18 | -34.8 | 1.2 | 0 | was_not_better_before |
| `exit_tp20_sl40_else_6h` | 359 | -45.5 | -8.0 | 18 | -39.4 | -3.4 | 0 | was_not_better_before |
| `exit_sl50_else_6h` | 359 | -51.3 | -13.8 | 18 | -34.8 | 1.2 | 0 | was_not_better_before |
| `exit_tp10_else_6h` | 359 | -46.6 | -9.1 | 18 | -34.8 | 1.2 | 0 | was_not_better_before |
| `exit_dead_1h_as_m100` | 360 | -37.7 | -0.2 | 18 | -36.0 | 0.0 | 0 | was_not_better_before |
| `promote_order_near_miss_2_to_5` | 478 | -22.9 | 14.6 | 20 | -30.7 | 5.3 | 126 | yes |
| `max_order_pct_8` | 518 | -20.2 | 17.3 | 24 | -23.9 | 12.1 | 0 | yes |
| `holders_top10_25` | 236 | -31.6 | 5.9 | 12 | -59.6 | -23.6 | 0 | no |
| `pool_quote_usd_min_1000` | 248 | -53.8 | -16.3 | 11 | -65.7 | -29.7 | 0 | was_not_better_before |
| `chase_nonpositive` | 285 | -30.0 | 7.5 | 16 | -30.7 | 5.3 | 0 | yes |
| `dex_only_max_order_5` | 357 | -21.2 | 16.3 | 18 | -30.7 | 5.3 | 0 | yes |
| `max_order_5_holders_20_chase0` | 88 | -21.1 | 16.4 | 4 | -63.7 | -27.7 | 0 | no |
| `exit_prefer_longest_1h6h24h` | 360 | -63.9 | -26.4 | 18 | -34.8 | 1.2 | 0 | was_not_better_before |
| `promote_lp_lock_rejects` | 535 | -44.8 | -7.3 | 19 | -31.4 | 4.6 | 226 | was_not_better_before |
| `promote_pool_pair_rejects` | 762 | -6.7 | 30.8 | 23 | -27.0 | 9.0 | 232 | yes |
| `exclude_pump_suffix` | 77 | -29.8 | 7.7 | 2 | -88.8 | -52.8 | 0 | was_not_better_before |
| `pool_quote_usd_min_am_go_median` | 205 | -51.7 | -14.2 | 8 | -71.5 | -35.5 | 0 | was_not_better_before |
| `exit_sl50_else_24h` | 359 | -58.1 | -20.6 | 18 | -34.8 | 1.2 | 0 | was_not_better_before |
| `holders_near_miss_30_to_35` | 401 | -38.9 | -1.4 | 22 | -36.0 | 0.0 | 42 | was_not_better_before |
| `chase_near_miss_15_to_20` | 361 | -37.5 | 0.0 | 18 | -36.0 | 0.0 | 2 | yes |
| `rugcheck_source_only` | 60 | -40.5 | -3.0 | 2 | -39.0 | -3.0 | 0 | was_not_better_before |
| `exit_always_24h` | 360 | -63.9 | -26.4 | 18 | -34.8 | 1.2 | 0 | was_not_better_before |
| `max_order_pct_4` | 451 | -24.8 | 12.7 | 19 | -31.4 | 4.6 | 0 | yes |
| `max_order_pct_5_holders_25` | 355 | -19.9 | 17.6 | 14 | -44.3 | -8.3 | 0 | no |
| `sell_sim_5_order_5_holders_20` | 216 | -16.0 | 21.5 | 7 | -57.1 | -21.1 | 0 | no |
| `exit_sl40_else_24h` | 359 | -55.9 | -18.4 | 18 | -39.4 | -3.4 | 0 | was_not_better_before |
| `holders_near_miss_30_to_31` | 371 | -37.5 | 0.0 | 19 | -40.6 | -4.6 | 12 | no |
| `exit_always_72h` | 360 | -65.2 | -27.7 | 18 | -34.8 | 1.2 | 0 | was_not_better_before |
| `exit_prefer_longest_1h6h24h72h` | 360 | -65.2 | -27.7 | 18 | -34.8 | 1.2 | 0 | was_not_better_before |
| `exit_sl40_else_72h` | 359 | -56.2 | -18.7 | 18 | -39.4 | -3.4 | 0 | was_not_better_before |
| `max_order_pct_6` | 496 | -21.4 | 16.1 | 23 | -27.0 | 9.0 | 0 | yes |
| `max_order_pct_5_impact_1_holders_25` | 204 | -17.2 | 20.3 | 4 | -18.5 | 17.5 | 0 | yes |
| `dex_only_order_5_holders_25` | 251 | -13.0 | 24.5 | 12 | -46.7 | -10.7 | 0 | no |
| `exit_tp10_sl40_else_72h` | 359 | -50.5 | -13.0 | 18 | -39.4 | -3.4 | 0 | was_not_better_before |

## New AM ideas (first tried on v0.21 AM)

Specified from the v0.20 PM TWEAKS / OOS hold-up notes and the 17 Dec INSIGHTS GO-leak note, before this dump's outcomes were treated as a discovery sample. Each counts as a new trial. Baseline post-PM 1h median: **-36.0**%.

| variant | family | rationale / source | full n | full med% | full Δmed | post-PM n | post-PM med% | post-PM Δmed | notes |
|---|---|---|---|---|---|---|---|---|---|
| `dex_only_sell_sim_5_order_5` | combo_source_threshold | DexScreener-only + sell_sim 5 + order 5 (source: dex_only_order_5_holders_25 held + sell_sim_5_order_5 held). | 351 | -21.2 | 16.3 | 18 | -30.7 | 5.3 | New combo trial. |
| `exit_sl30_else_6h` | exit | If 1h ≤ −30% take that mark else hold to 6h when quoted (source: INSIGHTS 2026-12-17 GO leak rose to 15.8% and median worsened to −65.4%; tighter than sl40/sl50 families). | 359 | -46.0 | -8.5 | 18 | -39.4 | -3.4 | Exit mark only. Same GO selection as baseline. |
| `max_order_pct_7` | threshold | Continue order ladder between 6 and 8 because max_order_pct_6 first-look held Δ+2.6 (source: v0.20 PM new ideas). | 507 | -20.8 | 16.7 | 23 | -27.0 | 9.0 | New grid point between existing ladder values. |
| `sell_sim_5_order_5_holders_25` | combo_threshold | Combine held sell_sim_5_order_5 (post-AM Δ+4.3) with softer holders 25% (source: v0.20 PM OOS table; sell_sim_5_order_5 held; holders_20 combo tiny-n). | 349 | -19.5 | 18.0 | 14 | -44.3 | -8.3 | New combo trial. |

## Promotion rule (this lab)

A tweak may be labelled **candidate** only if: (1) Δ median vs baseline ≥ 0 on a true post-invention holdout, (2) n_OOS is not trivially smaller in a way that selects away the left tail without a mechanism, (3) partial ignore-gate promotions are excluded, and (4) the cumulative trial count is disclosed. Even then confidence is **low** until longer horizons and a later harvest replicate.

Generated by `v0.21-2026-12-17` / `AM` via `analyze_paper_dump.py`. Baseline post-v0.20-PM OOS median (1h): **-36.0**%.
