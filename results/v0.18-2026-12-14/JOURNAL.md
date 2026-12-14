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
