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

*No PM entry yet for 15 Dec — this folder is the AM run only.*
