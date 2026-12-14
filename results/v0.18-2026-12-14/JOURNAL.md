# Research journal — grok-preflight paper (v0.18, 14 Dec 2026)

## AM entry (morning harvest)

- Run date: 2026-12-14 (Europe/London), **morning (AM)**
- Snapshot: `sources/paper-db-dump.sql.gz`, max check ts **2026-12-14 09:39:18 UTC**
- SHA-256: `5008420c1bbb7cdb520d36a3de566459be7b4922e615490c6eafefc265381b7e`
- Distinct mints checked: **2144**
- GO / reject / infra: **111 / 1908 / 125**
- GO rate of judged: **5.5%** (was 7.7% at v0.17 PM)
- Library / Deflated Sharpe / forward weeks: **n/a** (not an equity-factor harvest)
- GO 1h `ok`: **n=101**, win 9.9%, median **−44.7%**, mean −33.6%, worst −97.1%,
  best +728.2%, total PnL **−1.6980 SOL** (pending 9, dead **1**)
- GO 6h `ok`: **n=85**, win 5.9%, median **−62.8%**, total PnL **−2.2354 SOL**
- GO 24h `ok`: **n=27**, win **0.0%**, median **−67.3%**, total PnL **−0.8252 SOL**
  (**first 24h cell**; all losers so far)
- GO 72h: still all pending
- Passed-then-rugged (dead or ≤ −90%): **13** (was 5 at v0.17 PM)
- Rejected-then-ran ≥2×: **22** (was 4)
- New tweak ideas this morning: **8**
- Cumulative distinct trials: **50**
- Hypotheses logged: **H1–H14**; tested partial **H1, H2**; queued H3–H14
- Claim tier supported: **none**

| Source | Signals | Checked | GO | Reject | Infra |
|---|---|---|---|---|---|
| dexscreener_profiles | 252 | 251 | 88 | 133 | 30 |
| rugcheck_new | 1893 | 1893 | 23 | 1775 | 95 |

(One DexScreener signal in the dump had not yet produced a `checks` row.)

### What changed since v0.17 PM (2026-12-13 ~21:45 UTC)

| | v0.17 PM | v0.18 AM |
|---|---|---|
| Checked | 929 | **2144** |
| GO | 68 | **111** |
| Reject | 810 | **1908** |
| Infra | 51 | **125** |
| GO rate (judged) | 7.7% | **5.5%** |
| GO 1h n / med / PnL | 59 / −37.5% / −1.05 | **101 / −44.7% / −1.70** |
| GO 6h n / med | 45 / −51.7% | **85 / −62.8%** |
| GO 24h n / med | 0 / — | **27 / −67.3% (win 0%)** |
| Passed-then-rugged | 5 | **13** |
| Rejected-then-ran 2× | 4 | **22** |
| Tweak trials (cum.) | 42 | **50** |

**NEW-since-PM GO book** (true post-PM sample for retesting prior tweaks): 43 GO;
1h n=34, median **−49.3%**, PnL −0.3557 SOL.

**OOS hold-up (AM promising → post-PM):** `max_order_pct_5`, `max_order_pct_3`,
`holders_top10_20` kept positive Δ median; `max_impact_pct_1` **failed** again;
`sell_sim_max_loss_5` flat. Absolute medians remain negative — **no promotion**.

**OOS hold-up (PM ideas → post-PM, first calendar holdout):**
`max_order_pct_5_holders_20`, `max_order_pct_5_impact_1`, `sell_sim_5_order_5`
held Δ median; `dexscreener_source_only` **failed**. Exit rules still underperform
baseline 1h marks.

### Hypotheses (Alpha Harvest ideas 2026-12-14)

| ID | Action | Result (one line) |
|---|---|---|
| H1 | tested_partial (paper.db) | Liquidity `ok` median −3.5% vs GO −44.7%; lp_lock −99.8%. Not inversion evidence. |
| H2 | tested_partial (paper.db) | GO 1h med −44.7% vs random priced peers −5.1%; beat rate 25.7%; p(GO better)=1.0. |
| H3–H14 | queued | See `CARDS.md` / `hypotheses.json` for free-data blockers. |

### Open questions worth harvesting next

