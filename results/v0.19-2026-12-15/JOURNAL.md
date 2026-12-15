# Research journal — grok-preflight paper (v0.19, 15 Dec 2026)

## AM entry (morning harvest)

- Run date: 2026-12-15 (Europe/London), **morning (AM)**
- Snapshot: `sources/paper-db-dump.sql.gz`, max check ts **2026-12-15 09:43:59 UTC**
- SHA-256 (uncompressed): `bc109110b311ed95b3f6be398e6153adbbb8f1fcbd131cfc9c3a2b5866e8c80e`
- Distinct mints checked: **3249**
- GO / reject / infra: **208 / 2848 / 193**
- GO rate of judged: **6.8%** (was 6.0% at v0.18 PM)
- Library / Deflated Sharpe / forward weeks: **n/a** (not an equity-factor harvest)
- GO 1h `ok`: **n=204**, win 13.7%, median **−39.5%**, mean −29.2%, worst −99.3%,
  best +728.2%, total PnL **−2.9834 SOL** (pending 3, dead **1**)
- GO 6h `ok`: **n=186**, win 8.6%, median **−59.1%**, total PnL **−4.3202 SOL**
- GO 24h `ok`: **n=110**, win **5.5%** (6 positive), median **−66.6%**,
  total PnL **−2.9425 SOL** (pending 97, dead 1). Post-PM 24h still pending
- GO 72h: still all pending (208)
- Passed-then-rugged (dead or ≤ −90%): **27** (was 20 at v0.18 PM)
- Rejected-then-ran ≥2×: **37** (was 33). Liquidity: lp_lock 12, pool_pair 7,
  order_pct_cap **2**
- New tweak ideas this morning: **4**
- Cumulative distinct trials: **59**
- Hypotheses logged: **H1–H14**; tested **H1, H2, H5, H8, H10**; queued H3–H4, H6–H7, H9, H11–H14
- Claim tier supported: **none**

| Source | Signals | Checked | GO | Reject | Infra |
|---|---|---|---|---|---|
| dexscreener_profiles | 424 | 423 | 171 | 209 | 43 |
| rugcheck_new | 2826 | 2826 | 37 | 2639 | 150 |

(One DexScreener signal in the dump had not yet produced a `checks` row.)

### What changed since v0.18 PM (2026-12-14 ~21:42 UTC)

| | v0.18 PM | v0.19 AM |
|---|---|---|
| Checked | 3029 | **3249** |
| GO | 171 | **208** |
| Reject | 2671 | **2848** |
| Infra | 187 | **193** |
| GO rate (judged) | 6.0% | **6.8%** |
| Outcomes ok 1h / 6h / 24h | 1322 / 1016 / 348 | **1447 / 1408 / 972** |
| GO 1h n / med / PnL | 164 / −42.1% / −2.62 | **204 / −39.5% / −2.98** |
| GO 6h n / med / PnL | 125 / −56.9% / −3.05 | **186 / −59.1% / −4.32** |
| GO 24h n / med / PnL | 55 / −65.5% / −1.50 | **110 / −66.6% / −2.94** |
| Passed-then-rugged | 20 | **27** |
| Rejected-then-ran 2× | 33 | **37** |
| Tweak trials (cum.) | 55 | **59** |

**NEW-since-PM GO book** (true post-PM sample for retesting prior tweaks): 37 GO;
1h n=34, median **−14.6%**, PnL −0.2214 SOL. 6h n=15, median −52.1%. 24h n=0.

**OOS hold-up (prior promising → post-PM):** `max_order_pct_5` Δ **+0.9** (barely);
`max_order_pct_5_holders_20` Δ +9.3 (n=21); `sell_sim_5_order_5` Δ +1.8;
`holders_top10_20` Δ +11.7 (n=13); `max_order_pct_5_impact_1` **failed** (Δ −5.3);
`max_impact_pct_1` **failed** again (Δ −27.8). Absolute medians remain negative on
the full book — **no promotion**.

**New AM ideas (4):** holders near-miss, chase near-miss, rugcheck-only, exit@24h.
None adopted. Sources recorded in `TWEAKS.md` / `RESULTS.md`.

### Hypotheses (Alpha Harvest ideas 2026-12-14 / -b)

| ID | Action | Result (one line) |
|---|---|---|
| H1 | tested_partial (paper.db) | Liquidity `ok` median −3.6% vs GO −39.5%; lp_lock −99.9%. Not inversion. |
| H2 | tested_partial (paper.db) | Full: GO −39.5% vs null −5.7%, beat 32.8%, p=1.0. Post-PM n=34 not significant. |
| H5 | **tested** (Yahoo NG=F + EIA calendar) | OOS ann mean −0.13% vs other +0.23% (spread −0.35 pp). Fails. |
| H8 | tested_partial (mint suffix) | pump −40.2% (n=159) vs other −30.8% (n=45). |
| H10 | prior tested (record kept) | Funding decile does not clear 20 bp. |
| H3–H4, H6–H7, H9, H11–H14 | queued | See `CARDS.md` / `hypotheses.json`. |

