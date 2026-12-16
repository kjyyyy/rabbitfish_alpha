# Research journal — grok-preflight paper (v0.20, 16 Dec 2026)

## AM entry (morning harvest)

- Run date: 2026-12-16 (Europe/London), **morning (AM)**
- Snapshot: `sources/paper-db-dump.sql.gz`, max check ts **2026-12-16T09:35:44.225610+00:00**
- SHA-256 (uncompressed): `97b0d31da7f874f74cd636e154e3e65b3770a00b01c505422bdb4ff979ba5cdb`
- Distinct mints checked: **4329** (task brief guessed 4328; dump wins)
- GO / reject / infra: **305 / 3700 / 324**
- GO rate of judged: **7.6%** (was 7.2% at v0.19 PM)
- Library / Deflated Sharpe / forward weeks: **n/a** (not an equity-factor harvest)
- GO 1h `ok`: **n=301**, win 14.6%, median **−38.2%**, mean −25.2%, worst −99.3%,
  best +728.2%, total PnL **−3.7901 SOL** (pending 3, dead **1**)
- GO 6h `ok`: **n=283**, win 8.8%, median **−49.0%**, total PnL **−5.6322 SOL**
  (pending 22)
- GO 24h `ok`: **n=207**, win **7.7%**, median **−65.5%**, total PnL **−5.2771 SOL**
  (pending 97, dead 1)
- GO 72h `ok`: **n=27**, win **0.0%**, median **−67.6%**, mean −63.9%, worst −97.5%,
  best −12.4%, total PnL **−0.8629 SOL** (pending 278). First priced 72h GO cell.
  Overall outcome `ok` at 72h = **150** (mostly rejects); dead 79; pending 3356
- Longest elapsed `ok`: **n=302**, win 8.3%, median **−59.1%**, total **−6.6780 SOL**
  (1h×19, 6h×76, 24h×180, 72h×27)
- Passed-then-rugged (dead or ≤ −90%): **41** (was 33 at v0.19 PM)
- Rejected-then-ran ≥2×: **47** (was 43). Liquidity: lp_lock **16**, pool_pair **9**,
  order_pct_cap **3**
- New tweak ideas this morning: **4**
- Cumulative distinct trials: **67** (notes said 63 before this run; `TWEAKS.md`
  agreed — 63 through v0.19 PM + 4 new = 67)
- Hypotheses: H1–H2 / H8 remeasured; H5 / H10 / H13 prior records kept; **H12**
  tested (DefiLlama unlocks + Yahoo). Still queued: H3–H4, H6–H7, H9, H11, H14
- Claim tier supported: **none**
- Paper report (`sources/paper-report-2026-12-16.txt`): 4279 / 304 / 3660 / 315.
  Dump is authoritative (4329 / 305 / 3700 / 324). Brief 6h `ok` 1845 is **1846**
  in this dump

| Source | Signals | Checked | GO | Reject | Infra |
|---|---|---|---|---|---|
| dexscreener_profiles | 606 | 605 | 251 | 298 | 56 |
| rugcheck_new | 3724 | 3724 | 54 | 3402 | 268 |

(One DexScreener signal still had no `checks` row.)

### What changed since v0.19 PM (2026-12-15 ~21:40 UTC)

| | v0.19 PM | v0.20 AM |
|---|---|---|
| Checked | 3830 | **4329** |
| GO | 256 | **305** |
| Reject | 3311 | **3700** |
| Infra | 263 | **324** |
| GO rate (judged) | 7.2% | **7.6%** |
| Outcomes ok 1h / 6h / 24h / 72h | 1769 / 1625 / 1369 / 0 | **1992 / 1846 / 1474 / 150** |
| GO 1h n / med / PnL | 255 / −40.0% / −3.74 | **301 / −38.2% / −3.79** |
| GO 6h n / med / PnL | 226 / −55.2% / −5.15 | **283 / −49.0% / −5.63** |
| GO 24h n / med / PnL | 170 / −67.4% / −4.80 | **207 / −65.5% / −5.28** |
| GO 72h n / med / PnL | 0 / — / — | **27 / −67.6% / −0.86** |
| Passed-then-rugged | 33 | **41** |
| Rejected-then-ran 2× | 43 | **47** |
| Tweak trials (cum.) | 63 | **67** |

**Pre-PM GO book, remeasured** (256 GO ≤ PM max): 1h n=255, median **−40.0%**,
PnL **−3.7353 SOL** (matches last night’s cell). 6h n=256, median **−55.2%**.
24h n=207, median **−65.5%** — the whole priced 24h GO cell is still mostly this
cohort plus a little AM growth.

**NEW-since-PM GO book** (499 checks, 49 GO): 1h n=46, median **−19.5%**,
PnL **−0.0548 SOL**. 6h n=27, median **−11.2%**, win 22.2%. 24h/72h n=0.

### OOS hold-up (tweaks invented through v0.19 PM → post-PM checks only)