1. After more +24h / +72h quotes: does any GO print a positive 24h return?
2. Does `max_order_pct_5` / `max_order_pct_5_holders_20` survive a **later** calendar
   window, or is the OOS lift noise among 50 trials?
3. H1 capacity-adjusted buckets (order/pool, liquidity/mcap) with frozen thresholds.
4. H2 age-at-signal / run-up tertiles once `pairCreatedAt` is joined (free DexScreener).
5. Keep infra out of gate statistics; LP-lock / pool-pair remain the 2×-runner story,
   not the 2% depth cap.

---

## PM entry (evening harvest, ~21:42 UTC)

- Run date: 2026-12-14 (Europe/London), **evening (PM)** — same folder, updated in place
- Snapshot: `sources/paper-db-dump.sql.gz`, max check ts **2026-12-14 21:42:10 UTC**
- SHA-256 (uncompressed): `ededd494593301d51ee67f31d478c497e728a6f836230ddc492ffbc2fa12efb4`
- Morning dump kept at `sources/paper-db-dump-am.sql.gz` (SHA-256 `5008420c…1b7e`)
- Distinct mints checked: **3029** (+885 since AM)
- GO / reject / infra: **171 / 2671 / 187**
- GO rate of judged: **6.0%** (was 5.5% at AM)
- Library / Deflated Sharpe / forward weeks: **n/a**
- GO 1h `ok`: **n=164**, win 12.8%, median **−42.1%**, mean −32.0%, worst −99.3%,
  best +728.2%, total PnL **−2.6200 SOL** (pending 6, dead **1**)
- GO 6h `ok`: **n=125**, win 8.0%, median **−56.9%**, total PnL **−3.0487 SOL**
- GO 24h `ok`: **n=55**, win **3.6%** (2 positive: +67.9% and +218.2%), median **−65.5%**,
  total PnL **−1.5004 SOL** (pending 115, dead 1). All 55 are pre-AM checks; post-AM 24h
  is still pending
- GO 72h: still all pending (171)
- Passed-then-rugged: **20** (was 13)
- Rejected-then-ran ≥2×: **33** (was 22). Liquidity sub-reasons: lp_lock 12, pool_pair 7,
  order_pct_cap **2**
- New tweak ideas this evening: **5**
- Cumulative distinct trials: **55**
- Hypotheses: H1–H2 remeasured; **H8** tested_partial (mint suffix); **H10** tested on
  Binance public data. Still queued: H3–H7, H9, H11–H14
- Claim tier supported: **none**
- Bot report, INSIGHTS, git log and the 14 Dec backtest file were **byte-identical** to
  the morning copies (report still 2092 / 107). Dump is authoritative. The task brief's
  24h `ok` count of 346 is **348** in this dump

| Source | Signals | Checked | GO | Reject | Infra |
|---|---|---|---|---|---|
| dexscreener_profiles | 358 | 357 | 136 | 181 | 40 |
| rugcheck_new | 2672 | 2672 | 35 | 2490 | 147 |

(One DexScreener signal still had no `checks` row.)

### What changed since the AM harvest (same day)

| | AM (09:39 UTC) | PM (21:42 UTC) |
|---|---|---|
| Checked | 2144 | **3029** |
| GO | 111 | **171** |
| Reject | 1908 | **2671** |
| Infra | 125 | **187** |
| GO rate (judged) | 5.5% | **6.0%** |
| Outcome `ok` 1h / 6h / 24h / 72h | 929 / 721 / 150 / 0 | **1322 / 1016 / 348 / 0** |
| GO 1h n / med / PnL | 101 / −44.7% / −1.70 | **164 / −42.1% / −2.62** |
| GO 6h n / med | 85 / −62.8% | **125 / −56.9%** |
| GO 24h n / med / win | 27 / −67.3% / 0% | **55 / −65.5% / 3.6%** |
| Passed-then-rugged | 13 | **20** |
| Rejected-then-ran 2× | 22 | **33** |
| Tweak trials (cum.) | 50 | **55** |