### Open questions worth harvesting next

1. After +72h quotes: does any GO print a durable positive multi-day return?
2. Does `max_order_pct_5`'s Δ stay non-negative once this morning's +0.9 is itself
   out of sample, or has the effect already decayed to noise among 59 trials?
3. H12 token-unlock overlay with DefiLlama public emission files (free) — next
   external series after H5's miss.
4. Keep infra out of gate statistics; LP-lock / pool-pair remain the 2×-runner story.

---

## PM entry (evening harvest, ~21:40 UTC)

- Run date: 2026-12-15 (Europe/London), **evening (PM)** — same folder, updated in place
- Snapshot: `sources/paper-db-dump.sql.gz`, max check ts **2026-12-15T21:40:51.301118+00:00**
- SHA-256 (uncompressed): `c6d16bc89fcafa5e102ec60c8ded53dd1405a228780f7e4b29a9da041db0d931`
- Morning dump kept at `sources/paper-db-dump-am.sql.gz`
- Distinct mints checked: **3830** (+581 since AM; task brief said 3829 — dump wins)
- GO / reject / infra: **256 / 3311 / 263**
- GO rate of judged: **7.2%** (was 6.8% at AM)
- Library / Deflated Sharpe / forward weeks: **n/a**
- GO 1h `ok`: **n=255**, win 13.7%, median **−40.0%**, mean −29.3%, worst −99.3%,
  best +728.2%, total PnL **−3.7353 SOL** (pending 0, dead **1**)
- GO 6h `ok`: **n=226**, win 8.0%, median **−55.2%**, total PnL **−5.1521 SOL**
  (pending 30)
- GO 24h `ok`: **n=170**, win **5.3%**, median **−67.4%**, total PnL **−4.7955 SOL**
  (pending 85, dead 1). Post-AM 24h still pending
- GO 72h: still all pending (256)
- Longest elapsed `ok`: **n=256**, win 7.0%, median **−59.1%**, total PnL **−6.2564 SOL**
- Passed-then-rugged: **33** (was 27)
- Rejected-then-ran ≥2×: **43** (was 37). By gate: liquidity 26, holders 6, authority 5,
  chase 3, sell_sim 2, creator 1. Liquidity subs: lp_lock **15**, pool_pair **9**,
  order_pct_cap **2**
- New tweak ideas this evening: **4**
- Cumulative distinct trials: **63**
- Hypotheses: H1–H2 / H8 remeasured; H5 / H10 prior record kept; **H13** tested (Yahoo
  commodity TSMOM panel). Still queued: H3–H4, H6–H7, H9, H11–H12, H14
- Claim tier supported: **none**
- Paper report still AM 09:15 (3231 / 207 / 2831 / 193) — unchanged. Dump is
  authoritative. Task brief 6h `ok` of 1620 is **1625** in this dump

| Source | Signals | Checked | GO | Reject | Infra |
|---|---|---|---|---|---|
| dexscreener_profiles | 504 | 503 | 209 | 246 | 48 |
| rugcheck_new | 3327 | 3327 | 47 | 3065 | 215 |

(One DexScreener signal still had no `checks` row.)

### What changed since the AM harvest (same day)

| | AM (~09:43 UTC) | PM (~21:40 UTC) |
|---|---|---|
| Checked | 3249 | **3830** |
| GO | 208 | **256** |
| Reject | 2848 | **3311** |
| Infra | 193 | **263** |
| GO rate (judged) | 6.8% | **7.2%** |
| Outcome `ok` 1h / 6h / 24h | 1447 / 1408 / 972 | **1769 / 1625 / 1369** |
| GO 1h n / med / PnL | 204 / −39.5% / −2.98 | **255 / −40.0% / −3.74** |
| GO 6h n / med / PnL | 186 / −59.1% / −4.32 | **226 / −55.2% / −5.15** |
| GO 24h n / med / PnL | 110 / −66.6% / −2.94 | **170 / −67.4% / −4.80** |
| Passed-then-rugged | 27 | **33** |
| Rejected-then-ran 2× | 37 | **43** |
| Tweak trials (cum.) | 59 | **63** |

**Pre-AM GO book, remeasured** (208 GO ≤ AM max): 1h n=207, median **−39.7%**,
PnL **−2.9759 SOL**. 6h n=208, median **−52.5%**. 24h n=170, median **−67.4%** —
the whole priced 24h GO cell is still this cohort.

