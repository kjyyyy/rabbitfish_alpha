# Research journal — grok-preflight paper (v0.17, 13 Dec 2026)

## AM entry (morning harvest)

- Run date: 2026-12-13 (UK), morning
- Snapshot: paper.db dump, max check ts 2026-12-13 09:17:19 UTC
- Distinct mints checked: **266**
- GO / reject / infra: **27 / 228 / 11**
- Library / Deflated Sharpe / forward weeks: **n/a** (not an equity-factor harvest)
- GO positions with 1h `ok` outcome: **25**
- GO 1h median / total PnL: **−22.9% / −0.4537 SOL**
- GO 6h: n=12, median −55.2%, PnL −0.3225 SOL
- Variants tried this morning: **28** (baseline + ignore-gate + one-lever grids)
- Best honest in-sample (partial=0): `max_order_pct_5` (1h med −16.4%, n=38)
- Claim tier supported: **none**
- Artifact: `sources/paper-db-dump-am.sql`, `sources/summary-am.json`,
  `sources/variants-am.csv`

| Source | Signals in dump | Checked | GO | Reject | Infra |
|---|---|---|---|---|---|
| dexscreener_profiles | 81 | 79 | 25 | 44 | 10 |
| rugcheck_new | 187 | 187 | 2 | 184 | 1 |

(Two DexScreener signals in the AM dump had not yet produced a `checks` row.)

### What changed since v0.16 (2026-12-12 opening night) — AM note

| | v0.16 dump (23:44 UTC) | v0.17 AM dump (09:17 UTC) |
|---|---|---|
| Checked | 70 | 266 |
| GO | 8 | 27 |
| Reject | 56 | 228 |
| Infra | 6 | 11 |
| Priced GO outcomes | 0 | 25 (1h) / 12 (6h) |
| Rejected-then-ran 2× | null | 1 (liquidity, 4.21×) |
| GO-then-fell 90% | null | 1 |

---

## PM entry (evening harvest, ~21:45 UK)

- Run date: 2026-12-13 (UK), evening — **same calendar folder updated in place**
- Snapshot: `sources/paper-db-dump.sql`, max check ts **2026-12-13 21:45:04 UTC**
- SHA-256: `ac63d5ce0baf2eef729ac132b0982b2eb20a7ca5ad9bfff5ac6804f94bba93a1`
- Distinct mints checked: **929** (+663 since AM)
- GO / reject / infra: **68 / 810 / 51**
- GO rate of judged: **7.7%** (was 10.6% AM)
- GO 1h `ok`: **n=59**, win 10.2%, median **−37.5%**, mean −35.7%, worst −97.1%,
  best +135.8%, total PnL **−1.0525 SOL** (pending 8, dead **1**)
- GO 6h `ok`: **n=45**, win 8.9%, median **−51.7%**, total PnL **−1.1484 SOL**
- 24h / 72h: still **all pending** on GO (and pending/no_position overall)
- Passed-then-rugged (dead or ≤ −90%): **5** (was 1 at AM)
- Rejected-then-ran ≥2×: **4**, all `3_liquidity` (was 1)
- New tweak ideas this evening: **14** (exits, sizing, source filter, combos)
- Cumulative distinct trials: **42**
- Claim tier supported: **none**

| Source | Signals | Checked | GO | Reject | Infra |
|---|---|---|---|---|---|
| dexscreener_profiles | 161 | 160 | 59 | 81 | 20 |
| rugcheck_new | 769 | 769 | 9 | 729 | 31 |

### What changed since the AM harvest (same day)

| | AM (09:17) | PM (21:45) |
|---|---|---|
| Checked | 266 | **929** |
| GO | 27 | **68** |
| Reject | 228 | **810** |
| Infra | 11 | **51** |
| Leading reject gate | 3_liquidity (97) | **2_sell_sim (351)** |
| GO 1h n / med / PnL | 25 / −22.9% / −0.45 | **59 / −37.5% / −1.05** |
| GO 6h n / med | 12 / −55.2% | **45 / −51.7%** |
| GO dead (1h) | 0 | **1** |
| Fell ≤ −90% (ok) | 1 | **4** (+1 dead → 5 rugged) |
| Rejected-then-ran 2× | 1 | **4** |
| Outcomes pending (rows) | 545 | **2100** |
| Tweak trials (cum.) | 28 | **42** |

**NEW-since-AM GO book** (true post-AM sample for retesting AM tweaks): 41 GO;
1h n=32, median **−40.1%**, PnL −0.5315 SOL — weaker than the AM cohort.

**OOS hold-up (AM promising → NEW):** `max_order_pct_5` and `max_order_pct_3`
kept a positive Δ median vs NEW baseline; `max_impact_pct_1` **failed** OOS;
`holders_top10_20` held on tiny n. Absolute medians remain largely negative —
**no promotion**. Exit rules (TP/SL / prefer 6h) underperformed baseline 1h marks
on this dump.

Bot `paper-report-2026-12-13.txt` attached with the upload is still the AM cut;
PM numbers above are from the dump only.

### Open questions worth harvesting next

1. After +24h / +72h quotes: does GO vs reject separate on median / fell-90 / ran-2×?
2. Does `max_order_pct_5` still beat baseline on a **later calendar** window (true
   post-PM holdout), or was the OOS lift same-day noise among 42 trials?
3. Liquidity rejects running ≥2× (now 4) — rate or one-off cluster?
4. Recalibrate Gate 5 once a creator-history source exists.
5. Keep infra out of gate statistics; sell-sim no-routes still dominate RugCheck.