**Pre-AM GO book, remeasured** (same 111 mints, quotes that were pending at 09:39 now filled):
1h n=110, median **−43.3%**, PnL **−1.8085 SOL** (AM cell was n=101, −44.7%, −1.6980).
6h n=111, median **−58.4%**. 24h n=55, median **−65.5%** — the whole 24h cell is this cohort.

**NEW-since-AM GO book** (checks after 09:39:18 UTC): 60 GO; 1h n=54, win 18.5%,
median **−38.4%**, PnL **−0.8115 SOL**. 6h n=14, median **−47.8%**. 24h n=0.

### OOS hold-up (tweaks invented through AM → post-AM checks only)

Baseline post-AM 1h: n=54, median **−38.4%**, PnL −0.8115 SOL.

| Variant | Prior Δmed | Post-AM n / med / Δmed | Held? |
|---|---|---|---|
| `max_order_pct_5` | +6.5 (v0.17 AM) | 67 / **−27.0%** / **+11.4** | yes on Δ median; PnL **−0.9581** (worse than baseline) |
| `max_order_pct_3` | +2.1 | 56 / −35.6 / +2.8 | yes, small |
| `holders_top10_20` | +2.6 | 17 / −29.8 / +8.6 | yes, tiny n |
| `max_order_pct_5_holders_20` | +26.9 (v0.17 PM) | 30 / **−23.2%** / **+15.2** | yes on Δ; PnL still −0.3769 |
| `sell_sim_max_loss_5` | +0.2 | 54 / −38.4 / **0.0** | flat, identical to baseline |
| `max_impact_pct_1` | +5.0 | 16 / −27.3 / +11.1 | mechanical yes, **n=16**; full-sample Δ is **−3.4** |
| `dexscreener_source_only` | failed prior post-PM window | 42 / −31.6 / +6.8 | sign flipped vs the morning's post-PM result |

**Nothing promoted.** Every absolute median above is still negative. `max_order_pct_5`
is a third calendar window with a positive Δ median and a losing book; the Δ shrank
(+21.3 on the morning's post-PM window → +11.4 here) and the standardised PnL is
worse than doing nothing extra. Confidence **low**. I = 55, √(2 log I) ≈ 2.83.

### New PM ideas (5 trials; specified from morning documents before this dump was scored)

| Idea | Source | Full 1h med / Δ | Post-AM med / Δ | Read |
|---|---|---|---|---|
| `promote_lp_lock_rejects` | INSIGHTS 14 Dec (LP-lock runners) | −59.1 / −17.0 | −47.4 / −9.0 | Partial. **Hurt.** |
| `promote_pool_pair_rejects` | same INSIGHTS note | −12.8 / +29.3 | −21.0 / +17.4 | Partial (later gates unrun). Not eligible. |
| `pool_quote_usd_min_am_go_median` | H1 freeze at AM GO median **1710** | −62.1 / −20.0 | −40.9 / −2.5 | Depth floor **hurt** again. |
| `exclude_pump_suffix` | H8 | −42.5 / −0.4 | −27.6 / +10.8 (n=14) | Full sample does not beat baseline. |
| `exit_sl50_else_24h` | AM exit family, 24h mark | −57.1 / −15.0 | −44.9 / −6.5 | Longer mark still worse. |

### Hypotheses

| ID | Action | Result (one line) |
|---|---|---|
| H1 | remeasured + capacity holdout | Liquidity `ok` median −3.6% vs GO −42.1%; lp_lock −99.9%. Frozen depth floor hurt. Not inversion. |
| H2 | remeasured, plus post-AM slice | Full: GO −42.1% vs peers −5.4%, beat 26.8%, p=1.0. Post-AM: −38.4% vs −5.8%, beat 31.5%, p=0.998. |
| H8 | tested_partial | Pump-suffix 1h median −42.1% (n=128) vs other −42.5% (n=36). Suffix does not separate. |
| H10 | tested (Binance public zips) | 2024–2026-11-30 test: low-decile 24h gross mean +0.245% vs unconditional +0.061% (n=438). Net of 20 bps mean +0.045%, median −0.033%, NW t 0.31. High decile gross mean is larger (+0.307%). Not a replicate. |
| H3–H7, H9, H11–H14 | queued | No free series that is licence-clean, or the test needs RPC / a dataset this run did not reconstruct. |
