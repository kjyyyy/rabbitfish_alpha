# Research journal — grok-preflight paper (v0.21, 17 Dec 2026)

## AM entry (morning harvest)

- Run date: 2026-12-17 (Europe/London), **morning (AM)** — evening run will update this
  same folder in place via its own PR
- Snapshot: `sources/paper-db-dump.sql.gz`, max check ts **2026-12-17T09:18:28.577471+00:00**
- SHA-256 (uncompressed): `fee16bb2cc68a279d7bc53330a278b30c835670fa413b9d1d1657cd44c7eef8f`
- Distinct mints checked: **4918** (task brief guessed 4918; dump wins)
- GO / reject / infra: **362 / 4173 / 383**
- GO rate of judged: **8.0%** (was 7.9% at v0.20 PM)
- Library / Deflated Sharpe / forward weeks: **n/a** (not an equity-factor harvest)
- GO 1h `ok`: **n=359**, win 17.5%, median **−37.5%**, mean −25.0%, worst −99.3%,
  best +728.2%, total PnL **−4.4866 SOL** (pending 2, dead **1**)
- GO 6h `ok`: **n=345**, win 9.6%, median **−50.2%**, total PnL **−5.9645 SOL**
  (pending 17)
- GO 24h `ok`: **n=304**, win **8.6%**, median **−65.2%**, total PnL **−6.7089 SOL**
  (pending 57, dead 1)
- GO 72h `ok`: **n=107**, win **1.9%**, median **−74.0%**, mean −62.0%, worst −99.8%,
  best +291.5%, total PnL **−3.3163 SOL** (pending 254, dead 1). First non-zero GO
  72h win rate (was 0% at v0.20 PM n=61). Still a losing book; one/few winners do
  not change the claim tier.
- Longest elapsed `ok`: **n=360**, win 9.2%, median **−65.2%**, total **−8.2626 SOL**
  (matches bot report −8.289 SOL / −65.4% within rounding / dump freshness)
- Passed-then-rugged (dead or ≤ −90%): **57** (was 48 at v0.20 PM)
- Rejected-then-ran ≥2×: **55** (was 50). Liquidity: lp_lock **18**, pool_pair **12**,
  order_pct_cap **3** (gate breakdown: liquidity 33, holders 10, authority 5,
  sell_sim 3, chase 3, creator 1)
- New tweak ideas this morning: **4**
- Cumulative distinct trials: **75** (71 through v0.20 PM + 4 new)
- Hypotheses: H1–H2 / H8 remeasured; H5 / H9 / H10 / H12 / H13 prior records kept;
  **H16** tested (entry-hour buckets on paper.db); **H18** tested (DOY seasonality
  on Yahoo ETF panel). Still queued: H3–H4, H6–H7, H11, H14, **H15**, **H17**
- Claim tier supported: **none**
- Paper report (`sources/paper-report-2026-12-17.txt`): 4907 / 362 / 4162 / 383.
  Dump is authoritative (4918 / 362 / 4173 / 383). Outcome `ok` vs brief: 1h 2291,
  6h 2236, 24h 1992, 72h 959 (dump wins)

| Source | Signals | Checked | GO | Reject | Infra |
|---|---|---|---|---|---|
| dexscreener_profiles | 743 | 742 | 301 | 372 | 69 |
| rugcheck_new | 4176 | 4176 | 61 | 3801 | 314 |

(One DexScreener signal still had no `checks` row: 743 signals vs 742 checked.)

### What changed since v0.20 PM (2026-12-16 ~21:43 UTC)

| | v0.20 PM | v0.21 AM |
|---|---|---|
| Checked | 4712 | **4918** |
| GO | 342 | **362** |
| Reject | 4003 | **4173** |
| Infra | 367 | **383** |
| GO rate (judged) | 7.9% | **8.0%** |
| Outcomes ok 1h / 6h / 24h / 72h | 2201 / 2057 / 1763 / 412 | **2291 / 2236 / 1992 / 959** |
| GO 1h n / med / PnL | 336 / −37.7% / −4.10 | **359 / −37.5% / −4.49** |
| GO 6h n / med / PnL | 312 / −49.6% / −5.19 | **345 / −50.2% / −5.96** |
| GO 24h n / med / PnL | 255 / −67.0% / −6.76 | **304 / −65.2% / −6.71** |
| GO 72h n / med / PnL | 61 / −76.4% / −2.03 | **107 / −74.0% / −3.32** |
| Passed-then-rugged | 48 | **57** |
| Rejected-then-ran 2× | 50 | **55** |
| Tweak trials (cum.) | 71 | **75** |

**Pre-PM GO book, remeasured** (342 GO ≤ PM max): 1h n=341, median **−37.5%**,
PnL **−4.1604 SOL**.

