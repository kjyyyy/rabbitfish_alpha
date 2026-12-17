#!/usr/bin/env python3
"""H16 — Entry-hour conditioning for grok-preflight GO vs random-entry null.

Pre-registered (ideas-2026-12-17.md H16 / arXiv:2606.08232):
  - Bucket check timestamps into four UTC windows: 00-06, 06-12, 12-18, 18-24.
  - For each bucket, compare GO 1h ok median to the H2-style random same-feed
    null (checked mints with a priced 1h quote in a ±15 min window).
  - One pre-registered contrast: whether GO−null Δ differs across buckets.
  - Permutation: shuffle bucket labels among GO rows with peers; recompute the
    range of bucket Δs (max−min). One-sided p = how often shuffled range ≥ observed.

Data: this folder's paper-db dump only (free, already committed). No spend.

Caveats: small n per bucket; hour may proxy feed mix; memecoin Jupiter marks are
unreliable; this is one more trial against a losing GO book. Claim tier: none.

Usage:
  python3 h16_entry_hour.py
"""

from __future__ import annotations

import gzip
import json
import random
import sqlite3
import statistics
import tempfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
DUMP_GZ = HERE / "sources" / "paper-db-dump.sql.gz"
OUT = HERE / "h16_results.json"

BUCKETS = (
    ("00-06", 0, 6),
    ("06-12", 6, 12),
    ("12-18", 12, 18),
    ("18-24", 18, 24),
)
SEED = 20261217
K_NULL = 5
WINDOW_S = 30 * 60
N_PERM = 2000


def load_db(dump: Path) -> sqlite3.Connection:
    tmp = tempfile.NamedTemporaryFile(prefix="paper_h16_", suffix=".db", delete=False)
    tmp.close()
    con = sqlite3.connect(tmp.name)
    con.row_factory = sqlite3.Row
    sql = gzip.open(dump, "rt", encoding="utf-8").read()
    con.executescript(sql)
    return con


def ret_pct(size_sol: float | None, value_sol: float | None) -> float | None:
    if size_sol is None or value_sol is None or size_sol == 0:
        return None
    return 100.0 * (float(value_sol) - float(size_sol)) / float(size_sol)


def bucket_label(ts: float) -> str:
    hour = datetime.fromtimestamp(ts, timezone.utc).hour
    for name, lo, hi in BUCKETS:
        if lo <= hour < hi:
            return name
    return "18-24"


