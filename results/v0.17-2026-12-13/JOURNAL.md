# Research journal — grok-preflight paper, first outcomes

- Run date: 2026-12-13 (UK)
- Snapshot: paper.db dump, max check ts 2026-12-13 09:17:19 UTC
- Distinct mints checked: 266
- GO / reject / infra: 27 / 228 / 11
- Library / Deflated Sharpe / forward weeks: **n/a** (not an equity-factor harvest)
- GO positions with 1h `ok` outcome: 25
- GO 1h median / total PnL: −22.9% / −0.4537 SOL
- Claim tier supported: **none**

| Source | Signals in dump | Checked | GO | Reject | Infra |
|---|---|---|---|---|---|
| dexscreener_profiles | 81 | 79 | 25 | 44 | 10 |
| rugcheck_new | 187 | 187 | 2 | 184 | 1 |

(Two DexScreener signals in the dump had not yet produced a `checks` row.)

## What changed since v0.16 (2026-12-12 opening night)

| | v0.16 dump (23:44 UTC) | v0.17 dump (09:17 UTC) |
|---|---|---|
| Checked | 70 | 266 |
| GO | 8 | 27 |
| Reject | 56 | 228 |
| Infra | 6 | 11 |
| Priced GO outcomes | 0 | 25 (1h) / 12 (6h) |
| Rejected-then-ran 2× | null | 1 (liquidity, 4.21×) |
| GO-then-fell 90% | null | 1 |

## Open questions worth harvesting next

1. After +24h / +72h quotes exist: does GO vs reject (by gate) separate on median /
   fell-90% / ran-2×, or is GO just an expensive random subset?
2. Recurrence of GO ≥90% falls — one leak so far is not a rate.
3. Keep ignore-gate / threshold grids **pre-registered** for a later window; do not
   promote `max_order_pct_5` from this in-sample winner among 28 tries.
4. Recalibrate or replace Gate 5 once a creator-history source exists.
5. Keep infra out of gate statistics.