**NEW-since-AM GO book** (581 checks, 48 GO): 1h n=48, median **−42.1%**,
PnL **−0.7594 SOL**. 6h n=18, median **−70.1%** (0% win). 24h n=0.

### OOS hold-up (tweaks invented through AM → post-AM checks only)

Baseline post-AM 1h: n=48, median **−42.1%**, PnL −0.7594 SOL.

| Variant | Post-AM n / med / Δmed | Held? |
|---|---|---|
| `max_order_pct_5` | 59 / **−32.4%** / **+9.7** | yes on Δ (better than AM morning's +0.9); absolute still negative; PnL −0.8496 worse than baseline |
| `max_order_pct_5_holders_20` | 21 / **−19.5%** / **+22.6** | yes on Δ; tiny n |
| `sell_sim_5_order_5` | 59 / −32.4 / +9.7 | held |
| `holders_top10_20` | 10 / −29.4 / +12.7 | held, tiny n |
| `max_order_pct_5_impact_1` | 27 / −19.5 / **+22.6** | **held this window** (had failed AM morning's post-PM window Δ −5.3) |
| `dexscreener_source_only` | — / — / **−2.8** | **failed** |
| `dex_only_max_order_5` | — / — / −2.3 | failed |
| `chase_near_miss_15_to_20` | — / — / 0.0 | flat |
| `exit_always_24h` | — / — / −10.7 | failed |
| `holders_near_miss_30_to_35` | — / — / −1.3 | not better |
| `rugcheck_source_only` | invention Δ ≤ 0 on full sample | not better |

**Nothing promoted.** `max_order_pct_5` recovers a larger Δ than this morning's
post-PM +0.9, but the absolute median is still −32.4% and standardised PnL is
worse than baseline. Confidence **low**. Flip-flop on
`max_order_pct_5_impact_1` and the 63-trial budget keep promotion off the table.
I = 63, √(2 log 63) ≈ 2.88.

### New PM ideas (4 trials)

| Idea | Source | Full 1h med / Δ (n) | Post-AM med / Δ (n) |
|---|---|---|---|
| `max_order_pct_4` | AM OOS decay of order-5 | −26.9 / +13.1 (318) | −35.0 / +7.1 (57) |
| `max_order_pct_5_holders_25` | soften holders 20→25 | −22.6 / +17.4 (253) | −28.7 / +13.4 (47) |
| `sell_sim_5_order_5_holders_20` | extend held combos | −17.1 / +22.9 (150) | −19.5 / +22.6 (21) |
| `exit_sl40_else_24h` | tighter stop + 24h | −55.0 / −15.0 (255) | −45.2 / −3.1 (48) |

None adopted. Best partial=0 full-sample:
`sell_sim_5_order_5_holders_20` (still a losing book at −17.1%).

### Hypotheses

| ID | Action | Result (one line) |
|---|---|---|
| H1 | remeasured | Liq ok med −3.6% (n=1077) vs GO −40.0%; lp_lock −99.9% (n=130); order_cap −3.2% (n=751); pool_pair −5.5% (n=192). Not inversion. |
| H2 | remeasured + post-AM | Full: GO −40.0% vs null −5.7%, beat 31.4%, p=1.0. Post-AM: −42.1% vs −6.8%, beat 29.2%, p=0.998. |
| H5 | prior tested (record kept) | NG EIA failed OOS. |
| H8 | remeasured | pump −43.1% (n=196) vs other −28.7% (n=59). |
| H10 | prior tested (record kept) | Funding decile does not clear 20 bp. |
| H13 | **tested** (Yahoo commodity TSMOM panel) | OOS 2014-04+ TOM mean **−0.0657%** vs other **+0.0264%** (spread **−0.0921** pp, n_TOM=459, NW t −1.376). TOM-only share of OOS cum **−0.7128**. Opposite of published MOM-TOM. Roll/TOM contamination open. Not a memecoin tweak. |
| H3–H4, H6–H7, H9, H11–H12, H14 | queued | H12 still next free crypto candidate after H13 miss (DefiLlama emissions + multi-alt klines). |

### Open questions worth harvesting next

1. After +72h quotes: does any GO print a durable positive multi-day return?
2. Does `max_order_pct_5`'s recovered Δ (+9.7 this window) survive a later calendar
   cut, or is the morning-to-evening swing already the multiple-testing tax among
   63 trials?
3. H12 token-unlock overlay (DefiLlama emissions + multi-alt klines) — next free
   crypto series after H13's miss.
4. Keep infra out of gate statistics; LP-lock / pool-pair remain the 2×-runner story.