**NEW-since-PM GO book** (206 checks, 20 GO): 1h n=18, median **−36.0%**,
PnL **−0.3262 SOL** (win 22.2%). 6h/24h/72h still thin on this window.

### OOS hold-up (tweaks invented through v0.20 PM → post-PM checks only)

Baseline post-PM 1h: n=18, median **−36.0%**, PnL −0.3262 SOL (standardised).
**Small holdout — treat every Δ with caution.**

| Variant | Post-PM n / med / Δmed | Held? |
|---|---|---|
| `max_order_pct_5` | 20 / **−30.7%** / **+5.3** | yes on Δ; absolute still negative; PnL slightly worse |
| `max_order_pct_4` | 19 / −31.4 / **+4.6** | yes this window (failed last night’s post-AM cut) |
| `sell_sim_5_order_5` | 20 / −30.7 / **+5.3** | held |
| `max_order_pct_6` | 23 / −27.0 / **+9.0** | held (first true OOS for v0.20 PM idea) |
| `max_order_pct_5_holders_20` | 7 / −57.1 / **−21.1** | **failed**; tiny n |
| `dex_only_order_5_holders_25` | 12 / −46.7 / **−10.7** | **failed** (had +10.3 first-look post-AM) |
| `exit_sl40_else_24h` / 72h exits | 18 / −39.4 / −3.4 | failed |

**Nothing promoted.** Soft / tiny post-PM n=18 again. Flip-flop on
`max_order_pct_4` and failure of last night’s best first-look
(`dex_only_order_5_holders_25`) is the multiple-testing tax. I = 75,
√(2 log 75) ≈ 2.94. Confidence **low**.

### New AM ideas (4 trials)

| Idea | Source | Full 1h med / Δ (n) | Post-PM med / Δ (n) |
|---|---|---|---|
| `sell_sim_5_order_5_holders_25` | held sell_sim_5_order_5 + softer holders 25 | −19.5 / +18.0 (349) | −44.3 / **−8.3** (14) |
| `max_order_pct_7` | ladder between 6 and 8 | −20.8 / +16.7 (507) | −27.0 / +9.0 (23) |
| `dex_only_sell_sim_5_order_5` | dex-only + sell_sim_5_order_5 | −21.2 / +16.3 (351) | −30.7 / +5.3 (18) |
| `exit_sl30_else_6h` | INSIGHTS GO leak / tighter stop | −46.0 / −8.5 (359) | −39.4 / −3.4 (18) |

None adopted. `sell_sim_5_order_5_holders_25` already fails Δ on first-look
post-PM. `max_order_pct_7` and `dex_only_sell_sim_5_order_5` look better on Δ
but absolute medians remain negative and n_OOS is tiny.

### Hypotheses

| ID | Action | Result (one line) |
|---|---|---|
| H1 | remeasured | Liq ok med −3.6% (n=1363) vs GO −37.5%; lp_lock −99.8% (n=176); order_cap −3.2% (n=960); pool_pair −5.3% (n=220). Not inversion. |
| H2 | remeasured + post-PM | Full: GO −37.9% vs null −5.1%, beat 31.7%, p=1.0. Post-PM: −36.0% vs −5.0%, beat 27.8%, p=0.966. |
| H5 | prior tested (record kept) | NG EIA failed OOS. |
| H8 | remeasured | pump −38.9% (n=282) vs other −29.8% (n=77). |
| H9 | prior tested (record kept) | CFTC hedging pressure OOS failed. |
| H10 | prior tested (record kept) | Funding decile does not clear 20 bp. |
| H12 | prior tested (record kept) | Unlock overlay; schedule look-ahead blocks claim. |
| H13 | prior tested (record kept) | MOM-TOM failed OOS on free Yahoo panel. |
| H16 | **tested** (paper.db hours) | Four UTC buckets; GO−null Δ range 10.6 pp; perm p=0.6412. Fails. |
| H18 | **tested** (Yahoo ETF DOY) | OOS net ann ≈ −26.2% (NW t −9.78); does not beat DOY-shuffle placebo. Fails. |
| H3–H4, H6–H7, H11, H14, H15, H17 | queued | See `CARDS.md` / `hypotheses.json`. H15 = MELT (CC BY-NC; Drive bulk). H17 = EIA NG winter/summer. |

### Open questions worth harvesting next

1. GO 72h now has a non-zero win rate at n=107 — is that one outlier (+291.5%
   best) or the start of a thicker right tail as pending clears?
2. `max_order_pct_5` Δ recovered to +5.3 on this post-PM cut after last night’s
   +0.4 — next cut decides noise vs lever (I=75).
3. H15 MELT offline validation remains the cleanest path for H4/H11 blockers if
   Drive files are licence-clean and sized for research use without spend.
4. Keep infra out of gate statistics; LP-lock / pool-pair remain the 2×-runner story.