Baseline post-PM 1h: n=46, median **−19.5%**, PnL −0.0580 SOL (standardised).

| Variant | Post-PM n / med / Δmed | Held? |
|---|---|---|
| `max_order_pct_5` | 64 / **−8.7%** / **+10.8** | yes on Δ; absolute still negative; PnL −0.086 worse than baseline |
| `max_order_pct_5_holders_20` | 31 / **−3.4%** / **+16.1** | yes on Δ; tiny n |
| `sell_sim_5_order_5` | 62 / −7.5 / +12.0 | held |
| `holders_top10_20` | 13 / −7.8 / +11.7 | held, tiny n |
| `max_order_pct_5_impact_1` | 41 / −6.7 / **+12.8** | held |
| `max_order_pct_4` (v0.19 PM idea) | 60 / −9.7 / **+9.8** | first true OOS: held on Δ |
| `max_order_pct_5_holders_25` | 44 / −4.4 / **+15.1** | first true OOS: held on Δ; PnL +0.283 |
| `sell_sim_5_order_5_holders_20` | 31 / −3.4 / **+16.1** | first true OOS: held on Δ |
| `exit_sl40_else_24h` | 46 / −21.6 / **−2.1** | failed |
| `dexscreener_source_only` | 40 / −16.2 / +3.3 | held this window |
| `dex_only_max_order_5` | 57 / −6.7 / +12.8 | held (had failed prior post-AM) |
| `rugcheck_source_only` | 6 / −47.9 / −28.4 | failed |

**Nothing promoted.** Absolute medians remain negative on the full book. Post-PM
baseline median (−19.5%) is less brutal than prior windows, so positive Δs are
easier; I = 67, √(2 log 67) ≈ 2.90. Confidence **low**.

### New AM ideas (4 trials)

| Idea | Source | Full 1h med / Δ (n) | Post-PM med / Δ (n) |
|---|---|---|---|
| `exit_always_72h` | first 72h ok quotes | −59.1 / −20.9 (302) | −21.6 / −2.1 (46) |
| `exit_prefer_longest_1h6h24h72h` | longest incl. 72h | −59.1 / −20.9 (302) | −21.6 / −2.1 (46) |
| `exit_sl40_else_72h` | extend sl40_else_24h | −52.8 / −14.6 (301) | −21.6 / −2.1 (46) |
| `holders_near_miss_30_to_31` | INSIGHTS 30.8/30.9 near misses | −38.1 / +0.1 (312, partial=11) | −16.2 / +3.3 (50, partial=4) |

None adopted. The three 72h exit marks are worse than the 1h baseline on both
full and OOS samples (and the post-PM window still has **no** 72h GO quotes, so
they mostly fall back to 6h/1h). `holders_near_miss_30_to_31` is partial and not
promotable under the lab rule.

### Hypotheses

| ID | Action | Result (one line) |
|---|---|---|
| H1 | remeasured | Liq ok med −3.6% (n=1191) vs GO −38.2%; lp_lock −99.9% (n=151); order_cap −3.2% (n=832); pool_pair −5.3% (n=204). Not inversion. |
| H2 | remeasured + post-PM | Full: GO −38.5% vs null −5.4%, beat 30.7%, p=1.0. Post-PM: −21.2% vs −4.0%, beat 33.3%, p=0.997. |
| H5 | prior tested (record kept) | NG EIA failed OOS. |
| H8 | remeasured | pump −40.0% (n=231) vs other −28.6% (n=70). |
| H10 | prior tested (record kept) | Funding decile does not clear 20 bp. |
| H13 | prior tested (record kept) | MOM-TOM failed OOS on free Yahoo panel. |
| H12 | **tested** (DefiLlama + Yahoo) | OOS CAR[−7,+7] mean **−2.07%** (n=54). Overlay gross OOS mean +0.0015% vs baseline −0.0503% (lift +0.052 pp/day); net of 10 bp RT ≈ flat. IS overlay **hurt**. Schedule look-ahead material. Claim tier none. |
| H3–H4, H6–H7, H9, H11, H14 | queued | See `CARDS.md` / `hypotheses.json`. |

### Open questions worth harvesting next

1. Once more GO 72h quotes land: does any GO print a durable positive multi-day
   return, or does the 0% win / −67.6% median hold?
2. Do the v0.19 PM ladder/combo ideas (`max_order_pct_4`,
   `max_order_pct_5_holders_25`, `sell_sim_5_order_5_holders_20`) keep positive Δ
   on a later calendar cut, or is this morning’s post-PM window a soft baseline?
3. H9 CFTC hedging pressure (free COT + futures) — next free commodity candidate
   after H12’s look-ahead caveat.
4. Keep infra out of gate statistics; LP-lock / pool-pair remain the 2×-runner story.

---

*An evening (PM) run today should update this same folder in place — keep the AM
dump as `sources/paper-db-dump-am.sql.gz` when that happens.*
