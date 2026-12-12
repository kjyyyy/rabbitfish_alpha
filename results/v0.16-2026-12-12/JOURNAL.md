# Research journal — grok-preflight paper, opening night

- Run date: 2026-12-12 (UK / GMT)
- Snapshot: paper.db dump at 2026-12-12 23:44:08 UTC
- Distinct mints checked: 70
- GO / reject / infra: 8 / 56 / 6
- Library / Deflated Sharpe / forward weeks: **n/a** (not an equity-factor harvest)
- Positions with priced outcomes: 0
- Claim tier supported: **none**

| Source | Signals in dump | Checked | GO | Reject | Infra |
|---|---|---|---|---|---|
| dexscreener_profiles | 34 | 33 | 8 | 19 | 6 |
| rugcheck_new | 37 | 37 | 0 | 37 | 0 |

(One DexScreener signal in the dump had not yet produced a `checks` row.)

## Open questions worth harvesting next

1. After +24h / +72h quotes exist: which failing gate, if any, concentrates coins that later
   run ≥2×? (Possible over-tight gate.)
2. Do any GO coins later fall ≥90%? (Safety-filter leak.)
3. Recalibrate or replace Gate 5 once a creator-history source exists — every GO tonight is
   size-halved by missing data, not by adverse history.
4. Keep infra (RPC 429 / tx version) out of gate statistics; track it separately so it cannot
   inflate a "rejection rate."