def main() -> None:
    if not DUMP_GZ.exists():
        raise SystemExit(f"missing dump: {DUMP_GZ}")
    con = load_db(DUMP_GZ)
    checks = list(
        con.execute(
            "SELECT mint, ts, go, category, size_sol FROM checks ORDER BY ts"
        )
    )
    outcomes: dict[str, dict[str, Any]] = {}
    for row in con.execute(
        "SELECT mint, horizon_h, status, value_sol FROM outcomes WHERE horizon_h = 1"
    ):
        outcomes[row["mint"]] = dict(row)

    def ret_1h(mint: str, size_sol: float | None) -> float | None:
        o = outcomes.get(mint)
        if not o or o["status"] != "ok":
            return None
        return ret_pct(size_sol, o["value_sol"])

    timed = list(checks)
    go_rows = [c for c in checks if c["go"] == 1 or c["category"] == "go"]

    rng = random.Random(SEED)
    paired: list[dict[str, Any]] = []
    for g in go_rows:
        gr = ret_1h(g["mint"], g["size_sol"])
        if gr is None:
            continue
        lo, hi = g["ts"] - WINDOW_S / 2, g["ts"] + WINDOW_S / 2
        cands = [
            c
            for c in timed
            if lo <= c["ts"] <= hi
            and c["mint"] != g["mint"]
            and ret_1h(c["mint"], c["size_sol"]) is not None
        ]
        if not cands:
            continue
        if len(cands) >= K_NULL:
            draw = rng.sample(cands, K_NULL)
        else:
            draw = [rng.choice(cands) for _ in range(K_NULL)]
        nulls = [ret_1h(c["mint"], c["size_sol"]) for c in draw]
        nulls = [x for x in nulls if x is not None]
        if not nulls:
            continue
        null_med = statistics.median(nulls)
        paired.append(
            {
                "mint": g["mint"],
                "ts": g["ts"],
                "bucket": bucket_label(g["ts"]),
                "go_1h": gr,
                "null_median": null_med,
                "diff": gr - null_med,
                "n_null": len(nulls),
            }
        )

    by_bucket: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for p in paired:
        by_bucket[p["bucket"]].append(p)

    bucket_stats: dict[str, Any] = {}
    deltas: list[float] = []
    for name, _, _ in BUCKETS:
        rows = by_bucket.get(name, [])
        if not rows:
            bucket_stats[name] = {"n": 0}
            continue
        go_med = statistics.median([r["go_1h"] for r in rows])
        null_med = statistics.median([r["null_median"] for r in rows])
        delta = go_med - null_med
        deltas.append(delta)
        beat = sum(1 for r in rows if r["go_1h"] > r["null_median"])
        bucket_stats[name] = {
            "n": len(rows),
            "go_1h_median_pct": round(go_med, 1),
            "null_1h_median_pct": round(null_med, 1),
            "go_minus_null_pp": round(delta, 1),
            "paired_beat_rate_pct": round(100.0 * beat / len(rows), 1),
        }

    obs_range = (max(deltas) - min(deltas)) if len(deltas) >= 2 else None
    labels = [p["bucket"] for p in paired]
    diffs = [p["diff"] for p in paired]
    ge = 0
    if obs_range is not None and paired:
        for _ in range(N_PERM):
            shuffled = labels[:]
            rng.shuffle(shuffled)
            tmp: dict[str, list[float]] = defaultdict(list)
            for lab, d in zip(shuffled, diffs, strict=True):
                tmp[lab].append(d)
            meds = []
            for name, _, _ in BUCKETS:
                xs = tmp.get(name, [])
                if xs:
                    meds.append(statistics.median(xs))
            if len(meds) >= 2 and (max(meds) - min(meds)) >= obs_range:
                ge += 1
        p_range = (ge + 1) / (N_PERM + 1)
    else:
        p_range = None

    # Overall (matches H2 style on full book)
    overall_go = statistics.median([p["go_1h"] for p in paired]) if paired else None
    overall_null = (
        statistics.median([p["null_median"] for p in paired]) if paired else None
    )

    result = {
        "id": "H16",
        "title": "Entry-hour conditioning of GO vs random-entry null",
        "status": "tested",
        "source": (
            "ideas-2026-12-17.md H16; arXiv:2606.08232 (prior: non-significant hour "
            "effect on a small paper sample)"
        ),
        "data": "sources/paper-db-dump.sql.gz (GO + priced peers only)",
        "params": {
            "buckets_utc": [b[0] for b in BUCKETS],
            "seed": SEED,
            "k_null": K_NULL,
            "window_seconds": WINDOW_S,
            "n_perm": N_PERM,
            "pre_registered_contrast": "range of (GO median − null median) across buckets",
        },
        "n_go_with_peers": len(paired),
        "overall": {
            "go_1h_median_pct": None if overall_go is None else round(overall_go, 1),
            "null_1h_median_pct": (
                None if overall_null is None else round(overall_null, 1)
            ),
            "go_minus_null_pp": (
                None
                if overall_go is None or overall_null is None
                else round(overall_go - overall_null, 1)
            ),
        },
        "by_bucket": bucket_stats,
        "observed_delta_range_pp": None if obs_range is None else round(obs_range, 1),
        "perm_p_one_sided_range_ge_obs": (
            None if p_range is None else round(p_range, 4)
        ),
        "limitation": (
            "Small n per bucket; hour may proxy DexScreener vs RugCheck mix; Jupiter "
            "memecoin quotes unreliable; GO book already loses vs null overall. Source "
            "paper itself reported non-significant hour effect."
        ),
        "verdict": (
            "Pre-registered hour-bucket contrast on GO−null Δ. If permutation p is not "
            "small, do not claim hour conditioning. Absolute GO medians remain negative. "
            "Claim tier: none."
        ),
        "claim_tier": None,
        "confidence": "low",
        "counts_as_paper_gate_tweak_trial": False,
        "note": (
            "Hypothesis test on the paper book, not a gate-threshold tweak; not added "
            "to the TWEAKS cumulative trial count."
        ),
    }

    # Honest one-line read for CARDS/JOURNAL
    if p_range is None:
        result["one_line"] = "Insufficient priced GO rows for bucket contrast."
    elif p_range > 0.05:
        result["one_line"] = (
            f"Hour buckets do not separate GO−null Δ (range {result['observed_delta_range_pp']} "
            f"pp, perm p={result['perm_p_one_sided_range_ge_obs']}). Fails."
        )
        result["passes"] = False
    else:
        result["one_line"] = (
            f"Hour-bucket Δ range {result['observed_delta_range_pp']} pp looks large "
            f"(perm p={result['perm_p_one_sided_range_ge_obs']}), but absolute GO medians "
            "stay negative and n per bucket is small — not a claim."
        )
        result["passes"] = False  # still no claim / no promotion

    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
