#!/usr/bin/env python3
"""Recompute grok-preflight paper metrics from the committed SQLite dump (v0.21 AM).

Source of truth: sources/paper-db-dump.sql.gz (AM harvest 2026-12-17).
Frozen ledgers:
sources/variants-am.csv, sources/variants_oos-am.csv (v0.18 AM),
sources/variants-pm.csv, sources/variants_oos-pm.csv (v0.18 PM),
sources/variants-v019-am.csv, sources/variants_oos-v019-am.csv (v0.19 AM),
sources/variants-v019-pm.csv, sources/variants_oos-v019-pm.csv (v0.19 PM),
sources/variants-v020-am.csv, sources/variants_oos-v020-am.csv (v0.20 AM),
sources/variants-v020-pm.csv, sources/variants_oos-v020-pm.csv (v0.20 PM full +
post-v0.20-AM OOS — not rewritten).

Out-of-sample split for tweaks invented through the v0.20 PM harvest: checks with
ts after the PM max (2026-12-16T21:43:17.513350+00:00).

Usage (from this folder):
  python3 analyze_paper_dump.py

Writes summary.json, funnel.csv, outcomes.csv, variants.csv, variants_oos.csv,
hypotheses.json into this folder, and refreshes ../../TWEAKS.md.
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import json
import math
import random
import sqlite3
import statistics
import tempfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

HERE = Path(__file__).resolve().parent
DUMP_GZ = HERE / "sources" / "paper-db-dump.sql.gz"
DUMP_SQL = HERE / "sources" / "paper-db-dump.sql"
TWEAKS_MD = HERE.parent / "TWEAKS.md"
VERSION = "v0.21-2026-12-17"
HARVEST = "AM"

# Previous harvest cutoffs (for true OOS on earlier tweaks).
PREV_PM_MAX_CHECK_TS = datetime.fromisoformat("2026-12-13T21:45:04+00:00").timestamp()
V017_AM_MAX_CHECK_TS = datetime.fromisoformat(
    "2026-12-13T09:17:19.585275+00:00"
).timestamp()
V018_AM_MAX_CHECK_TS = datetime.fromisoformat(
    "2026-12-14T09:39:18.571074+00:00"
).timestamp()
# v0.18 PM max check — keep for cohort labels / prior-slice notes.
V018_PM_MAX_CHECK_TS = datetime.fromisoformat(
    "2026-12-14T21:42:10.194141+00:00"
).timestamp()
# v0.19 AM max check — keep for JOURNAL continuity / prior-slice notes.
V019_AM_MAX_CHECK_TS = datetime.fromisoformat(
    "2026-12-15T09:43:59.027033+00:00"
).timestamp()
# v0.19 PM max check — keep for cohort labels / prior-slice notes.
V019_PM_MAX_CHECK_TS = datetime.fromisoformat(
    "2026-12-15T21:40:51.301118+00:00"
).timestamp()
# v0.20 AM max check — keep for cohort labels / prior-slice notes.
V020_AM_MAX_CHECK_TS = datetime.fromisoformat(
    "2026-12-16T09:35:44.225610+00:00"
).timestamp()
# v0.20 PM max check — holdout cut for everything invented through that harvest.
V020_PM_MAX_CHECK_TS = datetime.fromisoformat(
    "2026-12-16T21:43:17.513350+00:00"
).timestamp()
# Median pool_quote_usd of the 111 v0.18 AM GO rows (all had the field).
AM_GO_POOL_QUOTE_USD_MEDIAN = 1710.0
FROZEN_AM_VARIANTS = HERE / "sources" / "variants-am.csv"
FROZEN_AM_OOS = HERE / "sources" / "variants_oos-am.csv"
FROZEN_PM_VARIANTS = HERE / "sources" / "variants-pm.csv"
FROZEN_PM_OOS = HERE / "sources" / "variants_oos-pm.csv"
FROZEN_V019_AM_VARIANTS = HERE / "sources" / "variants-v019-am.csv"
FROZEN_V019_AM_OOS = HERE / "sources" / "variants_oos-v019-am.csv"
FROZEN_V019_PM_VARIANTS = HERE / "sources" / "variants-v019-pm.csv"
FROZEN_V019_PM_OOS = HERE / "sources" / "variants_oos-v019-pm.csv"
FROZEN_V020_AM_VARIANTS = HERE / "sources" / "variants-v020-am.csv"
FROZEN_V020_AM_OOS = HERE / "sources" / "variants_oos-v020-am.csv"
FROZEN_V020_PM_VARIANTS = HERE / "sources" / "variants-v020-pm.csv"
FROZEN_V020_PM_OOS = HERE / "sources" / "variants_oos-v020-pm.csv"

HORIZONS = (1, 6, 24, 72)
GATE_ORDER = [
    "1_authority",
    "2_sell_sim",
    "3_liquidity",
    "4_holders",
    "5_creator",
    "6_chase_impact",
    "7_freshness",
]

BASE_LIMITS = {
    "sell_sim_max_loss_pct": 10.0,
    "max_order_pct_of_pool": 2.0,
    "holders_top10_pct": 30.0,
    "max_chase_pct": 15.0,
    "max_impact_pct": 3.0,
}

# Historical AM in-sample 1h medians (v0.17 AM / TWEAKS.md).
AM_VARIANT_1H = {
    "baseline_live_limits": {"n_1h": 25, "median_pct_1h": -22.9},
    "ignore_gate_1_authority": {"n_1h": 25, "median_pct_1h": -22.9},
    "ignore_gate_2_sell_sim": {"n_1h": 27, "median_pct_1h": -24.6},
    "ignore_gate_3_liquidity": {"n_1h": 113, "median_pct_1h": -4.3},
    "ignore_gate_4_holders": {"n_1h": 37, "median_pct_1h": -24.6},
    "ignore_gate_5_creator": {"n_1h": 25, "median_pct_1h": -22.9},
    "ignore_gate_6_chase_impact": {"n_1h": 29, "median_pct_1h": -24.6},
    "ignore_gate_7_freshness": {"n_1h": 25, "median_pct_1h": -22.9},
    "sell_sim_max_loss_5": {"n_1h": 24, "median_pct_1h": -22.7},
    "sell_sim_max_loss_10": {"n_1h": 25, "median_pct_1h": -22.9},
    "sell_sim_max_loss_15": {"n_1h": 25, "median_pct_1h": -22.9},
    "sell_sim_max_loss_20": {"n_1h": 25, "median_pct_1h": -22.9},
    "max_order_pct_1": {"n_1h": 18, "median_pct_1h": -45.9},
    "max_order_pct_2": {"n_1h": 25, "median_pct_1h": -22.9},
    "max_order_pct_3": {"n_1h": 30, "median_pct_1h": -20.8},
    "max_order_pct_5": {"n_1h": 38, "median_pct_1h": -16.4},
    "holders_top10_20": {"n_1h": 7, "median_pct_1h": -20.3},
    "holders_top10_30": {"n_1h": 25, "median_pct_1h": -22.9},
    "holders_top10_40": {"n_1h": 34, "median_pct_1h": -31.2},
    "holders_top10_50": {"n_1h": 34, "median_pct_1h": -31.2},
    "max_impact_pct_1": {"n_1h": 13, "median_pct_1h": -17.9},
    "max_impact_pct_3": {"n_1h": 25, "median_pct_1h": -22.9},
    "max_impact_pct_5": {"n_1h": 27, "median_pct_1h": -22.9},
    "max_impact_pct_8": {"n_1h": 28, "median_pct_1h": -23.8},
    "max_chase_pct_5": {"n_1h": 25, "median_pct_1h": -22.9},
    "max_chase_pct_10": {"n_1h": 25, "median_pct_1h": -22.9},
    "max_chase_pct_15": {"n_1h": 25, "median_pct_1h": -22.9},
    "max_chase_pct_25": {"n_1h": 25, "median_pct_1h": -22.9},
}

# v0.17 PM full-sample 1h (from TWEAKS.md) for ledger continuity.
PM_VARIANT_1H = {
    "baseline_live_limits": {"n_1h": 59, "median_pct_1h": -37.5},
    "ignore_gate_1_authority": {"n_1h": 59, "median_pct_1h": -37.5},
    "ignore_gate_2_sell_sim": {"n_1h": 82, "median_pct_1h": -54.5},
    "ignore_gate_3_liquidity": {"n_1h": 310, "median_pct_1h": -4.2},
    "ignore_gate_4_holders": {"n_1h": 78, "median_pct_1h": -40.1},
    "ignore_gate_5_creator": {"n_1h": 59, "median_pct_1h": -37.5},
    "ignore_gate_6_chase_impact": {"n_1h": 76, "median_pct_1h": -41.1},
    "ignore_gate_7_freshness": {"n_1h": 59, "median_pct_1h": -37.5},
    "sell_sim_max_loss_5": {"n_1h": 58, "median_pct_1h": -36.4},
    "sell_sim_max_loss_10": {"n_1h": 59, "median_pct_1h": -37.5},
    "sell_sim_max_loss_15": {"n_1h": 62, "median_pct_1h": -36.4},
    "sell_sim_max_loss_20": {"n_1h": 62, "median_pct_1h": -36.4},
    "max_order_pct_1": {"n_1h": 46, "median_pct_1h": -45.9},
    "max_order_pct_2": {"n_1h": 59, "median_pct_1h": -37.5},
    "max_order_pct_3": {"n_1h": 72, "median_pct_1h": -24.1},
    "max_order_pct_5": {"n_1h": 87, "median_pct_1h": -20.3},
    "holders_top10_20": {"n_1h": 17, "median_pct_1h": -24.6},
    "holders_top10_30": {"n_1h": 59, "median_pct_1h": -37.5},
    "holders_top10_40": {"n_1h": 72, "median_pct_1h": -40.1},
    "holders_top10_50": {"n_1h": 74, "median_pct_1h": -40.1},
    "max_impact_pct_1": {"n_1h": 28, "median_pct_1h": -38.3},
    "max_impact_pct_3": {"n_1h": 59, "median_pct_1h": -37.5},
    "max_impact_pct_5": {"n_1h": 63, "median_pct_1h": -37.4},
    "max_impact_pct_8": {"n_1h": 64, "median_pct_1h": -37.5},
    "max_chase_pct_5": {"n_1h": 57, "median_pct_1h": -37.5},
    "max_chase_pct_10": {"n_1h": 57, "median_pct_1h": -37.5},
    "max_chase_pct_15": {"n_1h": 59, "median_pct_1h": -37.5},
    "max_chase_pct_25": {"n_1h": 59, "median_pct_1h": -37.5},
    "max_order_pct_5_impact_1": {"n_1h": 56, "median_pct_1h": -13.7},
    "max_order_pct_5_holders_20": {"n_1h": 45, "median_pct_1h": -10.6},
    "max_order_pct_3_impact_1": {"n_1h": 41, "median_pct_1h": -19.3},
    "sell_sim_5_order_5": {"n_1h": 86, "median_pct_1h": -20.2},
    "tight_order1_impact1_holders20": {"n_1h": 2, "median_pct_1h": -73.9},
    "dexscreener_source_only": {"n_1h": 51, "median_pct_1h": -30.2},
    "size_half_0.025": {"n_1h": 59, "median_pct_1h": -37.5},
    "exit_always_1h": {"n_1h": 59, "median_pct_1h": -37.5},
    "exit_always_6h": {"n_1h": 60, "median_pct_1h": -51.5},
    "exit_prefer_longest_1h6h": {"n_1h": 60, "median_pct_1h": -51.5},
    "exit_tp20_sl40_else_6h": {"n_1h": 59, "median_pct_1h": -45.8},
    "exit_sl50_else_6h": {"n_1h": 59, "median_pct_1h": -51.7},
    "exit_tp10_else_6h": {"n_1h": 59, "median_pct_1h": -51.7},
    "exit_dead_1h_as_m100": {"n_1h": 60, "median_pct_1h": -38.4},
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_db(dump: Path) -> sqlite3.Connection:
    tmp = tempfile.NamedTemporaryFile(prefix="paper_v021_", suffix=".db", delete=False)
    tmp.close()
    con = sqlite3.connect(tmp.name)
    con.row_factory = sqlite3.Row
    if dump.suffix == ".gz":
        sql = gzip.open(dump, "rt", encoding="utf-8").read()
    else:
        sql = dump.read_text(encoding="utf-8")
    con.executescript(sql)
    return con


def pct(n: int, d: int) -> float | None:
    if d == 0:
        return None
    return round(100.0 * n / d, 1)


def safe_stats(values: list[float]) -> dict[str, Any]:
    if not values:
        return {
            "n": 0,
            "win_rate_pct": None,
            "median_pct": None,
            "mean_pct": None,
            "worst_pct": None,
            "best_pct": None,
            "total_pnl_sol": None,
        }
    wins = sum(1 for v in values if v > 0)
    return {
        "n": len(values),
        "win_rate_pct": round(100.0 * wins / len(values), 1),
        "median_pct": round(statistics.median(values), 1),
        "mean_pct": round(statistics.mean(values), 1),
        "worst_pct": round(min(values), 1),
        "best_pct": round(max(values), 1),
        "total_pnl_sol": None,
    }


def stats_with_pnl(rets: list[float], pnls: list[float]) -> dict[str, Any]:
    out = safe_stats(rets)
    out["total_pnl_sol"] = round(sum(pnls), 6) if pnls else None
    return out


@dataclass
class Check:
    mint: str
    ts: float
    go: int
    failed_gate: str | None
    reason: str | None
    category: str
    size_sol: float | None
    entry_price_sol: float | None
    gates: list[dict[str, Any]]


def parse_checks(con: sqlite3.Connection) -> list[Check]:
    rows = []
    for r in con.execute("SELECT * FROM checks"):
        rows.append(
            Check(
                mint=r["mint"],
                ts=float(r["ts"]),
                go=int(r["go"]),
                failed_gate=r["failed_gate"],
                reason=r["reason"],
                category=r["category"],
                size_sol=r["size_sol"],
                entry_price_sol=r["entry_price_sol"],
                gates=json.loads(r["gates_json"]),
            )
        )
    return rows


def outcome_map(con: sqlite3.Connection) -> dict[str, dict[int, dict[str, Any]]]:
    out: dict[str, dict[int, dict[str, Any]]] = defaultdict(dict)
    for r in con.execute("SELECT * FROM outcomes"):
        out[r["mint"]][int(r["horizon_h"])] = {
            "status": r["status"],
            "value_sol": r["value_sol"],
            "ts": r["ts"],
            "err": r["err"],
            "attempts": r["attempts"],
        }
    return out


def ret_pnl(
    check: Check, o: dict[str, Any], *, dead_as_m100: bool
) -> tuple[float | None, float | None, str]:
    st = o["status"]
    if st == "pending":
        return None, None, "pending"
    if st == "no_position":
        return None, None, "no_position"
    if st == "dead":
        if dead_as_m100:
            size = check.size_sol or 0.0
            return -100.0, -size, "dead_as_m100"
        return None, None, "dead_excluded"
    if st != "ok":
        return None, None, st
    size = check.size_sol
    val = o["value_sol"]
    if size is None or size <= 0 or val is None:
        return None, None, "missing_size_or_value"
    pnl = float(val) - float(size)
    ret = 100.0 * pnl / float(size)
    return ret, pnl, "ok"


def gate_entry(check: Check, name: str) -> dict[str, Any] | None:
    for g in check.gates:
        if g.get("gate") == name:
            return g
    return None


def hard_fail_reason(gate_name: str, entry: dict[str, Any]) -> bool:
    reason = (entry.get("reason") or "").lower()
    data = entry.get("data") or {}
    if gate_name.startswith("1_authority"):
        return True
    if gate_name.startswith("2_sell_sim"):
        if "no_routes" in reason or "token_not_tradable" in reason or "error:" in reason:
            return True
        return "round_trip_loss_pct" not in data
    if gate_name.startswith("3_liquidity"):
        if "order_pct_of_pool" in data and "order is" in reason and "cap" in reason:
            return False
        return True
    if gate_name.startswith("4_holders"):
        return "real_top10_pct" not in data
    if gate_name.startswith("6_chase_impact"):
        return not (("chase_pct" in data) or ("impact_pct" in data))
    if gate_name.startswith("5_creator") or gate_name.startswith("7_freshness"):
        return True
    return True


def _numeric_gate_fails(base: str, data: dict[str, Any], limits: dict[str, float]) -> bool:
    if base == "2_sell_sim" and "round_trip_loss_pct" in data:
        return float(data["round_trip_loss_pct"]) > limits["sell_sim_max_loss_pct"]
    if base == "3_liquidity" and "order_pct_of_pool" in data:
        return float(data["order_pct_of_pool"]) > limits["max_order_pct_of_pool"]
    if base == "4_holders" and "real_top10_pct" in data:
        return float(data["real_top10_pct"]) >= limits["holders_top10_pct"]
    if base == "6_chase_impact":
        chase = data.get("chase_pct")
        impact = data.get("impact_pct")
        if chase is not None and float(chase) > limits["max_chase_pct"]:
            return True
        if impact is not None and float(impact) > limits["max_impact_pct"]:
            return True
    return False


def passes_under_limits(check: Check, limits: dict[str, float], ignore_gates: set[str]) -> bool:
    failed = check.failed_gate
    if check.category == "infra":
        return False

    if check.go == 1:
        for g in check.gates:
            name = g.get("gate") or ""
            if name.endswith("_recheck"):
                continue
            base = name
            if base in ignore_gates:
                continue
            data = g.get("data") or {}
            if _numeric_gate_fails(base, data, limits):
                return False
        return True

    if check.category != "reject" or not failed:
        return False
    base_failed = failed.replace("_recheck", "")
    if base_failed in ignore_gates:
        return True
    entry = gate_entry(check, failed) or gate_entry(check, base_failed)
    if entry is None:
        return False
    if hard_fail_reason(base_failed, entry):
        return False
    data = entry.get("data") or {}
    return not _numeric_gate_fails(base_failed, data, limits)


def liquidity_subreason(check: Check) -> str | None:
    """Classify liquidity reject reason for H1 / near-miss tweaks."""
    if not check.failed_gate or not check.failed_gate.startswith("3_liquidity"):
        return None
    reason = (check.reason or "").lower()
    entry = gate_entry(check, check.failed_gate) or gate_entry(check, "3_liquidity")
    data = (entry or {}).get("data") or {}
    if "order_pct_of_pool" in data and "order is" in reason and "cap" in reason:
        return "order_pct_cap"
    if "burn" in reason or "lock" in reason or "lp" in reason:
        return "lp_lock"
    if (
        "pair" in reason
        or "side" in reason
        or "market" in reason
        or "pool" in reason
        or "unclear" in reason
    ):
        return "pool_pair"
    return "other"


def order_pct_of_pool(check: Check) -> float | None:
    for name in (check.failed_gate, "3_liquidity", "3_liquidity_recheck"):
        if not name:
            continue
        entry = gate_entry(check, name)
        if entry and "order_pct_of_pool" in (entry.get("data") or {}):
            return float(entry["data"]["order_pct_of_pool"])
    for g in check.gates:
        data = g.get("data") or {}
        if "order_pct_of_pool" in data:
            return float(data["order_pct_of_pool"])
    return None


def pool_quote_usd(check: Check) -> float | None:
    for g in check.gates:
        data = g.get("data") or {}
        if "pool_quote_usd" in data:
            return float(data["pool_quote_usd"])
    return None


def chase_pct(check: Check) -> float | None:
    for g in check.gates:
        if (g.get("gate") or "").startswith("6_chase"):
            data = g.get("data") or {}
            if "chase_pct" in data:
                return float(data["chase_pct"])
    return None


def impact_pct(check: Check) -> float | None:
    for g in check.gates:
        if (g.get("gate") or "").startswith("6_chase"):
            data = g.get("data") or {}
            if "impact_pct" in data:
                return float(data["impact_pct"])
    return None


def holders_top10_pct(check: Check) -> float | None:
    for name in (check.failed_gate, "4_holders", "4_holders_recheck"):
        if not name:
            continue
        entry = gate_entry(check, name)
        if entry and "real_top10_pct" in (entry.get("data") or {}):
            return float(entry["data"]["real_top10_pct"])
    for g in check.gates:
        data = g.get("data") or {}
        if "real_top10_pct" in data:
            return float(data["real_top10_pct"])
    return None


def collect_cell(
    checks: list[Check],
    om: dict[str, dict[int, dict[str, Any]]],
    horizon: int,
    *,
    dead_as_m100: bool,
    pnl_notional_sol: float | None = None,
) -> dict[str, Any]:
    rets: list[float] = []
    pnls: list[float] = []
    handling = Counter()
    for c in checks:
        o = om.get(c.mint, {}).get(horizon)
        if o is None:
            handling["missing_row"] += 1
            continue
        ret, pnl, tag = ret_pnl(c, o, dead_as_m100=dead_as_m100)
        handling[tag] += 1
        if ret is not None and pnl is not None and tag in ("ok", "dead_as_m100"):
            rets.append(ret)
            if pnl_notional_sol is not None:
                pnls.append(ret / 100.0 * pnl_notional_sol)
            else:
                pnls.append(pnl)
    out = stats_with_pnl(rets, pnls)
    out["handling"] = dict(handling)
    out["dead_count"] = handling.get("dead_excluded", 0) + handling.get("dead_as_m100", 0)
    out["pending_count"] = handling.get("pending", 0)
    out["no_position_count"] = handling.get("no_position", 0)
    if pnl_notional_sol is not None:
        out["pnl_notional_sol"] = pnl_notional_sol
    return out


def longest_elapsed_metrics(
    checks: list[Check],
    om: dict[str, dict[int, dict[str, Any]]],
    *,
    horizons: tuple[int, ...] = HORIZONS,
    pnl_notional_sol: float | None = None,
) -> dict[str, Any]:
    rets: list[float] = []
    pnls: list[float] = []
    horizons_used: Counter[int] = Counter()
    for c in checks:
        chosen = None
        for h in horizons:
            o = om.get(c.mint, {}).get(h)
            if not o:
                continue
            ret, pnl, tag = ret_pnl(c, o, dead_as_m100=False)
            if tag == "ok" and ret is not None and pnl is not None:
                chosen = (h, ret, pnl)
        if chosen:
            h, ret, pnl = chosen
            horizons_used[h] += 1
            rets.append(ret)
            if pnl_notional_sol is not None:
                pnls.append(ret / 100.0 * pnl_notional_sol)
            else:
                pnls.append(pnl)
    out = stats_with_pnl(rets, pnls)
    out["horizons_used"] = {str(k): v for k, v in sorted(horizons_used.items())}
    return out


def apply_exit_rule(
    checks: list[Check],
    om: dict[str, dict[int, dict[str, Any]]],
    rule: str,
    *,
    pnl_notional_sol: float = 0.05,
) -> dict[str, Any]:
    rets: list[float] = []
    pnls: list[float] = []
    exits: Counter[str] = Counter()

    for c in checks:
        o1 = om.get(c.mint, {}).get(1)
        o6 = om.get(c.mint, {}).get(6)
        o24 = om.get(c.mint, {}).get(24)
        r1 = ret_pnl(c, o1, dead_as_m100=False) if o1 else (None, None, "missing")
        r6 = ret_pnl(c, o6, dead_as_m100=False) if o6 else (None, None, "missing")
        r24 = ret_pnl(c, o24, dead_as_m100=False) if o24 else (None, None, "missing")

        chosen_ret = None
        exit_tag = None

        if rule == "always_exit_1h":
            if r1[2] == "ok":
                chosen_ret = r1[0]
                exit_tag = "1h"
        elif rule == "always_exit_6h":
            if r6[2] == "ok":
                chosen_ret = r6[0]
                exit_tag = "6h"
            elif r1[2] == "ok":
                chosen_ret = r1[0]
                exit_tag = "1h_fallback"
        elif rule == "prefer_longest_1h6h":
            if r6[2] == "ok":
                chosen_ret = r6[0]
                exit_tag = "6h"
            elif r1[2] == "ok":
                chosen_ret = r1[0]
                exit_tag = "1h"
        elif rule == "prefer_longest_1h6h24h":
            if r24[2] == "ok":
                chosen_ret = r24[0]
                exit_tag = "24h"
            elif r6[2] == "ok":
                chosen_ret = r6[0]
                exit_tag = "6h"
            elif r1[2] == "ok":
                chosen_ret = r1[0]
                exit_tag = "1h"
        elif rule == "tp20_sl40_else_6h":
            if r1[2] != "ok":
                exit_tag = "no_1h"
            elif r1[0] is not None and r1[0] >= 20.0:
                chosen_ret = r1[0]
                exit_tag = "tp20_1h"
            elif r1[0] is not None and r1[0] <= -40.0:
                chosen_ret = r1[0]
                exit_tag = "sl40_1h"
            elif r6[2] == "ok":
                chosen_ret = r6[0]
                exit_tag = "hold_6h"
            else:
                chosen_ret = r1[0]
                exit_tag = "1h_no_6h"
        elif rule == "sl50_else_6h":
            if r1[2] != "ok":
                exit_tag = "no_1h"
            elif r1[0] is not None and r1[0] <= -50.0:
                chosen_ret = r1[0]
                exit_tag = "sl50_1h"
            elif r6[2] == "ok":
                chosen_ret = r6[0]
                exit_tag = "hold_6h"
            else:
                chosen_ret = r1[0]
                exit_tag = "1h_no_6h"
        elif rule == "sl30_else_6h":
            # Tighter stop than sl40/sl50 families: take 1h when <= -30%, else hold to 6h.
            if r1[2] != "ok":
                exit_tag = "no_1h"
            elif r1[0] is not None and r1[0] <= -30.0:
                chosen_ret = r1[0]
                exit_tag = "sl30_1h"
            elif r6[2] == "ok":
                chosen_ret = r6[0]
                exit_tag = "hold_6h"
            else:
                chosen_ret = r1[0]
                exit_tag = "1h_no_6h"
        elif rule == "tp10_else_6h":
            if r1[2] != "ok":
                exit_tag = "no_1h"
            elif r1[0] is not None and r1[0] >= 10.0:
                chosen_ret = r1[0]
                exit_tag = "tp10_1h"
            elif r6[2] == "ok":
                chosen_ret = r6[0]
                exit_tag = "hold_6h"
            else:
                chosen_ret = r1[0]
                exit_tag = "1h_no_6h"
        elif rule == "dead_1h_as_m100_else_1h":
            if o1 and o1["status"] == "dead":
                chosen_ret = -100.0
                exit_tag = "dead_m100"
            elif r1[2] == "ok":
                chosen_ret = r1[0]
                exit_tag = "1h"
        elif rule == "sl50_else_24h":
            # Pre-specified at PM from the AM exit family + first 24h quotes:
            # take the 1h mark when it is already <= -50%, otherwise hold to 24h.
            if r1[2] != "ok":
                exit_tag = "no_1h"
            elif r1[0] is not None and r1[0] <= -50.0:
                chosen_ret = r1[0]
                exit_tag = "sl50_1h"
            elif r24[2] == "ok":
                chosen_ret = r24[0]
                exit_tag = "hold_24h"
            elif r6[2] == "ok":
                chosen_ret = r6[0]
                exit_tag = "hold_6h_no_24h"
            else:
                chosen_ret = r1[0]
                exit_tag = "1h_no_later"
        elif rule == "sl40_else_24h":
            # Tighter stop than sl50_else_24h: take 1h when <= -40%, else hold to 24h.
            if r1[2] != "ok":
                exit_tag = "no_1h"
            elif r1[0] is not None and r1[0] <= -40.0:
                chosen_ret = r1[0]
                exit_tag = "sl40_1h"
            elif r24[2] == "ok":
                chosen_ret = r24[0]
                exit_tag = "hold_24h"
            elif r6[2] == "ok":
                chosen_ret = r6[0]
                exit_tag = "hold_6h_no_24h"
            else:
                chosen_ret = r1[0]
                exit_tag = "1h_no_later"
        elif rule == "always_exit_24h":
            if r24[2] == "ok":
                chosen_ret = r24[0]
                exit_tag = "24h"
            elif r6[2] == "ok":
                chosen_ret = r6[0]
                exit_tag = "6h_fallback"
            elif r1[2] == "ok":
                chosen_ret = r1[0]
                exit_tag = "1h_fallback"
        elif rule == "always_exit_72h":
            o72 = om.get(c.mint, {}).get(72)
            r72 = (
                ret_pnl(c, o72, dead_as_m100=False) if o72 else (None, None, "missing")
            )
            if r72[2] == "ok":
                chosen_ret = r72[0]
                exit_tag = "72h"
            elif r24[2] == "ok":
                chosen_ret = r24[0]
                exit_tag = "24h_fallback"
            elif r6[2] == "ok":
                chosen_ret = r6[0]
                exit_tag = "6h_fallback"
            elif r1[2] == "ok":
                chosen_ret = r1[0]
                exit_tag = "1h_fallback"
        elif rule == "prefer_longest_1h6h24h72h":
            o72 = om.get(c.mint, {}).get(72)
            r72 = (
                ret_pnl(c, o72, dead_as_m100=False) if o72 else (None, None, "missing")
            )
            if r72[2] == "ok":
                chosen_ret = r72[0]
                exit_tag = "72h"
            elif r24[2] == "ok":
                chosen_ret = r24[0]
                exit_tag = "24h"
            elif r6[2] == "ok":
                chosen_ret = r6[0]
                exit_tag = "6h"
            elif r1[2] == "ok":
                chosen_ret = r1[0]
                exit_tag = "1h"
        elif rule == "sl50_else_72h":
            o72 = om.get(c.mint, {}).get(72)
            r72 = (
                ret_pnl(c, o72, dead_as_m100=False) if o72 else (None, None, "missing")
            )
            if r1[2] != "ok":
                exit_tag = "no_1h"
            elif r1[0] is not None and r1[0] <= -50.0:
                chosen_ret = r1[0]
                exit_tag = "sl50_1h"
            elif r72[2] == "ok":
                chosen_ret = r72[0]
                exit_tag = "hold_72h"
            elif r24[2] == "ok":
                chosen_ret = r24[0]
                exit_tag = "hold_24h_no_72h"
            elif r6[2] == "ok":
                chosen_ret = r6[0]
                exit_tag = "hold_6h_no_later"
            else:
                chosen_ret = r1[0]
                exit_tag = "1h_no_later"
        elif rule == "sl40_else_72h":
            o72 = om.get(c.mint, {}).get(72)
            r72 = (
                ret_pnl(c, o72, dead_as_m100=False) if o72 else (None, None, "missing")
            )
            if r1[2] != "ok":
                exit_tag = "no_1h"
            elif r1[0] is not None and r1[0] <= -40.0:
                chosen_ret = r1[0]
                exit_tag = "sl40_1h"
            elif r72[2] == "ok":
                chosen_ret = r72[0]
                exit_tag = "hold_72h"
            elif r24[2] == "ok":
                chosen_ret = r24[0]
                exit_tag = "hold_24h_no_72h"
            elif r6[2] == "ok":
                chosen_ret = r6[0]
                exit_tag = "hold_6h_no_later"
            else:
                chosen_ret = r1[0]
                exit_tag = "1h_no_later"
        elif rule == "tp10_sl40_else_72h":
            # Take +10% at 1h if hit, else −40% stop, else hold to 72h.
            o72 = om.get(c.mint, {}).get(72)
            r72 = (
                ret_pnl(c, o72, dead_as_m100=False) if o72 else (None, None, "missing")
            )
            if r1[2] != "ok":
                exit_tag = "no_1h"
            elif r1[0] is not None and r1[0] >= 10.0:
                chosen_ret = r1[0]
                exit_tag = "tp10_1h"
            elif r1[0] is not None and r1[0] <= -40.0:
                chosen_ret = r1[0]
                exit_tag = "sl40_1h"
            elif r72[2] == "ok":
                chosen_ret = r72[0]
                exit_tag = "hold_72h"
            elif r24[2] == "ok":
                chosen_ret = r24[0]
                exit_tag = "hold_24h_no_72h"
            elif r6[2] == "ok":
                chosen_ret = r6[0]
                exit_tag = "hold_6h_no_later"
            else:
                chosen_ret = r1[0]
                exit_tag = "1h_no_later"
        else:
            raise ValueError(f"unknown exit rule: {rule}")

        if exit_tag:
            exits[exit_tag] += 1
        if chosen_ret is not None:
            rets.append(chosen_ret)
            pnls.append(chosen_ret / 100.0 * pnl_notional_sol)

    out = stats_with_pnl(rets, pnls)
    out["exit_tags"] = dict(exits)
    out["pnl_notional_sol"] = pnl_notional_sol
    out["rule"] = rule
    return out


def comparison_row(
    name: str,
    n_go: int,
    m1: dict[str, Any],
    m6: dict[str, Any],
    base_1h: dict[str, Any],
    partial: int,
) -> dict[str, Any]:
    return {
        "name": name,
        "n_go": n_go,
        "n_1h": m1["n"],
        "median_pct_1h": m1["median_pct"],
        "mean_pct_1h": m1["mean_pct"],
        "win_rate_pct_1h": m1["win_rate_pct"],
        "total_pnl_sol_1h": m1["total_pnl_sol"],
        "delta_median_vs_baseline_1h": (
            None
            if m1["median_pct"] is None or base_1h["median_pct"] is None
            else round(m1["median_pct"] - base_1h["median_pct"], 1)
        ),
        "delta_pnl_vs_baseline_1h": (
            None
            if m1["total_pnl_sol"] is None or base_1h["total_pnl_sol"] is None
            else round(m1["total_pnl_sol"] - base_1h["total_pnl_sol"], 6)
        ),
        "n_6h": m6["n"],
        "median_pct_6h": m6["median_pct"],
        "total_pnl_sol_6h": m6["total_pnl_sol"],
        "partial_promotions": partial,
    }


def _num(v: Any) -> float | None:
    if v is None or v == "":
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _load_variant_csv(path: Path) -> dict[str, dict[str, str]]:
    if not path.exists():
        return {}
    with path.open(newline="") as f:
        return {r["name"]: r for r in csv.DictReader(f)}


def write_tweaks_md(
    full_rows: list[dict[str, Any]],
    oos_rows: list[dict[str, Any]],
    *,
    n_prior_trials: int,
    n_new_trials: int,
    cumulative_trials: int,
    new_names: set[str],
    new_pm_names: set[str],
    new_v019_names: set[str],
    new_v019_pm_names: set[str],
    new_v020_names: set[str],
    new_v020_pm_names: set[str],
    new_v021_names: set[str],
    oos_base_med: float | None,
    v019_rationales: dict[str, tuple[str, str, str]],
    v019_pm_rationales: dict[str, tuple[str, str, str]],
    v020_rationales: dict[str, tuple[str, str, str]],
    v020_pm_rationales: dict[str, tuple[str, str, str]],
    v021_rationales: dict[str, tuple[str, str, str]],
) -> None:
    """Rebuild TWEAKS.md: freeze through v0.20 PM; live = v0.21 AM + post-PM OOS."""
    oos_by = {r["name"]: r for r in oos_rows}
    full_by = {r["name"]: r for r in full_rows}
    hist_am = _load_variant_csv(FROZEN_AM_VARIANTS)
    hist_am_oos = _load_variant_csv(FROZEN_AM_OOS)
    hist_pm = _load_variant_csv(FROZEN_PM_VARIANTS)
    hist_pm_oos = _load_variant_csv(FROZEN_PM_OOS)
    hist_v019 = _load_variant_csv(FROZEN_V019_AM_VARIANTS)
    hist_v019_oos = _load_variant_csv(FROZEN_V019_AM_OOS)
    hist_v019_pm = _load_variant_csv(FROZEN_V019_PM_VARIANTS)
    hist_v019_pm_oos = _load_variant_csv(FROZEN_V019_PM_OOS)
    hist_v020 = _load_variant_csv(FROZEN_V020_AM_VARIANTS)
    hist_v020_oos = _load_variant_csv(FROZEN_V020_AM_OOS)
    hist_v020_pm = _load_variant_csv(FROZEN_V020_PM_VARIANTS)
    hist_v020_pm_oos = _load_variant_csv(FROZEN_V020_PM_OOS)

    lines: list[str] = []
    lines.append("# Gate / strategy tweak ledger (grok-preflight paper)")
    lines.append("")
    lines.append("*Research ledger, not advice. Nothing here places orders.*")
    lines.append("")
    lines.append(
        "Every threshold / ignore-gate / exit / sizing idea tried against recorded "
        "`gates_json` + Jupiter outcome quotes. **Cumulative distinct trials: "
        f"{cumulative_trials}** ({n_prior_trials} prior through v0.20 PM, "
        f"+ {n_new_trials} new in v0.21 AM). Re-measuring an earlier tweak on newer "
        "data is an out-of-sample check, not a new trial. "
        "v0.18 AM, v0.18 PM, v0.19 AM, v0.19 PM, v0.20 AM, and v0.20 PM ledger "
        "columns are **frozen** (`sources/variants-am.csv`, `variants_oos-am.csv`, "
        "`variants-pm.csv`, `variants_oos-pm.csv`, `variants-v019-am.csv`, "
        "`variants_oos-v019-am.csv`, `variants-v019-pm.csv`, "
        "`variants_oos-v019-pm.csv`, `variants-v020-am.csv`, "
        "`variants_oos-v020-am.csv`, `variants-v020-pm.csv`, "
        "`variants_oos-v020-pm.csv`)."
    )
    lines.append("")
    lines.append("## Multiple-testing caveat")
    lines.append("")
    noise = round((2 * math.log(max(cumulative_trials, 2))) ** 0.5, 2)
    lines.append(
        f"With **I = {cumulative_trials}** trials on overlapping paper samples, the "
        f"expected max Sharpe under pure noise is roughly √(2 log I) (≈ {noise} "
        "in Sharpe-like units). López de Prado notes ~20 iterations can manufacture a "
        "false edge at conventional significance. **No tweak is promoted** unless it "
        "beats baseline on a pre-registered later window; even then confidence stays low "
        "while n is tens–low hundreds of GO positions, fees/slippage are incomplete, and "
        "memecoin Jupiter quotes are unreliable."
    )
    lines.append("")
    lines.append("## How to read columns")
    lines.append("")
    lines.append("| Column | Meaning |")
    lines.append("|---|---|")
    lines.append("| AM 1h | In-sample on v0.17 AM dump (max check 09:17 UTC 13 Dec) |")
    lines.append("| PM 1h | Full v0.17 PM dump (~21:45 UTC 13 Dec) |")
    lines.append("| v0.18 AM 1h | Full AM dump through 09:39 UTC 14 Dec (frozen) |")
    lines.append(
        "| OOS post-PM 1h | Checks after v0.17 PM max, scored at the v0.18 AM harvest (frozen) |"
    )
    lines.append("| v0.18 PM 1h | Full evening dump through ~21:42 UTC 14 Dec (frozen) |")
    lines.append(
        "| OOS post-AM 1h | Checks after v0.18 AM max, scored at the v0.18 PM harvest (frozen) |"
    )
    lines.append(
        "| v0.19 AM 1h | Full morning dump through ~09:43 UTC 15 Dec (frozen) |"
    )
    lines.append(
        "| OOS post-v018-PM 1h | Checks after v0.18 PM max, scored at the v0.19 AM "
        "harvest (frozen) |"
    )
    lines.append(
        "| v0.19 PM 1h | Full evening dump through ~21:40 UTC 15 Dec (frozen) |"
    )
    lines.append(
        "| OOS post-v019-AM 1h | Checks after v0.19 AM max, scored at the v0.19 PM "
        "harvest (frozen) |"
    )
    lines.append(
        "| v0.20 AM 1h | Full morning dump through ~09:35 UTC 16 Dec (frozen) |"
    )
    lines.append(
        "| OOS post-v019-PM 1h | Checks after v0.19 PM max, scored at the v0.20 AM "
        "harvest (frozen) |"
    )
    lines.append(
        "| v0.20 PM 1h | Full evening dump through ~21:43 UTC 16 Dec (frozen) |"
    )
    lines.append(
        "| OOS post-v020-AM 1h | Checks after v0.20 AM max, scored at the v0.20 PM "
        "harvest (frozen) |"
    )
    lines.append(
        "| v0.21 AM 1h | Full morning dump through ~09:18 UTC 17 Dec |"
    )
    lines.append(
        "| OOS post-v020-PM 1h | Checks with `ts` **after** v0.20 PM max "
        "(2026-12-16T21:43:17.513350+00:00). True holdout for tweaks invented "
        "through the evening harvest, including the four v0.20 PM ideas. |"
    )
    lines.append(
        "| Held? | Δ median vs that window's baseline ≥ 0, and only if the variant "
        "was already better than baseline when it was invented. |"
    )
    lines.append("")
    lines.append("Primary cell: 1h `ok` only (pending/dead/no_position excluded from n).")
    lines.append("Variant PnL standardised to **0.05 SOL** notional (except sizing variants).")
    lines.append("24h / 72h cells are reported in `variants.csv` / RESULTS when n is large enough.")
    lines.append("")

    # --- Prior AM cohort ---
    lines.append("## Prior AM cohort (28 variants from v0.17 AM)")
    lines.append("")
    lines.append(
        "| variant | AM n | AM med% | AM Δmed | PM n | PM med% | "
        "v0.18 n | v0.18 med% | OOS n | OOS med% | OOS Δmed | held_oos_post_PM |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|")

    am_base = AM_VARIANT_1H["baseline_live_limits"]["median_pct_1h"]
    for name in AM_VARIANT_1H:
        am = AM_VARIANT_1H[name]
        pm = PM_VARIANT_1H.get(name, {})
        full = hist_am.get(name, {})
        oos = hist_am_oos.get(name, {})
        am_med = am.get("median_pct_1h")
        am_d = None if am_med is None else round(am_med - am_base, 1)
        oos_d = _num(oos.get("delta_median_vs_baseline_1h"))
        held = "—"
        if name == "baseline_live_limits":
            held = "—"
        elif am_d is not None and am_d > 0 and oos_d is not None:
            held = "yes" if oos_d >= 0 else "no"
        elif am_d is not None and am_d <= 0:
            held = "was_not_better_AM"
        lines.append(
            f"| `{name}` | {am.get('n_1h')} | {am_med} | {am_d} | "
            f"{pm.get('n_1h')} | {pm.get('median_pct_1h')} | "
            f"{full.get('n_1h')} | {full.get('median_pct_1h')} | "
            f"{oos.get('n_1h')} | {oos.get('median_pct_1h')} | "
            f"{oos.get('delta_median_vs_baseline_1h')} | {held} |"
        )

    # --- Prior PM ideas ---
    lines.append("")
    lines.append("## Prior PM ideas (14 from v0.17 PM) — first true OOS on post-PM window")
    lines.append("")
    lines.append(
        "These were invented with the PM dump visible. The OOS column here is the first "
        "**calendar holdout** after that invention (checks after 2026-12-13 21:45:04 UTC)."
    )
    lines.append("")
    lines.append(
        "| variant | PM n | PM med% | v0.18 n | v0.18 med% | "
        "OOS n | OOS med% | OOS Δmed | held_oos_post_PM |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|")

    pm_idea_names = [
        "max_order_pct_5_impact_1",
        "max_order_pct_5_holders_20",
        "max_order_pct_3_impact_1",
        "sell_sim_5_order_5",
        "tight_order1_impact1_holders20",
        "dexscreener_source_only",
        "size_half_0.025",
        "exit_always_1h",
        "exit_always_6h",
        "exit_prefer_longest_1h6h",
        "exit_tp20_sl40_else_6h",
        "exit_sl50_else_6h",
        "exit_tp10_else_6h",
        "exit_dead_1h_as_m100",
    ]
    pm_base = PM_VARIANT_1H["baseline_live_limits"]["median_pct_1h"]
    for name in pm_idea_names:
        pm = PM_VARIANT_1H.get(name, {})
        full = hist_am.get(name, {})
        oos = hist_am_oos.get(name, {})
        pm_med = pm.get("median_pct_1h")
        pm_d = None if pm_med is None else round(pm_med - pm_base, 1)
        oos_d = _num(oos.get("delta_median_vs_baseline_1h"))
        held = "n/a"
        if pm_d is not None and pm_d > 0 and oos_d is not None:
            held = "yes" if oos_d >= 0 else "no"
        elif pm_d is not None and pm_d <= 0:
            held = "was_not_better_PM"
        lines.append(
            f"| `{name}` | {pm.get('n_1h')} | {pm_med} | "
            f"{full.get('n_1h')} | {full.get('median_pct_1h')} | "
            f"{oos.get('n_1h')} | {oos.get('median_pct_1h')} | "
            f"{oos.get('delta_median_vs_baseline_1h')} | {held} |"
        )

    # --- New AM ideas (v0.18) frozen ---
    lines.append("")
    lines.append("## New AM ideas (first tried on v0.18 AM harvest) — frozen")
    lines.append("")
    lines.append(
        "Invented at AM time with the growing dump visible; the post-PM OOS split for "
        "these is a **same-morning cohort split**, not a discovery holdout. Frozen from "
        "`sources/variants-am.csv` / `variants_oos-am.csv`."
    )
    lines.append("")
    lines.append(
        "| variant | family | rationale / source | full n | full med% | "
        "full Δmed | OOS n | OOS med% | OOS Δmed | notes |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|---|")

    am_rationales = {
        "promote_order_near_miss_2_to_5": (
            "threshold_promote",
            "Promote liquidity rejects whose recorded order_pct_of_pool is in (2%, 5%] "
            "(INSIGHTS 2026-12-14: only 1 of 14 liquidity 2x-runners was a depth near-miss; "
            "still the cleanest numeric replay of the depth cap).",
            "Hard LP-lock / unpaired-pool fails stay out.",
        ),
        "max_order_pct_8": (
            "threshold",
            "Further loosen order cap beyond the AM/PM curiosity at 5% "
            "(source: extend max_order_pct_5 ladder).",
            "Counts as a new trial even though family continues an earlier lever.",
        ),
        "holders_top10_25": (
            "threshold",
            "Interpolate holders cap between live 30% and prior curiosity 20% "
            "(source: holders_top10_20 tiny-n OOS hold in v0.17).",
            "New grid point.",
        ),
        "pool_quote_usd_min_1000": (
            "depth_floor",
            "Keep recorded GOs only when pool_quote_usd ≥ 1000 "
            "(source: H1 capacity theme + INSIGHTS thin-pool runners).",
            "Selection filter on GO book; does not promote rejects.",
        ),
        "chase_nonpositive": (
            "chase_filter",
            "Keep recorded GOs only when chase_pct ≤ 0 at entry "
            "(source: H2 entry-lag / late-buyer mechanism; Gafarov).",
            "Uses recorded chase metric; ~85% of GOs already ≤ 0.",
        ),
        "dex_only_max_order_5": (
            "combo_source_threshold",
            "DexScreener-only GOs under max_order_pct=5 "
            "(source: combine PM dexscreener_source_only with AM OOS curiosity).",
            "New combo trial.",
        ),
        "max_order_5_holders_20_chase0": (
            "combo_threshold",
            "PM best combo + non-positive chase "
            "(source: max_order_pct_5_holders_20 + H2 lag filter).",
            "New combo; invented at AM.",
        ),
        "exit_prefer_longest_1h6h24h": (
            "exit",
            "Bot-style longest elapsed among 1h/6h/24h now that 24h quotes exist "
            "(source: first 24h ok rows in this dump).",
            "Exit mark only; same GO selection as baseline.",
        ),
    }
    for name in sorted(new_names):
        r = hist_am.get(name, {})
        oos = hist_am_oos.get(name, {})
        fam, rationale, note = am_rationales.get(name, ("other", "", ""))
        lines.append(
            f"| `{name}` | {fam} | {rationale} | {r.get('n_1h')} | {r.get('median_pct_1h')} | "
            f"{r.get('delta_median_vs_baseline_1h')} | {oos.get('n_1h')} | "
            f"{oos.get('median_pct_1h')} | {oos.get('delta_median_vs_baseline_1h')} | {note} |"
        )

    # --- Frozen v0.18 PM remeasure ---
    lines.append("")
    lines.append("## v0.18 PM remeasure and post-AM holdout (frozen; not new trials)")
    lines.append("")
    lines.append(
        "Full evening dump through 2026-12-14T21:42:10, and checks after "
        "2026-12-14T09:39:18. Frozen from `sources/variants-pm.csv` / "
        "`variants_oos-pm.csv`. Not recomputed on the v0.19 dump."
    )
    lines.append("")
    lines.append(
        "| variant | PM n | PM med% | PM Δmed | post-AM n | post-AM med% | "
        "post-AM Δmed | partial | held_post_AM |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|")

    def _held_post_am(name: str, prior_delta: float | None, oos_d: float | None) -> str:
        if name == "baseline_live_limits":
            return "—"
        if name in new_pm_names:
            return "first_look"
        if prior_delta is None or prior_delta <= 0:
            return "was_not_better_before"
        if oos_d is None:
            return "n/a"
        return "yes" if oos_d >= 0 else "no"

    prior_delta_by_name: dict[str, float | None] = {}
    for name, am in AM_VARIANT_1H.items():
        prior_delta_by_name[name] = round(am["median_pct_1h"] - am_base, 1)
    for name, pm in PM_VARIANT_1H.items():
        if name in prior_delta_by_name:
            continue
        prior_delta_by_name[name] = round(
            pm["median_pct_1h"] - PM_VARIANT_1H["baseline_live_limits"]["median_pct_1h"], 1
        )
    for name in new_names:
        prior_delta_by_name[name] = _num(
            hist_am.get(name, {}).get("delta_median_vs_baseline_1h")
        )

    # Preserve PM table order from frozen CSV
    for name, full in hist_pm.items():
        if name in new_pm_names:
            continue
        oos = hist_pm_oos.get(name, {})
        oos_d = _num(oos.get("delta_median_vs_baseline_1h"))
        held = _held_post_am(name, prior_delta_by_name.get(name), oos_d)
        lines.append(
            f"| `{name}` | {full.get('n_1h')} | {full.get('median_pct_1h')} | "
            f"{full.get('delta_median_vs_baseline_1h')} | {oos.get('n_1h')} | "
            f"{oos.get('median_pct_1h')} | {oos.get('delta_median_vs_baseline_1h')} | "
            f"{full.get('partial_promotions', 0)} | {held} |"
        )

    lines.append("")
    lines.append("## New PM ideas (first tried on v0.18 PM harvest) — frozen")
    lines.append("")
    lines.append(
        "Specified from the morning INSIGHTS note, the H1 freeze-then-holdout step, "
        "and H8's pump.fun tag. Frozen numbers from the v0.18 PM harvest."
    )
    lines.append("")
    lines.append(
        "| variant | family | rationale / source | full n | full med% | full Δmed | "
        "post-AM n | post-AM med% | post-AM Δmed | notes |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    pm_rationales = {
        "promote_lp_lock_rejects": (
            "partial_promote",
            "Promote liquidity rejects failed only on LP not burned/locked "
            "(source: INSIGHTS 2026-12-14 — 8 of 14 liquidity 2x-runners were LP-lock; "
            "AM near-miss tweak deliberately left this hard fail out).",
            "Later gates often did not run. Partial. Not promotable under the lab rule.",
        ),
        "promote_pool_pair_rejects": (
            "partial_promote",
            "Promote liquidity rejects with no SOL/USDC/USDT pair or unclear sides "
            "(source: same INSIGHTS note — 5 of 14 liquidity runners).",
            "Partial. Not promotable under the lab rule.",
        ),
        "exclude_pump_suffix": (
            "source_tag",
            "Drop GO mints ending in pump (source: H8 pump.fun origin tag; suffix is "
            "the only free proxy in this dump).",
            "One trial. Complement (pump-only) is reported under H8, not a second trial.",
        ),
        "pool_quote_usd_min_am_go_median": (
            "depth_floor",
            f"Keep GO only when pool_quote_usd >= {AM_GO_POOL_QUOTE_USD_MEDIAN:g}, "
            "the median of the AM GO book (source: H1 freeze-threshold-then-holdout).",
            "Second depth-floor trial after pool_quote_usd_min_1000 hurt at AM.",
        ),
        "exit_sl50_else_24h": (
            "exit",
            "If 1h <= -50% take that mark, else hold to 24h when quoted "
            "(source: AM exit family sl50_else_6h, with 24h now the later mark).",
            "Exit mark only. Same GO selection as baseline.",
        ),
    }
    for name in sorted(new_pm_names):
        r = hist_pm.get(name, {})
        oos = hist_pm_oos.get(name, {})
        fam, rationale, note = pm_rationales.get(name, ("other", "", ""))
        lines.append(
            f"| `{name}` | {fam} | {rationale} | {r.get('n_1h')} | {r.get('median_pct_1h')} | "
            f"{r.get('delta_median_vs_baseline_1h')} | {oos.get('n_1h')} | "
            f"{oos.get('median_pct_1h')} | {oos.get('delta_median_vs_baseline_1h')} | {note} |"
        )

    # --- Frozen v0.19 AM remeasure + post-v0.18-PM holdout ---
    lines.append("")
    lines.append(
        "## v0.19 AM remeasure and post-v0.18-PM holdout (frozen; not new trials)"
    )
    lines.append("")
    lines.append(
        "Full morning dump through 2026-12-15T09:43:59, and checks after "
        "2026-12-14T21:42:10. Frozen from `sources/variants-v019-am.csv` / "
        "`variants_oos-v019-am.csv`. Not recomputed on the v0.21 AM dump."
    )
    lines.append("")
    lines.append(
        "| variant | AM n | AM med% | AM Δmed | post-PM n | post-PM med% | "
        "post-PM Δmed | partial | held_post_PM |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|")

    def _held_post_pm(name: str, prior_delta: float | None, oos_d: float | None) -> str:
        if name == "baseline_live_limits":
            return "—"
        if name in new_v019_names:
            return "first_look"
        if prior_delta is None or prior_delta <= 0:
            return "was_not_better_before"
        if oos_d is None:
            return "n/a"
        return "yes" if oos_d >= 0 else "no"

    # Prior delta: prefer frozen PM full-sample delta when available
    for name, row in hist_pm.items():
        if name not in prior_delta_by_name or prior_delta_by_name[name] is None:
            prior_delta_by_name[name] = _num(row.get("delta_median_vs_baseline_1h"))
    for name in new_pm_names:
        prior_delta_by_name[name] = _num(
            hist_pm.get(name, {}).get("delta_median_vs_baseline_1h")
        )

    for name, full in hist_v019.items():
        if name in new_v019_names:
            continue
        oos = hist_v019_oos.get(name, {})
        oos_d = _num(oos.get("delta_median_vs_baseline_1h"))
        held = _held_post_pm(name, prior_delta_by_name.get(name), oos_d)
        lines.append(
            f"| `{name}` | {full.get('n_1h')} | {full.get('median_pct_1h')} | "
            f"{full.get('delta_median_vs_baseline_1h')} | {oos.get('n_1h')} | "
            f"{oos.get('median_pct_1h')} | {oos.get('delta_median_vs_baseline_1h')} | "
            f"{full.get('partial_promotions', 0)} | {held} |"
        )

    lines.append("")
    lines.append("## New AM ideas (first tried on v0.19 AM harvest) — frozen")
    lines.append("")
    lines.append(
        "Specified from the 15 Dec INSIGHTS note and the newly thick 24h outcome cell. "
        "Frozen numbers from the v0.19 AM harvest "
        "(`sources/variants-v019-am.csv` / `variants_oos-v019-am.csv`)."
    )
    lines.append("")
    lines.append(
        "| variant | family | rationale / source | full n | full med% | full Δmed | "
        "post-PM n | post-PM med% | post-PM Δmed | notes |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for name in sorted(new_v019_names):
        r = hist_v019.get(name, {})
        oos = hist_v019_oos.get(name, {})
        fam, rationale, note = v019_rationales.get(name, ("other", "", ""))
        lines.append(
            f"| `{name}` | {fam} | {rationale} | {r.get('n_1h')} | {r.get('median_pct_1h')} | "
            f"{r.get('delta_median_vs_baseline_1h')} | {oos.get('n_1h')} | "
            f"{oos.get('median_pct_1h')} | {oos.get('delta_median_vs_baseline_1h')} | {note} |"
        )

    # --- Frozen v0.19 PM remeasure + post-v0.19-AM holdout ---
    lines.append("")
    lines.append(
        "## v0.19 PM remeasure and post-v0.19-AM holdout (frozen; not new trials)"
    )
    lines.append("")
    lines.append(
        "Full evening dump through 2026-12-15T21:40:51, and checks after "
        "2026-12-15T09:43:59. Frozen from `sources/variants-v019-pm.csv` / "
        "`variants_oos-v019-pm.csv`. Not recomputed on the v0.21 AM dump."
    )
    lines.append("")
    lines.append(
        "| variant | PM n | PM med% | PM Δmed | post-AM n | post-AM med% | "
        "post-AM Δmed | partial | held_post_AM |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|")

    def _held_post_v019_am(
        name: str, prior_delta: float | None, oos_d: float | None
    ) -> str:
        if name == "baseline_live_limits":
            return "—"
        if name in new_v019_pm_names:
            return "first_look"
        if prior_delta is None or prior_delta <= 0:
            return "was_not_better_before"
        if oos_d is None:
            return "n/a"
        return "yes" if oos_d >= 0 else "no"

    for name, row in hist_v019.items():
        if name not in prior_delta_by_name or prior_delta_by_name[name] is None:
            prior_delta_by_name[name] = _num(row.get("delta_median_vs_baseline_1h"))
    for name in new_v019_names:
        prior_delta_by_name[name] = _num(
            hist_v019.get(name, {}).get("delta_median_vs_baseline_1h")
        )

    for name, full in hist_v019_pm.items():
        if name in new_v019_pm_names:
            continue
        oos = hist_v019_pm_oos.get(name, {})
        oos_d = _num(oos.get("delta_median_vs_baseline_1h"))
        held = _held_post_v019_am(name, prior_delta_by_name.get(name), oos_d)
        lines.append(
            f"| `{name}` | {full.get('n_1h')} | {full.get('median_pct_1h')} | "
            f"{full.get('delta_median_vs_baseline_1h')} | {oos.get('n_1h')} | "
            f"{oos.get('median_pct_1h')} | {oos.get('delta_median_vs_baseline_1h')} | "
            f"{full.get('partial_promotions', 0)} | {held} |"
        )

    lines.append("")
    lines.append("## New PM ideas (first tried on v0.19 PM harvest) — frozen")
    lines.append("")
    lines.append(
        "Specified from the morning RESULTS / TWEAKS OOS decay notes and promising "
        "combos. Frozen numbers from the v0.19 PM harvest "
        "(`sources/variants-v019-pm.csv` / `variants_oos-v019-pm.csv`)."
    )
    lines.append("")
    lines.append(
        "| variant | family | rationale / source | full n | full med% | full Δmed | "
        "post-AM n | post-AM med% | post-AM Δmed | notes |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for name in sorted(new_v019_pm_names):
        r = hist_v019_pm.get(name, {})
        oos = hist_v019_pm_oos.get(name, {})
        fam, rationale, note = v019_pm_rationales.get(name, ("other", "", ""))
        lines.append(
            f"| `{name}` | {fam} | {rationale} | {r.get('n_1h')} | {r.get('median_pct_1h')} | "
            f"{r.get('delta_median_vs_baseline_1h')} | {oos.get('n_1h')} | "
            f"{oos.get('median_pct_1h')} | {oos.get('delta_median_vs_baseline_1h')} | {note} |"
        )

    # --- Frozen v0.20 AM remeasure + post-v0.19-PM holdout ---
    lines.append("")
    lines.append(
        "## v0.20 AM remeasure and post-v0.19-PM holdout (frozen; not new trials)"
    )
    lines.append("")
    lines.append(
        "Full morning dump through 2026-12-16T09:35:44, and checks after "
        "2026-12-15T21:40:51. Frozen from `sources/variants-v020-am.csv` / "
        "`variants_oos-v020-am.csv`. Not recomputed on the v0.21 AM dump."
    )
    lines.append("")
    lines.append(
        "| variant | AM n | AM med% | AM Δmed | post-PM n | post-PM med% | "
        "post-PM Δmed | partial | held_post_PM |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|")

    def _held_post_v019_pm(
        name: str, prior_delta: float | None, oos_d: float | None
    ) -> str:
        if name == "baseline_live_limits":
            return "—"
        if name in new_v020_names:
            return "first_look"
        if prior_delta is None or prior_delta <= 0:
            return "was_not_better_before"
        if oos_d is None:
            return "n/a"
        return "yes" if oos_d >= 0 else "no"

    for name, row in hist_v019_pm.items():
        if name not in prior_delta_by_name or prior_delta_by_name[name] is None:
            prior_delta_by_name[name] = _num(row.get("delta_median_vs_baseline_1h"))
    for name in new_v019_pm_names:
        prior_delta_by_name[name] = _num(
            hist_v019_pm.get(name, {}).get("delta_median_vs_baseline_1h")
        )

    for name, full in hist_v020.items():
        if name in new_v020_names:
            continue
        oos = hist_v020_oos.get(name, {})
        oos_d = _num(oos.get("delta_median_vs_baseline_1h"))
        held = _held_post_v019_pm(name, prior_delta_by_name.get(name), oos_d)
        lines.append(
            f"| `{name}` | {full.get('n_1h')} | {full.get('median_pct_1h')} | "
            f"{full.get('delta_median_vs_baseline_1h')} | {oos.get('n_1h')} | "
            f"{oos.get('median_pct_1h')} | {oos.get('delta_median_vs_baseline_1h')} | "
            f"{full.get('partial_promotions', 0)} | {held} |"
        )

    lines.append("")
    lines.append("## New AM ideas (first tried on v0.20 AM harvest) — frozen")
    lines.append("")
    lines.append(
        "Specified from the first thick 72h outcome cell and the 16 Dec INSIGHTS "
        "holders near-miss note. Frozen numbers from the v0.20 AM harvest "
        "(`sources/variants-v020-am.csv` / `variants_oos-v020-am.csv`)."
    )
    lines.append("")
    lines.append(
        "| variant | family | rationale / source | full n | full med% | full Δmed | "
        "post-PM n | post-PM med% | post-PM Δmed | notes |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for name in sorted(new_v020_names):
        r = hist_v020.get(name, {})
        oos = hist_v020_oos.get(name, {})
        fam, rationale, note = v020_rationales.get(name, ("other", "", ""))
        lines.append(
            f"| `{name}` | {fam} | {rationale} | {r.get('n_1h')} | {r.get('median_pct_1h')} | "
            f"{r.get('delta_median_vs_baseline_1h')} | {oos.get('n_1h')} | "
            f"{oos.get('median_pct_1h')} | {oos.get('delta_median_vs_baseline_1h')} | {note} |"
        )

    # --- Frozen v0.20 PM remeasure + post-v0.20-AM holdout ---
    lines.append("")
    lines.append(
        "## v0.20 PM remeasure and post-AM holdout (frozen; not new trials)"
    )
    lines.append("")
    lines.append(
        "Full evening dump through 2026-12-16T21:43:17, and checks after "
        "2026-12-16T09:35:44. Frozen from `sources/variants-v020-pm.csv` / "
        "`variants_oos-v020-pm.csv`. Not recomputed on the v0.21 AM dump."
    )
    lines.append("")
    lines.append(
        "| variant | PM n | PM med% | PM Δmed | post-AM n | post-AM med% | "
        "post-AM Δmed | partial | held_post_AM |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|")

    def _held_post_v020_am(
        name: str, prior_delta: float | None, oos_d: float | None
    ) -> str:
        if name == "baseline_live_limits":
            return "—"
        if name in new_v020_pm_names:
            return "first_look"
        if prior_delta is None or prior_delta <= 0:
            return "was_not_better_before"
        if oos_d is None:
            return "n/a"
        return "yes" if oos_d >= 0 else "no"

    for name, row in hist_v020.items():
        if name not in prior_delta_by_name or prior_delta_by_name[name] is None:
            prior_delta_by_name[name] = _num(row.get("delta_median_vs_baseline_1h"))
    for name in new_v020_names:
        prior_delta_by_name[name] = _num(
            hist_v020.get(name, {}).get("delta_median_vs_baseline_1h")
        )

    for name, full in hist_v020_pm.items():
        if name in new_v020_pm_names:
            continue
        oos = hist_v020_pm_oos.get(name, {})
        oos_d = _num(oos.get("delta_median_vs_baseline_1h"))
        held = _held_post_v020_am(name, prior_delta_by_name.get(name), oos_d)
        lines.append(
            f"| `{name}` | {full.get('n_1h')} | {full.get('median_pct_1h')} | "
            f"{full.get('delta_median_vs_baseline_1h')} | {oos.get('n_1h')} | "
            f"{oos.get('median_pct_1h')} | {oos.get('delta_median_vs_baseline_1h')} | "
            f"{full.get('partial_promotions', 0)} | {held} |"
        )

    lines.append("")
    lines.append("## New PM ideas (first tried on v0.20 PM harvest) — frozen")
    lines.append("")
    lines.append(
        "Specified from the v0.20 AM TWEAKS / JOURNAL OOS hold-up notes and the "
        "thicker 72h GO cell. Frozen numbers from the v0.20 PM harvest "
        "(`sources/variants-v020-pm.csv` / `variants_oos-v020-pm.csv`)."
    )
    lines.append("")
    lines.append(
        "| variant | family | rationale / source | full n | full med% | full Δmed | "
        "post-AM n | post-AM med% | post-AM Δmed | notes |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for name in sorted(new_v020_pm_names):
        r = hist_v020_pm.get(name, {})
        oos = hist_v020_pm_oos.get(name, {})
        fam, rationale, note = v020_pm_rationales.get(name, ("other", "", ""))
        lines.append(
            f"| `{name}` | {fam} | {rationale} | {r.get('n_1h')} | {r.get('median_pct_1h')} | "
            f"{r.get('delta_median_vs_baseline_1h')} | {oos.get('n_1h')} | "
            f"{oos.get('median_pct_1h')} | {oos.get('delta_median_vs_baseline_1h')} | {note} |"
        )

    # --- Live v0.21 AM remeasure + post-v0.20-PM holdout ---
    lines.append("")
    lines.append("## v0.21 AM remeasure and post-v0.20-PM holdout")
    lines.append("")
    lines.append(
        "Full morning dump, and checks with `ts` after "
        "2026-12-16T21:43:17.513350+00:00. That post-PM window is the out-of-sample "
        "check for tweaks invented at or before the evening harvest, including the "
        "four v0.20 PM ideas. It is **not** a discovery holdout for the new AM ideas "
        "below (those are first-look on this dump; the post-PM column is a temporal "
        "split of that first look)."
    )
    lines.append("")
    lines.append(
        "| variant | AM n | AM med% | AM Δmed | post-PM n | post-PM med% | "
        "post-PM Δmed | partial | held_post_PM |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|")

    def _held_post_v020_pm(
        name: str, prior_delta: float | None, oos_d: float | None
    ) -> str:
        if name == "baseline_live_limits":
            return "—"
        if name in new_v021_names:
            return "first_look"
        if prior_delta is None or prior_delta <= 0:
            return "was_not_better_before"
        if oos_d is None:
            return "n/a"
        return "yes" if oos_d >= 0 else "no"

    for name, row in hist_v020_pm.items():
        if name not in prior_delta_by_name or prior_delta_by_name[name] is None:
            prior_delta_by_name[name] = _num(row.get("delta_median_vs_baseline_1h"))
    for name in new_v020_pm_names:
        prior_delta_by_name[name] = _num(
            hist_v020_pm.get(name, {}).get("delta_median_vs_baseline_1h")
        )

    remeasure_names = [
        r["name"] for r in full_rows if r["name"] not in new_v021_names
    ]
    for name in remeasure_names:
        full = full_by.get(name, {})
        oos = oos_by.get(name, {})
        oos_d = oos.get("delta_median_vs_baseline_1h")
        held = _held_post_v020_pm(name, prior_delta_by_name.get(name), _num(oos_d))
        lines.append(
            f"| `{name}` | {full.get('n_1h')} | {full.get('median_pct_1h')} | "
            f"{full.get('delta_median_vs_baseline_1h')} | {oos.get('n_1h')} | "
            f"{oos.get('median_pct_1h')} | {oos_d} | "
            f"{full.get('partial_promotions', 0)} | {held} |"
        )

    lines.append("")
    lines.append("## New AM ideas (first tried on v0.21 AM)")
    lines.append("")
    lines.append(
        "Specified from the v0.20 PM TWEAKS / OOS hold-up notes and the 17 Dec "
        "INSIGHTS GO-leak note, before this dump's outcomes were treated as a "
        "discovery sample. Each counts as a new trial. Baseline post-PM 1h median: "
        f"**{oos_base_med}**%."
    )
    lines.append("")
    lines.append(
        "| variant | family | rationale / source | full n | full med% | full Δmed | "
        "post-PM n | post-PM med% | post-PM Δmed | notes |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for name in sorted(new_v021_names):
        r = full_by.get(name, {})
        oos = oos_by.get(name, {})
        fam, rationale, note = v021_rationales.get(name, ("other", "", ""))
        lines.append(
            f"| `{name}` | {fam} | {rationale} | {r.get('n_1h')} | {r.get('median_pct_1h')} | "
            f"{r.get('delta_median_vs_baseline_1h')} | {oos.get('n_1h')} | "
            f"{oos.get('median_pct_1h')} | {oos.get('delta_median_vs_baseline_1h')} | {note} |"
        )

    lines.append("")
    lines.append("## Promotion rule (this lab)")
    lines.append("")
    lines.append(
        "A tweak may be labelled **candidate** only if: (1) Δ median vs baseline ≥ 0 on "
        "a true post-invention holdout, (2) n_OOS is not trivially smaller in a way that "
        "selects away the left tail without a mechanism, (3) partial ignore-gate "
        "promotions are excluded, and (4) the cumulative trial count is disclosed. Even "
        "then confidence is **low** until longer horizons and a later harvest replicate."
    )
    lines.append("")
    lines.append(
        f"Generated by `{VERSION}` / `{HARVEST}` via `analyze_paper_dump.py`. "
        f"Baseline post-v0.20-PM OOS median (1h): **{oos_base_med}**%."
    )
    lines.append("")
    TWEAKS_MD.write_text("\n".join(lines))


def run_h1(
    checks: list[Check],
    om: dict[str, dict[int, dict[str, Any]]],
    go: list[Check],
    reject: list[Check],
) -> dict[str, Any]:
    """H1 partial: same Jupiter executable quotes for GO vs liquidity rejects."""
    liq = [
        c
        for c in reject
        if c.failed_gate and c.failed_gate.startswith("3_liquidity")
    ]
    by_sub: dict[str, list[Check]] = defaultdict(list)
    for c in liq:
        by_sub[liquidity_subreason(c) or "other"].append(c)

    def pack(label: str, subset: list[Check]) -> dict[str, Any]:
        return {
            "label": label,
            "n_checks": len(subset),
            "by_horizon_ok": {
                str(h): collect_cell(subset, om, h, dead_as_m100=False) for h in HORIZONS
            },
            "by_horizon_dead_as_m100": {
                str(h): collect_cell(subset, om, h, dead_as_m100=True) for h in (1, 6, 24)
            },
            "ran_2x_any_ok_horizon": sum(
                1
                for c in subset
                for h in HORIZONS
                if (om.get(c.mint, {}).get(h) or {}).get("status") == "ok"
                and c.size_sol
                and (om[c.mint][h]["value_sol"] or 0) / c.size_sol >= 2.0
            ),
        }

    result = {
        "id": "H1",
        "title": "Liquidity-gate inversion audit (executable-quote comparison)",
        "status": "tested_partial",
        "data": "paper.db Jupiter outcomes only (no new quotes; no paid data)",
        "limitation": (
            "Reject rows use 0.1 SOL counterfactual size; GO uses 0.05 SOL. "
            "Percent returns are comparable; absolute PnL is not. "
            "Full H1 design also wants capacity buckets frozen then held out — "
            "here we only report descriptive executable medians by book/sub-reason."
        ),
        "go": pack("GO", go),
        "liquidity_rejects_all": pack("liquidity_rejects", liq),
        "liquidity_by_subreason": {
            k: pack(k, v) for k, v in sorted(by_sub.items(), key=lambda x: -len(x[1]))
        },
        "sell_sim_rejects": pack(
            "sell_sim", [c for c in reject if c.failed_gate == "2_sell_sim"]
        ),
        "all_rejects": pack("all_rejects", reject),
        "verdict": None,
    }

    go1 = result["go"]["by_horizon_ok"]["1"]
    liq1 = result["liquidity_rejects_all"]["by_horizon_ok"]["1"]
    order1 = result["liquidity_by_subreason"].get("order_pct_cap", {}).get(
        "by_horizon_ok", {}
    ).get("1", {})
    lp1 = result["liquidity_by_subreason"].get("lp_lock", {}).get("by_horizon_ok", {}).get(
        "1", {}
    )
    pair1 = (
        result["liquidity_by_subreason"]
        .get("pool_pair", {})
        .get("by_horizon_ok", {})
        .get("1", {})
    )

    # Honest read: if liquidity rejects look "better" on median with same quote method,
    # that can still be selection (who still has a route) — not proof of inversion.
    result["headline"] = {
        "go_1h_n": go1.get("n"),
        "go_1h_median_pct": go1.get("median_pct"),
        "go_1h_win_rate_pct": go1.get("win_rate_pct"),
        "liq_1h_n": liq1.get("n"),
        "liq_1h_median_pct": liq1.get("median_pct"),
        "liq_1h_win_rate_pct": liq1.get("win_rate_pct"),
        "order_cap_1h_n": order1.get("n"),
        "order_cap_1h_median_pct": order1.get("median_pct"),
        "lp_lock_1h_n": lp1.get("n"),
        "lp_lock_1h_median_pct": lp1.get("median_pct"),
        "pool_pair_1h_n": pair1.get("n"),
        "pool_pair_1h_median_pct": pair1.get("median_pct"),
    }
    result["verdict"] = (
        "Liquidity rejects with an `ok` Jupiter quote have a less-negative 1h median "
        "than GO on this dump, but most sell-sim rejects are dead/no-route and many "
        "liquidity rejects lack priced outcomes. This is **not** evidence the gate is "
        "inverted: selection into the priced subset, different notionals, and missing "
        "capacity-adjusted holdout remain. Sub-reason split matters: report order_pct_cap "
        "vs lp_lock vs pool_pair separately. Claim tier: none."
    )
    result["claim_tier"] = None
    result["confidence"] = "low"
    return result


def run_h2(
    checks: list[Check],
    om: dict[str, dict[int, dict[str, Any]]],
    go: list[Check],
    *,
    seed: int = 20261214,
    k: int = 5,
    window_s: float = 30 * 60,
    n_perm: int = 1000,
) -> dict[str, Any]:
    """H2 partial: GO 1h median vs random checked mints in the same 30-minute window."""
    rng = random.Random(seed)
    # Index checks by time for window sampling
    timed = sorted(checks, key=lambda c: c.ts)

    def ret_1h(c: Check) -> float | None:
        o = om.get(c.mint, {}).get(1)
        if not o:
            return None
        ret, _, tag = ret_pnl(c, o, dead_as_m100=False)
        return ret if tag == "ok" else None

    go_rets = []
    null_rets = []
    paired = []
    for g in go:
        gr = ret_1h(g)
        if gr is None:
            continue
        # candidates in ±15 min (30-min window centered), excluding the GO mint
        lo, hi = g.ts - window_s / 2, g.ts + window_s / 2
        cands = [
            c
            for c in timed
            if lo <= c.ts <= hi and c.mint != g.mint and ret_1h(c) is not None
        ]
        if len(cands) < 1:
            continue
        draw = [rng.choice(cands) for _ in range(min(k, len(cands)))]
        # with replacement if few cands; unique preferred
        if len(cands) >= k:
            draw = rng.sample(cands, k)
        nr = [ret_1h(c) for c in draw]
        nr = [x for x in nr if x is not None]
        if not nr:
            continue
        go_rets.append(gr)
        null_rets.extend(nr)
        paired.append({"go": gr, "null_median": statistics.median(nr), "n_null": len(nr)})

    if not go_rets:
        return {
            "id": "H2",
            "status": "tested_partial",
            "error": "no GO with 1h ok and window peers",
        }

    go_med = statistics.median(go_rets)
    null_med = statistics.median(null_rets)
    # Paired: how often GO beat its local null median
    beat = sum(1 for p in paired if p["go"] > p["null_median"])
    # Permutation on paired differences (GO - local null median)
    diffs = [p["go"] - p["null_median"] for p in paired]
    obs = statistics.median(diffs)
    ge = 0
    for _ in range(n_perm):
        # sign-flip null
        fake = [d * (1 if rng.random() < 0.5 else -1) for d in diffs]
        if statistics.median(fake) >= obs:
            ge += 1
    p_one_sided = (ge + 1) / (n_perm + 1)

    return {
        "id": "H2",
        "title": "Signal-source / entry-lag adverse selection + random-entry null",
        "status": "tested_partial",
        "data": "paper.db only (random peers among checked mints with 1h ok quotes)",
        "params": {
            "seed": seed,
            "k": k,
            "window_seconds": window_s,
            "n_perm": n_perm,
        },
        "limitation": (
            "Does not yet stratify by token age or pre-signal run-up (needs pairCreatedAt "
            "from DexScreener — free but not in this dump). Null is random checked mint "
            "with a priced 1h quote, not a fresh random feed draw. Rejects use 0.1 SOL "
            "size in percent returns."
        ),
        "n_go_with_peers": len(go_rets),
        "go_1h_median_pct": round(go_med, 1),
        "null_1h_median_pct": round(null_med, 1),
        "go_minus_null_median_pp": round(go_med - null_med, 1),
        "paired_go_beats_local_null_median": beat,
        "paired_n": len(paired),
        "paired_beat_rate_pct": round(100.0 * beat / len(paired), 1),
        "median_paired_diff_pp": round(obs, 1),
        "perm_p_one_sided_go_better": round(p_one_sided, 4),
        "verdict": (
            "On this dump, GO 1h median is compared to random priced peers in a 30-minute "
            "window. If GO does not beat the null, the filter is not adding executable "
            "edge beyond feed/timing. Claim tier: none; age/run-up arm still queued."
        ),
        "claim_tier": None,
        "confidence": "low",
    }


def run_h8(
    go: list[Check],
    om: dict[str, dict[int, dict[str, Any]]],
    post_am_go: list[Check],
) -> dict[str, Any]:
    """H8 partial: pump.fun mint-suffix tag. Not curve stage or launch era."""

    def split(rows: list[Check]) -> dict[str, Any]:
        pump = [c for c in rows if c.mint.endswith("pump")]
        other = [c for c in rows if not c.mint.endswith("pump")]
        return {
            "n_pump": len(pump),
            "n_other": len(other),
            "pump_by_horizon_ok": {
                str(h): collect_cell(pump, om, h, dead_as_m100=False) for h in HORIZONS
            },
            "other_by_horizon_ok": {
                str(h): collect_cell(other, om, h, dead_as_m100=False) for h in HORIZONS
            },
        }

    full = split(go)
    post = split(post_am_go)
    pump_1 = full["pump_by_horizon_ok"]["1"]
    other_1 = full["other_by_horizon_ok"]["1"]
    return {
        "id": "H8",
        "title": "Pump.fun origin tag via mint suffix (partial; curve stage not in dump)",
        "status": "tested_partial",
        "data": "paper.db mint suffix only",
        "limitation": (
            "pump.fun mints end in 'pump'. That is an origin proxy, not bonding-curve "
            "stage, migration venue, or launch era (the rest of H8). No RPC calls."
        ),
        "full_dump": full,
        "post_am": post,
        "headline": {
            "pump_1h_n": pump_1.get("n"),
            "pump_1h_median_pct": pump_1.get("median_pct"),
            "other_1h_n": other_1.get("n"),
            "other_1h_median_pct": other_1.get("median_pct"),
        },
        "tweak_counted_once": "exclude_pump_suffix",
        "verdict": (
            "Compare pump-suffix GO marks with the other GO marks on the same quotes. "
            "The filter tweak drops the pump suffix and is one ledger trial; the "
            "pump-only cell is the complement of that split, not a second trial. "
            "Claim tier: none."
        ),
        "claim_tier": None,
        "confidence": "low",
    }


def main() -> None:
    dump = DUMP_GZ if DUMP_GZ.exists() else DUMP_SQL
    if not dump.exists():
        raise SystemExit(f"missing dump: {DUMP_GZ} or {DUMP_SQL}")
    digest = sha256_file(dump)
    con = load_db(dump)
    checks = parse_checks(con)
    om = outcome_map(con)
    signals = list(con.execute("SELECT mint, source, detected_at FROM signals"))
    source_by_mint = {r["mint"]: r["source"] for r in signals}

    go = [c for c in checks if c.category == "go" or c.go == 1]
    reject = [c for c in checks if c.category == "reject"]
    infra = [c for c in checks if c.category == "infra"]
    judged = len(go) + len(reject)

    post_pm = [c for c in checks if c.ts > PREV_PM_MAX_CHECK_TS + 1e-3]
    post_pm_go = [c for c in go if c.ts > PREV_PM_MAX_CHECK_TS + 1e-3]
    post_am = [c for c in checks if c.ts > V018_AM_MAX_CHECK_TS + 1e-3]
    post_am_go = [c for c in go if c.ts > V018_AM_MAX_CHECK_TS + 1e-3]
    pre_am_go = [c for c in go if c.ts <= V018_AM_MAX_CHECK_TS + 1e-3]
    post_v018_pm = [c for c in checks if c.ts > V018_PM_MAX_CHECK_TS + 1e-3]
    post_v018_pm_go = [c for c in go if c.ts > V018_PM_MAX_CHECK_TS + 1e-3]
    pre_v018_pm_go = [c for c in go if c.ts <= V018_PM_MAX_CHECK_TS + 1e-3]
    post_v019_am = [c for c in checks if c.ts > V019_AM_MAX_CHECK_TS + 1e-3]
    post_v019_am_go = [c for c in go if c.ts > V019_AM_MAX_CHECK_TS + 1e-3]
    pre_v019_am_go = [c for c in go if c.ts <= V019_AM_MAX_CHECK_TS + 1e-3]
    post_v019_pm = [c for c in checks if c.ts > V019_PM_MAX_CHECK_TS + 1e-3]
    post_v019_pm_go = [c for c in go if c.ts > V019_PM_MAX_CHECK_TS + 1e-3]
    pre_v019_pm_go = [c for c in go if c.ts <= V019_PM_MAX_CHECK_TS + 1e-3]
    post_v020_am = [c for c in checks if c.ts > V020_AM_MAX_CHECK_TS + 1e-3]
    post_v020_am_go = [c for c in go if c.ts > V020_AM_MAX_CHECK_TS + 1e-3]
    pre_v020_am_go = [c for c in go if c.ts <= V020_AM_MAX_CHECK_TS + 1e-3]
    post_v020_pm = [c for c in checks if c.ts > V020_PM_MAX_CHECK_TS + 1e-3]
    post_v020_pm_go = [c for c in go if c.ts > V020_PM_MAX_CHECK_TS + 1e-3]
    pre_v020_pm_go = [c for c in go if c.ts <= V020_PM_MAX_CHECK_TS + 1e-3]
    # Historical slices for JOURNAL
    am_cohort = [c for c in checks if c.ts <= V017_AM_MAX_CHECK_TS + 1e-3]
    pm_window = [
        c
        for c in checks
        if V017_AM_MAX_CHECK_TS + 1e-3 < c.ts <= PREV_PM_MAX_CHECK_TS + 1e-3
    ]

    max_ts = max(c.ts for c in checks)
    min_ts = min(c.ts for c in checks)
    max_ts_iso = datetime.fromtimestamp(max_ts, timezone.utc).isoformat()
    min_ts_iso = datetime.fromtimestamp(min_ts, timezone.utc).isoformat()

    nogo = Counter(c.failed_gate for c in reject)
    infra_by = Counter(c.failed_gate for c in infra)

    no_routes = 0
    no_routes_rugcheck = 0
    for c in reject:
        if c.failed_gate != "2_sell_sim":
            continue
        reason = (c.reason or "").upper()
        if "NO_ROUTES_FOUND" in reason:
            no_routes += 1
            if source_by_mint.get(c.mint) == "rugcheck_new":
                no_routes_rugcheck += 1

    signals_by_source = Counter(r["source"] for r in signals)
    checks_by_source: dict[str, Counter[str]] = defaultdict(Counter)
    for c in checks:
        src = source_by_mint.get(c.mint, "unknown")
        checks_by_source[src][c.category] += 1

    status_totals = Counter(r["status"] for r in con.execute("SELECT status FROM outcomes"))
    status_by_h: dict[str, dict[str, int]] = {}
    for h in HORIZONS:
        status_by_h[str(h)] = dict(
            Counter(
                r["status"]
                for r in con.execute(
                    "SELECT status FROM outcomes WHERE horizon_h = ?", (h,)
                )
            )
        )

    go_by_h = {str(h): collect_cell(go, om, h, dead_as_m100=False) for h in HORIZONS}
    go_by_h_dead100 = {
        str(h): collect_cell(go, om, h, dead_as_m100=True) for h in HORIZONS
    }
    go_longest = longest_elapsed_metrics(go, om)
    go_post_pm = {
        str(h): collect_cell(post_pm_go, om, h, dead_as_m100=False) for h in HORIZONS
    }
    go_post_am = {
        str(h): collect_cell(post_am_go, om, h, dead_as_m100=False) for h in HORIZONS
    }
    go_pre_am = {
        str(h): collect_cell(pre_am_go, om, h, dead_as_m100=False) for h in HORIZONS
    }
    go_post_v018_pm = {
        str(h): collect_cell(post_v018_pm_go, om, h, dead_as_m100=False)
        for h in HORIZONS
    }
    go_pre_v018_pm = {
        str(h): collect_cell(pre_v018_pm_go, om, h, dead_as_m100=False)
        for h in HORIZONS
    }
    go_post_v019_am = {
        str(h): collect_cell(post_v019_am_go, om, h, dead_as_m100=False)
        for h in HORIZONS
    }
    go_pre_v019_am = {
        str(h): collect_cell(pre_v019_am_go, om, h, dead_as_m100=False)
        for h in HORIZONS
    }
    go_post_v019_pm = {
        str(h): collect_cell(post_v019_pm_go, om, h, dead_as_m100=False)
        for h in HORIZONS
    }
    go_pre_v019_pm = {
        str(h): collect_cell(pre_v019_pm_go, om, h, dead_as_m100=False)
        for h in HORIZONS
    }
    go_post_v020_am = {
        str(h): collect_cell(post_v020_am_go, om, h, dead_as_m100=False)
        for h in HORIZONS
    }
    go_pre_v020_am = {
        str(h): collect_cell(pre_v020_am_go, om, h, dead_as_m100=False)
        for h in HORIZONS
    }
    go_post_v020_pm = {
        str(h): collect_cell(post_v020_pm_go, om, h, dead_as_m100=False)
        for h in HORIZONS
    }
    go_pre_v020_pm = {
        str(h): collect_cell(pre_v020_pm_go, om, h, dead_as_m100=False)
        for h in HORIZONS
    }
    go_pre_pm = {
        str(h): collect_cell(
            [c for c in go if c.ts <= PREV_PM_MAX_CHECK_TS + 1e-3],
            om,
            h,
            dead_as_m100=False,
        )
        for h in HORIZONS
    }

    reject_by_gate_h: dict[str, dict[str, Any]] = {}
    for gate in GATE_ORDER + ["3_liquidity_recheck"]:
        subset = [c for c in reject if c.failed_gate == gate]
        if not subset and gate == "3_liquidity_recheck":
            continue
        reject_by_gate_h[gate] = {
            "n_checks": len(subset),
            "by_horizon": {
                str(h): collect_cell(subset, om, h, dead_as_m100=False) for h in HORIZONS
            },
            "longest_elapsed": longest_elapsed_metrics(subset, om),
        }

    ran_2x = []
    for c in reject:
        best = None
        for h in HORIZONS:
            o = om.get(c.mint, {}).get(h)
            if not o or o["status"] != "ok" or o["value_sol"] is None or not c.size_sol:
                continue
            mult = float(o["value_sol"]) / float(c.size_sol)
            if mult >= 2.0:
                if best is None or mult > best["x"]:
                    best = {
                        "mint": c.mint,
                        "failed_gate": c.failed_gate,
                        "horizon_h": h,
                        "x": round(mult, 2),
                        "size_sol": c.size_sol,
                        "value_sol": o["value_sol"],
                        "liq_subreason": liquidity_subreason(c),
                    }
        if best:
            ran_2x.append(best)
    ran_2x_by_gate = Counter(x["failed_gate"] for x in ran_2x)

    fell_90 = []
    for c in go:
        for h in HORIZONS:
            o = om.get(c.mint, {}).get(h)
            ret, _, tag = (
                ret_pnl(c, o, dead_as_m100=False) if o else (None, None, "missing")
            )
            if tag == "ok" and ret is not None and ret <= -90.0:
                fell_90.append(
                    {"mint": c.mint, "horizon_h": h, "ret_pct": round(ret, 1)}
                )
                break

    rugged = []
    for c in go:
        hit = None
        for h in HORIZONS:
            o = om.get(c.mint, {}).get(h)
            if not o:
                continue
            if o["status"] == "dead":
                hit = {"mint": c.mint, "horizon_h": h, "kind": "dead", "ret_pct": -100.0}
                break
            ret, _, tag = ret_pnl(c, o, dead_as_m100=False)
            if tag == "ok" and ret is not None and ret <= -90.0:
                hit = {
                    "mint": c.mint,
                    "horizon_h": h,
                    "kind": "ok_le_m90",
                    "ret_pct": round(ret, 1),
                }
                break
        if hit:
            rugged.append(hit)

    dead_rows = status_totals.get("dead", 0)
    dead_go = sum(
        1
        for c in go
        for h in HORIZONS
        if (om.get(c.mint, {}).get(h) or {}).get("status") == "dead"
    )

    # --- Variant builders ---
    def eval_gate_variant(
        name: str,
        limits: dict[str, float],
        ignore: set[str],
        notes: str,
        pool: list[Check],
        *,
        first_tried: str,
        family: str,
        source_filter: Callable[[Check], bool] | None = None,
        force_go: list[Check] | None = None,
        extra_select: Callable[[Check], bool] | None = None,
    ) -> dict[str, Any]:
        if force_go is not None:
            selected = list(force_go)
            partial = 0
        else:
            selected = [
                c
                for c in pool
                if passes_under_limits(c, limits, ignore)
                and (source_filter(c) if source_filter else True)
                and (extra_select(c) if extra_select else True)
            ]
            partial = sum(
                1
                for c in selected
                if c.category == "reject"
                and c.failed_gate
                and c.failed_gate.replace("_recheck", "") in ignore
            )
        if extra_select is not None and force_go is not None:
            selected = [c for c in selected if extra_select(c)]
        metrics = {
            str(h): collect_cell(
                selected, om, h, dead_as_m100=False, pnl_notional_sol=0.05
            )
            for h in HORIZONS
        }
        longest = longest_elapsed_metrics(selected, om, pnl_notional_sol=0.05)
        return {
            "name": name,
            "family": family,
            "first_tried": first_tried,
            "n_go": len(selected),
            "n_promoted_reject_partial": partial,
            "limits": limits,
            "ignore_gates": sorted(ignore),
            "notes": notes,
            "by_horizon": metrics,
            "longest_elapsed": longest,
        }

    def build_am_cohort(
        pool: list[Check], *, label_baseline_go: list[Check] | None
    ) -> list[dict[str, Any]]:
        variants: list[dict[str, Any]] = []
        baseline_limits = dict(BASE_LIMITS)
        if label_baseline_go is not None:
            baseline = eval_gate_variant(
                "baseline_live_limits",
                baseline_limits,
                set(),
                "Recorded GO set under live Limits.",
                pool,
                first_tried="v0.17-AM",
                family="baseline",
                force_go=label_baseline_go,
            )
            baseline["by_horizon"] = {
                str(h): collect_cell(label_baseline_go, om, h, dead_as_m100=False)
                for h in HORIZONS
            }
            baseline["longest_elapsed"] = longest_elapsed_metrics(label_baseline_go, om)
            baseline["n_go"] = len(label_baseline_go)
        else:
            baseline = eval_gate_variant(
                "baseline_live_limits",
                baseline_limits,
                set(),
                "Recorded GO set under live Limits.",
                pool,
                first_tried="v0.17-AM",
                family="baseline",
            )
        variants.append(baseline)

        for gate in GATE_ORDER:
            variants.append(
                eval_gate_variant(
                    f"ignore_gate_{gate}",
                    baseline_limits,
                    {gate},
                    f"Treat recorded failures of {gate} as passes. Later gates often "
                    "did not run — partial.",
                    pool,
                    first_tried="v0.17-AM",
                    family="ignore_gate",
                )
            )
        for loss in (5.0, 10.0, 15.0, 20.0):
            lim = dict(baseline_limits)
            lim["sell_sim_max_loss_pct"] = loss
            variants.append(
                eval_gate_variant(
                    f"sell_sim_max_loss_{loss:g}",
                    lim,
                    set(),
                    "Replay round_trip_loss_pct vs alternate cap.",
                    pool,
                    first_tried="v0.17-AM",
                    family="threshold",
                )
            )
        for order in (1.0, 2.0, 3.0, 5.0):
            lim = dict(baseline_limits)
            lim["max_order_pct_of_pool"] = order
            variants.append(
                eval_gate_variant(
                    f"max_order_pct_{order:g}",
                    lim,
                    set(),
                    "Replay order_pct_of_pool vs alternate cap.",
                    pool,
                    first_tried="v0.17-AM",
                    family="threshold",
                )
            )
        for top10 in (20.0, 30.0, 40.0, 50.0):
            lim = dict(baseline_limits)
            lim["holders_top10_pct"] = top10
            variants.append(
                eval_gate_variant(
                    f"holders_top10_{top10:g}",
                    lim,
                    set(),
                    "Replay real_top10_pct vs alternate concentration cap.",
                    pool,
                    first_tried="v0.17-AM",
                    family="threshold",
                )
            )
        for impact in (1.0, 3.0, 5.0, 8.0):
            lim = dict(baseline_limits)
            lim["max_impact_pct"] = impact
            variants.append(
                eval_gate_variant(
                    f"max_impact_pct_{impact:g}",
                    lim,
                    set(),
                    "Replay impact_pct vs alternate cap.",
                    pool,
                    first_tried="v0.17-AM",
                    family="threshold",
                )
            )
        for chase in (5.0, 10.0, 15.0, 25.0):
            lim = dict(baseline_limits)
            lim["max_chase_pct"] = chase
            variants.append(
                eval_gate_variant(
                    f"max_chase_pct_{chase:g}",
                    lim,
                    set(),
                    "Replay chase_pct vs alternate cap.",
                    pool,
                    first_tried="v0.17-AM",
                    family="threshold",
                )
            )
        return variants

    def build_pm_ideas(
        pool: list[Check],
        go_pool: list[Check],
        base_1h_for_delta: dict[str, Any],
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        variants: list[dict[str, Any]] = []
        baseline_limits = dict(BASE_LIMITS)

        def add_combo(name: str, **lim_updates: float) -> None:
            lim = dict(baseline_limits)
            lim.update(lim_updates)
            variants.append(
                eval_gate_variant(
                    name,
                    lim,
                    set(),
                    f"Combo limits {lim_updates}",
                    pool,
                    first_tried="v0.17-PM",
                    family="combo_threshold",
                )
            )

        add_combo(
            "max_order_pct_5_impact_1", max_order_pct_of_pool=5.0, max_impact_pct=1.0
        )
        add_combo(
            "max_order_pct_5_holders_20",
            max_order_pct_of_pool=5.0,
            holders_top10_pct=20.0,
        )
        add_combo(
            "max_order_pct_3_impact_1", max_order_pct_of_pool=3.0, max_impact_pct=1.0
        )
        add_combo(
            "sell_sim_5_order_5",
            sell_sim_max_loss_pct=5.0,
            max_order_pct_of_pool=5.0,
        )
        add_combo(
            "tight_order1_impact1_holders20",
            max_order_pct_of_pool=1.0,
            max_impact_pct=1.0,
            holders_top10_pct=20.0,
        )

        def dex_only(c: Check) -> bool:
            return source_by_mint.get(c.mint) == "dexscreener_profiles"

        variants.append(
            eval_gate_variant(
                "dexscreener_source_only",
                baseline_limits,
                set(),
                "Source filter: DexScreener profiles only.",
                pool,
                first_tried="v0.17-PM",
                family="source_filter",
                source_filter=dex_only,
                force_go=[c for c in go_pool if dex_only(c)],
            )
        )

        half = {
            "name": "size_half_0.025",
            "family": "sizing",
            "first_tried": "v0.17-PM",
            "n_go": len(go_pool),
            "n_promoted_reject_partial": 0,
            "limits": baseline_limits,
            "ignore_gates": [],
            "notes": "Same GO set; PnL at 0.025 SOL notional.",
            "by_horizon": {
                str(h): collect_cell(
                    go_pool, om, h, dead_as_m100=False, pnl_notional_sol=0.025
                )
                for h in HORIZONS
            },
            "longest_elapsed": longest_elapsed_metrics(
                go_pool, om, pnl_notional_sol=0.025
            ),
        }
        variants.append(half)

        exit_rows: list[dict[str, Any]] = []
        exit_defs = [
            ("exit_always_1h", "always_exit_1h"),
            ("exit_always_6h", "always_exit_6h"),
            ("exit_prefer_longest_1h6h", "prefer_longest_1h6h"),
            ("exit_tp20_sl40_else_6h", "tp20_sl40_else_6h"),
            ("exit_sl50_else_6h", "sl50_else_6h"),
            ("exit_tp10_else_6h", "tp10_else_6h"),
            ("exit_dead_1h_as_m100", "dead_1h_as_m100_else_1h"),
        ]
        for name, rule in exit_defs:
            m = apply_exit_rule(go_pool, om, rule, pnl_notional_sol=0.05)
            fake_1h = {
                "n": m["n"],
                "median_pct": m["median_pct"],
                "mean_pct": m["mean_pct"],
                "win_rate_pct": m["win_rate_pct"],
                "total_pnl_sol": m["total_pnl_sol"],
            }
            fake_6h = {"n": 0, "median_pct": None, "total_pnl_sol": None}
            row = comparison_row(
                name, len(go_pool), fake_1h, fake_6h, base_1h_for_delta, 0
            )
            row["family"] = "exit"
            row["first_tried"] = "v0.17-PM"
            row["exit_detail"] = m
            exit_rows.append(row)

        return variants, exit_rows

    def build_new_am_ideas(
        pool: list[Check],
        go_pool: list[Check],
        base_1h_for_delta: dict[str, Any],
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], set[str]]:
        variants: list[dict[str, Any]] = []
        baseline_limits = dict(BASE_LIMITS)
        new_names: set[str] = set()

        # 1) Promote order near-misses (2,5]
        near = []
        for c in pool:
            if c.category == "infra":
                continue
            if c.go == 1:
                if passes_under_limits(c, {**baseline_limits, "max_order_pct_of_pool": 5.0}, set()):
                    near.append(c)
                continue
            if c.category != "reject":
                continue
            if liquidity_subreason(c) != "order_pct_cap":
                continue
            op = order_pct_of_pool(c)
            if op is not None and 2.0 < op <= 5.0:
                # Would pass if cap were 5%; other gates may not have run — treat as
                # partial promotion only of depth near-misses (documented).
                near.append(c)
            elif passes_under_limits(
                c, {**baseline_limits, "max_order_pct_of_pool": 5.0}, set()
            ):
                near.append(c)
        # Dedup by mint keeping earliest
        seen = set()
        near_u = []
        for c in sorted(near, key=lambda x: x.ts):
            if c.mint in seen:
                continue
            seen.add(c.mint)
            near_u.append(c)
        v = {
            "name": "promote_order_near_miss_2_to_5",
            "family": "threshold_promote",
            "first_tried": "v0.18-AM",
            "n_go": len(near_u),
            "n_promoted_reject_partial": sum(
                1 for c in near_u if c.category == "reject"
            ),
            "limits": {**baseline_limits, "max_order_pct_of_pool": 5.0},
            "ignore_gates": [],
            "notes": "Promote order_pct (2,5] liquidity rejects + GOs under 5% cap.",
            "by_horizon": {
                str(h): collect_cell(
                    near_u, om, h, dead_as_m100=False, pnl_notional_sol=0.05
                )
                for h in HORIZONS
            },
            "longest_elapsed": longest_elapsed_metrics(near_u, om, pnl_notional_sol=0.05),
        }
        variants.append(v)
        new_names.add(v["name"])

        # 2) max_order_pct_8
        lim = dict(baseline_limits)
        lim["max_order_pct_of_pool"] = 8.0
        variants.append(
            eval_gate_variant(
                "max_order_pct_8",
                lim,
                set(),
                "Loosen order cap to 8%.",
                pool,
                first_tried="v0.18-AM",
                family="threshold",
            )
        )
        new_names.add("max_order_pct_8")

        # 3) holders_top10_25
        lim = dict(baseline_limits)
        lim["holders_top10_pct"] = 25.0
        variants.append(
            eval_gate_variant(
                "holders_top10_25",
                lim,
                set(),
                "Holders top10 cap 25%.",
                pool,
                first_tried="v0.18-AM",
                family="threshold",
            )
        )
        new_names.add("holders_top10_25")

        # 4) pool_quote_usd_min_1000 on GO set
        deep = [c for c in go_pool if (pool_quote_usd(c) or 0) >= 1000.0]
        variants.append(
            eval_gate_variant(
                "pool_quote_usd_min_1000",
                baseline_limits,
                set(),
                "Filter GO to pool_quote_usd >= 1000.",
                pool,
                first_tried="v0.18-AM",
                family="depth_floor",
                force_go=deep,
            )
        )
        new_names.add("pool_quote_usd_min_1000")

        # 5) chase_nonpositive
        ch0 = [c for c in go_pool if chase_pct(c) is not None and chase_pct(c) <= 0.0]
        variants.append(
            eval_gate_variant(
                "chase_nonpositive",
                baseline_limits,
                set(),
                "Filter GO to chase_pct <= 0.",
                pool,
                first_tried="v0.18-AM",
                family="chase_filter",
                force_go=ch0,
            )
        )
        new_names.add("chase_nonpositive")

        # 6) dex_only_max_order_5
        def dex_only(c: Check) -> bool:
            return source_by_mint.get(c.mint) == "dexscreener_profiles"

        lim = dict(baseline_limits)
        lim["max_order_pct_of_pool"] = 5.0
        variants.append(
            eval_gate_variant(
                "dex_only_max_order_5",
                lim,
                set(),
                "DexScreener source + order cap 5%.",
                pool,
                first_tried="v0.18-AM",
                family="combo_source_threshold",
                source_filter=dex_only,
            )
        )
        new_names.add("dex_only_max_order_5")

        # 7) max_order_5_holders_20_chase0
        lim = dict(baseline_limits)
        lim["max_order_pct_of_pool"] = 5.0
        lim["holders_top10_pct"] = 20.0
        # Reject promotions often lack chase (later gate unrun) — require chase <= 0.
        selected2 = []
        for c in pool:
            if not passes_under_limits(c, lim, set()):
                continue
            ch = chase_pct(c)
            if ch is None:
                continue
            if ch <= 0.0:
                selected2.append(c)
        variants.append(
            {
                "name": "max_order_5_holders_20_chase0",
                "family": "combo_threshold",
                "first_tried": "v0.18-AM",
                "n_go": len(selected2),
                "n_promoted_reject_partial": 0,
                "limits": lim,
                "ignore_gates": [],
                "notes": "order 5% + holders 20% + chase<=0.",
                "by_horizon": {
                    str(h): collect_cell(
                        selected2, om, h, dead_as_m100=False, pnl_notional_sol=0.05
                    )
                    for h in HORIZONS
                },
                "longest_elapsed": longest_elapsed_metrics(
                    selected2, om, pnl_notional_sol=0.05
                ),
            }
        )
        new_names.add("max_order_5_holders_20_chase0")

        # 8) exit prefer longest including 24h
        exit_rows: list[dict[str, Any]] = []
        m = apply_exit_rule(
            go_pool, om, "prefer_longest_1h6h24h", pnl_notional_sol=0.05
        )
        fake_1h = {
            "n": m["n"],
            "median_pct": m["median_pct"],
            "mean_pct": m["mean_pct"],
            "win_rate_pct": m["win_rate_pct"],
            "total_pnl_sol": m["total_pnl_sol"],
        }
        fake_6h = {"n": 0, "median_pct": None, "total_pnl_sol": None}
        row = comparison_row(
            "exit_prefer_longest_1h6h24h",
            len(go_pool),
            fake_1h,
            fake_6h,
            base_1h_for_delta,
            0,
        )
        row["family"] = "exit"
        row["first_tried"] = "v0.18-AM"
        row["exit_detail"] = m
        exit_rows.append(row)
        new_names.add("exit_prefer_longest_1h6h24h")

        return variants, exit_rows, new_names

    def _dedupe_checks(rows: list[Check]) -> list[Check]:
        seen: set[str] = set()
        out: list[Check] = []
        for c in sorted(rows, key=lambda x: x.ts):
            if c.mint in seen:
                continue
            seen.add(c.mint)
            out.append(c)
        return out

    def _promote_subreason(
        name: str,
        subreason: str,
        pool: list[Check],
        go_pool: list[Check],
        note: str,
    ) -> dict[str, Any]:
        extra = [c for c in pool if liquidity_subreason(c) == subreason]
        selected = _dedupe_checks(list(go_pool) + extra)
        partial = sum(1 for c in selected if c.category == "reject")
        return {
            "name": name,
            "family": "partial_promote",
            "first_tried": "v0.18-PM",
            "n_go": len(selected),
            "n_promoted_reject_partial": partial,
            "limits": dict(BASE_LIMITS),
            "ignore_gates": [],
            "notes": note,
            "by_horizon": {
                str(h): collect_cell(
                    selected, om, h, dead_as_m100=False, pnl_notional_sol=0.05
                )
                for h in HORIZONS
            },
            "longest_elapsed": longest_elapsed_metrics(
                selected, om, pnl_notional_sol=0.05
            ),
        }

    def build_new_pm_ideas(
        pool: list[Check],
        go_pool: list[Check],
        base_1h_for_delta: dict[str, Any],
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], set[str]]:
        """Five ideas specified from AM documents before PM outcomes were scored."""
        variants: list[dict[str, Any]] = []
        names: set[str] = set()
        variants.append(
            _promote_subreason(
                "promote_lp_lock_rejects",
                "lp_lock",
                pool,
                go_pool,
                "Add liquidity rejects whose reason is LP not burned/locked. "
                "Later gates often did not run — partial.",
            )
        )
        names.add("promote_lp_lock_rejects")
        variants.append(
            _promote_subreason(
                "promote_pool_pair_rejects",
                "pool_pair",
                pool,
                go_pool,
                "Add liquidity rejects with no SOL/USDC/USDT pair or unclear sides. "
                "Partial.",
            )
        )
        names.add("promote_pool_pair_rejects")

        non_pump = [c for c in go_pool if not c.mint.endswith("pump")]
        variants.append(
            eval_gate_variant(
                "exclude_pump_suffix",
                dict(BASE_LIMITS),
                set(),
                "Drop recorded GOs whose mint ends in 'pump' (H8 proxy).",
                pool,
                first_tried="v0.18-PM",
                family="source_tag",
                force_go=non_pump,
            )
        )
        names.add("exclude_pump_suffix")

        deep = [
            c
            for c in go_pool
            if pool_quote_usd(c) is not None
            and pool_quote_usd(c) >= AM_GO_POOL_QUOTE_USD_MEDIAN
        ]
        variants.append(
            eval_gate_variant(
                "pool_quote_usd_min_am_go_median",
                dict(BASE_LIMITS),
                set(),
                f"GO only if pool_quote_usd >= {AM_GO_POOL_QUOTE_USD_MEDIAN} "
                "(median of v0.18 AM GO book, frozen).",
                pool,
                first_tried="v0.18-PM",
                family="depth_floor",
                force_go=deep,
            )
        )
        names.add("pool_quote_usd_min_am_go_median")

        exit_rows: list[dict[str, Any]] = []
        m = apply_exit_rule(go_pool, om, "sl50_else_24h", pnl_notional_sol=0.05)
        fake_1h = {
            "n": m["n"],
            "median_pct": m["median_pct"],
            "mean_pct": m["mean_pct"],
            "win_rate_pct": m["win_rate_pct"],
            "total_pnl_sol": m["total_pnl_sol"],
        }
        fake_6h = {"n": 0, "median_pct": None, "total_pnl_sol": None}
        row = comparison_row(
            "exit_sl50_else_24h",
            len(go_pool),
            fake_1h,
            fake_6h,
            base_1h_for_delta,
            0,
        )
        row["family"] = "exit"
        row["first_tried"] = "v0.18-PM"
        row["exit_detail"] = m
        exit_rows.append(row)
        names.add("exit_sl50_else_24h")
        return variants, exit_rows, names


    def build_new_v019_am_ideas(
        pool: list[Check],
        go_pool: list[Check],
        base_1h_for_delta: dict[str, Any],
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], set[str]]:
        """Four ideas from 15 Dec INSIGHTS + thick 24h cell."""
        variants: list[dict[str, Any]] = []
        names: set[str] = set()
        baseline_limits = dict(BASE_LIMITS)

        # 1) Holders near-miss promotion (30, 35]
        near_h = []
        for c in pool:
            if c.category == "infra":
                continue
            if c.go == 1:
                if passes_under_limits(
                    c, {**baseline_limits, "holders_top10_pct": 35.0}, set()
                ):
                    near_h.append(c)
                continue
            if c.category != "reject":
                continue
            if not c.failed_gate or not c.failed_gate.startswith("4_holders"):
                continue
            top = holders_top10_pct(c)
            if top is not None and 30.0 < top <= 35.0:
                near_h.append(c)
            elif passes_under_limits(
                c, {**baseline_limits, "holders_top10_pct": 35.0}, set()
            ):
                near_h.append(c)
        near_h = _dedupe_checks(near_h)
        variants.append(
            {
                "name": "holders_near_miss_30_to_35",
                "family": "threshold_promote",
                "first_tried": "v0.19-AM",
                "n_go": len(near_h),
                "n_promoted_reject_partial": sum(
                    1 for c in near_h if c.category == "reject"
                ),
                "limits": {**baseline_limits, "holders_top10_pct": 35.0},
                "ignore_gates": [],
                "notes": "Promote holders rejects with real_top10 in (30, 35].",
                "by_horizon": {
                    str(h): collect_cell(
                        near_h, om, h, dead_as_m100=False, pnl_notional_sol=0.05
                    )
                    for h in HORIZONS
                },
                "longest_elapsed": longest_elapsed_metrics(
                    near_h, om, pnl_notional_sol=0.05
                ),
            }
        )
        names.add("holders_near_miss_30_to_35")

        # 2) Chase near-miss promotion (15, 20]
        near_c = []
        for c in pool:
            if c.category == "infra":
                continue
            if c.go == 1:
                if passes_under_limits(
                    c, {**baseline_limits, "max_chase_pct": 20.0}, set()
                ):
                    near_c.append(c)
                continue
            if c.category != "reject":
                continue
            if not c.failed_gate or not c.failed_gate.startswith("6_chase"):
                continue
            ch = chase_pct(c)
            # Prefer chase-only near misses; impact hard-fails stay out unless also
            # under the looser chase replay via passes_under_limits.
            if ch is not None and 15.0 < ch <= 20.0:
                # Still require impact within live 3% if present
                imp = impact_pct(c)
                if imp is not None and imp > baseline_limits["max_impact_pct"]:
                    continue
                near_c.append(c)
            elif passes_under_limits(
                c, {**baseline_limits, "max_chase_pct": 20.0}, set()
            ):
                near_c.append(c)
        near_c = _dedupe_checks(near_c)
        variants.append(
            {
                "name": "chase_near_miss_15_to_20",
                "family": "threshold_promote",
                "first_tried": "v0.19-AM",
                "n_go": len(near_c),
                "n_promoted_reject_partial": sum(
                    1 for c in near_c if c.category == "reject"
                ),
                "limits": {**baseline_limits, "max_chase_pct": 20.0},
                "ignore_gates": [],
                "notes": "Promote chase rejects with chase_pct in (15, 20].",
                "by_horizon": {
                    str(h): collect_cell(
                        near_c, om, h, dead_as_m100=False, pnl_notional_sol=0.05
                    )
                    for h in HORIZONS
                },
                "longest_elapsed": longest_elapsed_metrics(
                    near_c, om, pnl_notional_sol=0.05
                ),
            }
        )
        names.add("chase_near_miss_15_to_20")

        # 3) RugCheck-source-only GO book
        def rug_only(c: Check) -> bool:
            return source_by_mint.get(c.mint) == "rugcheck_new"

        variants.append(
            eval_gate_variant(
                "rugcheck_source_only",
                baseline_limits,
                set(),
                "Source filter: RugCheck new_tokens only.",
                pool,
                first_tried="v0.19-AM",
                family="source_filter",
                source_filter=rug_only,
                force_go=[c for c in go_pool if rug_only(c)],
            )
        )
        names.add("rugcheck_source_only")

        # 4) Always exit at 24h when quoted (24h cell now thick)
        exit_rows: list[dict[str, Any]] = []
        m = apply_exit_rule(go_pool, om, "always_exit_24h", pnl_notional_sol=0.05)
        fake_1h = {
            "n": m["n"],
            "median_pct": m["median_pct"],
            "mean_pct": m["mean_pct"],
            "win_rate_pct": m["win_rate_pct"],
            "total_pnl_sol": m["total_pnl_sol"],
        }
        fake_6h = {"n": 0, "median_pct": None, "total_pnl_sol": None}
        row = comparison_row(
            "exit_always_24h",
            len(go_pool),
            fake_1h,
            fake_6h,
            base_1h_for_delta,
            0,
        )
        row["family"] = "exit"
        row["first_tried"] = "v0.19-AM"
        row["exit_detail"] = m
        exit_rows.append(row)
        names.add("exit_always_24h")

        return variants, exit_rows, names

    def build_new_v019_pm_ideas(
        pool: list[Check],
        go_pool: list[Check],
        base_1h_for_delta: dict[str, Any],
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], set[str]]:
        """Four ideas from v0.19 AM RESULTS / TWEAKS OOS notes + 24h exit family."""
        variants: list[dict[str, Any]] = []
        names: set[str] = set()
        baseline_limits = dict(BASE_LIMITS)

        # 1) max_order_pct_4 — interpolate order ladder between 3 and 5
        lim = dict(baseline_limits)
        lim["max_order_pct_of_pool"] = 4.0
        variants.append(
            eval_gate_variant(
                "max_order_pct_4",
                lim,
                set(),
                "Order cap 4% between prior 3% and 5% ladder points.",
                pool,
                first_tried="v0.19-PM",
                family="threshold",
            )
        )
        names.add("max_order_pct_4")

        # 2) max_order_pct_5_holders_25 — soften holders with order-5
        lim = dict(baseline_limits)
        lim["max_order_pct_of_pool"] = 5.0
        lim["holders_top10_pct"] = 25.0
        variants.append(
            eval_gate_variant(
                "max_order_pct_5_holders_25",
                lim,
                set(),
                "Order-5 with holders cap softened 20→25.",
                pool,
                first_tried="v0.19-PM",
                family="combo_threshold",
            )
        )
        names.add("max_order_pct_5_holders_25")

        # 3) sell_sim_5_order_5_holders_20 — extend held sell_sim_5_order_5
        lim = dict(baseline_limits)
        lim["sell_sim_max_loss_pct"] = 5.0
        lim["max_order_pct_of_pool"] = 5.0
        lim["holders_top10_pct"] = 20.0
        variants.append(
            eval_gate_variant(
                "sell_sim_5_order_5_holders_20",
                lim,
                set(),
                "sell_sim_5_order_5 plus holders_top10_20.",
                pool,
                first_tried="v0.19-PM",
                family="combo_threshold",
            )
        )
        names.add("sell_sim_5_order_5_holders_20")

        # 4) exit_sl40_else_24h — tighter stop than exit_sl50_else_24h
        exit_rows: list[dict[str, Any]] = []
        m = apply_exit_rule(go_pool, om, "sl40_else_24h", pnl_notional_sol=0.05)
        fake_1h = {
            "n": m["n"],
            "median_pct": m["median_pct"],
            "mean_pct": m["mean_pct"],
            "win_rate_pct": m["win_rate_pct"],
            "total_pnl_sol": m["total_pnl_sol"],
        }
        fake_6h = {"n": 0, "median_pct": None, "total_pnl_sol": None}
        row = comparison_row(
            "exit_sl40_else_24h",
            len(go_pool),
            fake_1h,
            fake_6h,
            base_1h_for_delta,
            0,
        )
        row["family"] = "exit"
        row["first_tried"] = "v0.19-PM"
        row["exit_detail"] = m
        exit_rows.append(row)
        names.add("exit_sl40_else_24h")

        return variants, exit_rows, names

    def build_new_v020_am_ideas(
        pool: list[Check],
        go_pool: list[Check],
        base_1h_for_delta: dict[str, Any],
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], set[str]]:
        """Four ideas from first thick 72h cell + 16 Dec INSIGHTS holders near-miss."""
        variants: list[dict[str, Any]] = []
        names: set[str] = set()
        baseline_limits = dict(BASE_LIMITS)
        exit_rows: list[dict[str, Any]] = []

        def _exit_row(name: str, rule: str) -> dict[str, Any]:
            m = apply_exit_rule(go_pool, om, rule, pnl_notional_sol=0.05)
            fake_1h = {
                "n": m["n"],
                "median_pct": m["median_pct"],
                "mean_pct": m["mean_pct"],
                "win_rate_pct": m["win_rate_pct"],
                "total_pnl_sol": m["total_pnl_sol"],
            }
            fake_6h = {"n": 0, "median_pct": None, "total_pnl_sol": None}
            row = comparison_row(
                name,
                len(go_pool),
                fake_1h,
                fake_6h,
                base_1h_for_delta,
                0,
            )
            row["family"] = "exit"
            row["first_tried"] = "v0.20-AM"
            row["exit_detail"] = m
            return row

        # 1) Always exit at 72h when quoted
        exit_rows.append(_exit_row("exit_always_72h", "always_exit_72h"))
        names.add("exit_always_72h")

        # 2) Prefer longest among 1h/6h/24h/72h
        exit_rows.append(
            _exit_row(
                "exit_prefer_longest_1h6h24h72h", "prefer_longest_1h6h24h72h"
            )
        )
        names.add("exit_prefer_longest_1h6h24h72h")

        # 3) SL40 else hold to 72h
        exit_rows.append(_exit_row("exit_sl40_else_72h", "sl40_else_72h"))
        names.add("exit_sl40_else_72h")

        # 4) Holders near-miss promotion (30, 31]
        near_h = []
        for c in pool:
            if c.category == "infra":
                continue
            if c.go == 1:
                if passes_under_limits(
                    c, {**baseline_limits, "holders_top10_pct": 31.0}, set()
                ):
                    near_h.append(c)
                continue
            if c.category != "reject":
                continue
            if not c.failed_gate or not c.failed_gate.startswith("4_holders"):
                continue
            top = holders_top10_pct(c)
            if top is not None and 30.0 < top <= 31.0:
                near_h.append(c)
            elif passes_under_limits(
                c, {**baseline_limits, "holders_top10_pct": 31.0}, set()
            ):
                near_h.append(c)
        near_h = _dedupe_checks(near_h)
        variants.append(
            {
                "name": "holders_near_miss_30_to_31",
                "family": "threshold_promote",
                "first_tried": "v0.20-AM",
                "n_go": len(near_h),
                "n_promoted_reject_partial": sum(
                    1 for c in near_h if c.category == "reject"
                ),
                "limits": {**baseline_limits, "holders_top10_pct": 31.0},
                "ignore_gates": [],
                "notes": (
                    "Promote holders rejects with real_top10 in (30, 31] "
                    "(tighter than prior 30_to_35)."
                ),
                "by_horizon": {
                    str(h): collect_cell(
                        near_h, om, h, dead_as_m100=False, pnl_notional_sol=0.05
                    )
                    for h in HORIZONS
                },
                "longest_elapsed": longest_elapsed_metrics(
                    near_h, om, pnl_notional_sol=0.05
                ),
            }
        )
        names.add("holders_near_miss_30_to_31")

        return variants, exit_rows, names

    def build_new_v020_pm_ideas(
        pool: list[Check],
        go_pool: list[Check],
        base_1h_for_delta: dict[str, Any],
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], set[str]]:
        """Four ideas from v0.20 AM OOS hold-up + thicker 72h GO cell."""
        variants: list[dict[str, Any]] = []
        names: set[str] = set()
        baseline_limits = dict(BASE_LIMITS)

        # 1) max_order_pct_6 — interpolate order ladder between 5 and 8
        lim = dict(baseline_limits)
        lim["max_order_pct_of_pool"] = 6.0
        variants.append(
            eval_gate_variant(
                "max_order_pct_6",
                lim,
                set(),
                "Order cap 6% between prior 5% and 8% ladder points.",
                pool,
                first_tried="v0.20-PM",
                family="threshold",
            )
        )
        names.add("max_order_pct_6")

        # 2) max_order_pct_5_impact_1_holders_25 — combine held impact-1 with holders-25
        lim = dict(baseline_limits)
        lim["max_order_pct_of_pool"] = 5.0
        lim["max_impact_pct"] = 1.0
        lim["holders_top10_pct"] = 25.0
        variants.append(
            eval_gate_variant(
                "max_order_pct_5_impact_1_holders_25",
                lim,
                set(),
                "Held max_order_pct_5_impact_1 plus holders cap 25%.",
                pool,
                first_tried="v0.20-PM",
                family="combo_threshold",
            )
        )
        names.add("max_order_pct_5_impact_1_holders_25")

        # 3) exit_tp10_sl40_else_72h — TP10 / SL40 else hold to 72h
        exit_rows: list[dict[str, Any]] = []
        m = apply_exit_rule(go_pool, om, "tp10_sl40_else_72h", pnl_notional_sol=0.05)
        fake_1h = {
            "n": m["n"],
            "median_pct": m["median_pct"],
            "mean_pct": m["mean_pct"],
            "win_rate_pct": m["win_rate_pct"],
            "total_pnl_sol": m["total_pnl_sol"],
        }
        fake_6h = {"n": 0, "median_pct": None, "total_pnl_sol": None}
        row = comparison_row(
            "exit_tp10_sl40_else_72h",
            len(go_pool),
            fake_1h,
            fake_6h,
            base_1h_for_delta,
            0,
        )
        row["family"] = "exit"
        row["first_tried"] = "v0.20-PM"
        row["exit_detail"] = m
        exit_rows.append(row)
        names.add("exit_tp10_sl40_else_72h")

        # 4) dex_only_order_5_holders_25 — DexScreener-only + order 5% + holders 25%
        def dex_only(c: Check) -> bool:
            return source_by_mint.get(c.mint) == "dexscreener_profiles"

        lim = dict(baseline_limits)
        lim["max_order_pct_of_pool"] = 5.0
        lim["holders_top10_pct"] = 25.0
        variants.append(
            eval_gate_variant(
                "dex_only_order_5_holders_25",
                lim,
                set(),
                "DexScreener source + order cap 5% + holders 25%.",
                pool,
                first_tried="v0.20-PM",
                family="combo_source_threshold",
                source_filter=dex_only,
            )
        )
        names.add("dex_only_order_5_holders_25")

        return variants, exit_rows, names

    def build_new_v021_am_ideas(
        pool: list[Check],
        go_pool: list[Check],
        base_1h_for_delta: dict[str, Any],
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], set[str]]:
        """Four ideas from v0.20 PM OOS hold-up + 17 Dec INSIGHTS GO leak."""
        variants: list[dict[str, Any]] = []
        names: set[str] = set()
        baseline_limits = dict(BASE_LIMITS)
        exit_rows: list[dict[str, Any]] = []

        # 1) sell_sim_5_order_5_holders_25 — held combo + softer holders 25%
        lim = dict(baseline_limits)
        lim["sell_sim_max_loss_pct"] = 5.0
        lim["max_order_pct_of_pool"] = 5.0
        lim["holders_top10_pct"] = 25.0
        variants.append(
            eval_gate_variant(
                "sell_sim_5_order_5_holders_25",
                lim,
                set(),
                "Held sell_sim_5_order_5 plus holders cap 25%.",
                pool,
                first_tried="v0.21-AM",
                family="combo_threshold",
            )
        )
        names.add("sell_sim_5_order_5_holders_25")

        # 2) max_order_pct_7 — continue order ladder between 6 and 8
        lim = dict(baseline_limits)
        lim["max_order_pct_of_pool"] = 7.0
        variants.append(
            eval_gate_variant(
                "max_order_pct_7",
                lim,
                set(),
                "Order cap 7% between prior 6% and 8% ladder points.",
                pool,
                first_tried="v0.21-AM",
                family="threshold",
            )
        )
        names.add("max_order_pct_7")

        # 3) dex_only_sell_sim_5_order_5 — DexScreener-only + sell_sim 5 + order 5
        def dex_only(c: Check) -> bool:
            return source_by_mint.get(c.mint) == "dexscreener_profiles"

        lim = dict(baseline_limits)
        lim["sell_sim_max_loss_pct"] = 5.0
        lim["max_order_pct_of_pool"] = 5.0
        variants.append(
            eval_gate_variant(
                "dex_only_sell_sim_5_order_5",
                lim,
                set(),
                "DexScreener source + sell_sim 5% + order cap 5%.",
                pool,
                first_tried="v0.21-AM",
                family="combo_source_threshold",
                source_filter=dex_only,
            )
        )
        names.add("dex_only_sell_sim_5_order_5")

        # 4) exit_sl30_else_6h — tighter stop than sl40/sl50 families
        m = apply_exit_rule(go_pool, om, "sl30_else_6h", pnl_notional_sol=0.05)
        fake_1h = {
            "n": m["n"],
            "median_pct": m["median_pct"],
            "mean_pct": m["mean_pct"],
            "win_rate_pct": m["win_rate_pct"],
            "total_pnl_sol": m["total_pnl_sol"],
        }
        fake_6h = {"n": 0, "median_pct": None, "total_pnl_sol": None}
        row = comparison_row(
            "exit_sl30_else_6h",
            len(go_pool),
            fake_1h,
            fake_6h,
            base_1h_for_delta,
            0,
        )
        row["family"] = "exit"
        row["first_tried"] = "v0.21-AM"
        row["exit_detail"] = m
        exit_rows.append(row)
        names.add("exit_sl30_else_6h")

        return variants, exit_rows, names

    # Full sample (morning dump)
    full_am = build_am_cohort(checks, label_baseline_go=go)
    full_base_1h = full_am[0]["by_horizon"]["1"]
    full_pm_v, full_pm_exits = build_pm_ideas(checks, go, full_base_1h)
    full_new_v, full_new_exits, new_names = build_new_am_ideas(checks, go, full_base_1h)
    full_pm_new_v, full_pm_new_exits, new_pm_names = build_new_pm_ideas(
        checks, go, full_base_1h
    )
    full_v019_v, full_v019_exits, new_v019_names = build_new_v019_am_ideas(
        checks, go, full_base_1h
    )
    full_v019_pm_v, full_v019_pm_exits, new_v019_pm_names = build_new_v019_pm_ideas(
        checks, go, full_base_1h
    )
    full_v020_v, full_v020_exits, new_v020_names = build_new_v020_am_ideas(
        checks, go, full_base_1h
    )
    full_v020_pm_v, full_v020_pm_exits, new_v020_pm_names = build_new_v020_pm_ideas(
        checks, go, full_base_1h
    )
    full_v021_v, full_v021_exits, new_v021_names = build_new_v021_am_ideas(
        checks, go, full_base_1h
    )

    # OOS = checks after the v0.20 PM max. True holdout for tweaks through PM.
    oos_am = build_am_cohort(post_v020_pm, label_baseline_go=post_v020_pm_go)
    oos_base_1h = collect_cell(
        post_v020_pm_go, om, 1, dead_as_m100=False, pnl_notional_sol=0.05
    )
    oos_base_6h = collect_cell(
        post_v020_pm_go, om, 6, dead_as_m100=False, pnl_notional_sol=0.05
    )
    oos_base_24h = collect_cell(
        post_v020_pm_go, om, 24, dead_as_m100=False, pnl_notional_sol=0.05
    )
    oos_am[0]["by_horizon"]["1"] = oos_base_1h
    oos_am[0]["by_horizon"]["6"] = oos_base_6h
    oos_am[0]["by_horizon"]["24"] = oos_base_24h
    oos_pm_v, oos_pm_exits = build_pm_ideas(
        post_v020_pm, post_v020_pm_go, oos_base_1h
    )
    oos_new_v, oos_new_exits, _ = build_new_am_ideas(
        post_v020_pm, post_v020_pm_go, oos_base_1h
    )
    oos_pm_new_v, oos_pm_new_exits, _ = build_new_pm_ideas(
        post_v020_pm, post_v020_pm_go, oos_base_1h
    )
    oos_v019_v, oos_v019_exits, _ = build_new_v019_am_ideas(
        post_v020_pm, post_v020_pm_go, oos_base_1h
    )
    oos_v019_pm_v, oos_v019_pm_exits, _ = build_new_v019_pm_ideas(
        post_v020_pm, post_v020_pm_go, oos_base_1h
    )
    oos_v020_v, oos_v020_exits, _ = build_new_v020_am_ideas(
        post_v020_pm, post_v020_pm_go, oos_base_1h
    )
    oos_v020_pm_v, oos_v020_pm_exits, _ = build_new_v020_pm_ideas(
        post_v020_pm, post_v020_pm_go, oos_base_1h
    )
    oos_v021_v, oos_v021_exits, _ = build_new_v021_am_ideas(
        post_v020_pm, post_v020_pm_go, oos_base_1h
    )

    def comps(
        variants: list[dict[str, Any]], base_1h: dict[str, Any]
    ) -> list[dict[str, Any]]:
        rows = []
        for v in variants:
            m1 = v["by_horizon"]["1"]
            m6 = v["by_horizon"]["6"]
            row = comparison_row(
                v["name"],
                v["n_go"],
                m1,
                m6,
                base_1h,
                v["n_promoted_reject_partial"],
            )
            row["family"] = v.get("family")
            row["first_tried"] = v.get("first_tried")
            rows.append(row)
        return rows

    full_am_comps = comps(full_am, full_base_1h)
    full_pm_comps = comps(full_pm_v, full_base_1h) + full_pm_exits
    full_new_comps = comps(full_new_v, full_base_1h) + full_new_exits
    full_pm_new_comps = comps(full_pm_new_v, full_base_1h) + full_pm_new_exits
    full_v019_comps = comps(full_v019_v, full_base_1h) + full_v019_exits
    full_v019_pm_comps = comps(full_v019_pm_v, full_base_1h) + full_v019_pm_exits
    full_v020_comps = comps(full_v020_v, full_base_1h) + full_v020_exits
    full_v020_pm_comps = comps(full_v020_pm_v, full_base_1h) + full_v020_pm_exits
    full_v021_comps = comps(full_v021_v, full_base_1h) + full_v021_exits
    oos_am_comps = comps(oos_am, oos_base_1h)
    oos_pm_comps = comps(oos_pm_v, oos_base_1h) + oos_pm_exits
    oos_new_comps = comps(oos_new_v, oos_base_1h) + oos_new_exits
    oos_pm_new_comps = comps(oos_pm_new_v, oos_base_1h) + oos_pm_new_exits
    oos_v019_comps = comps(oos_v019_v, oos_base_1h) + oos_v019_exits
    oos_v019_pm_comps = comps(oos_v019_pm_v, oos_base_1h) + oos_v019_pm_exits
    oos_v020_comps = comps(oos_v020_v, oos_base_1h) + oos_v020_exits
    oos_v020_pm_comps = comps(oos_v020_pm_v, oos_base_1h) + oos_v020_pm_exits
    oos_v021_comps = comps(oos_v021_v, oos_base_1h) + oos_v021_exits

    all_full = (
        full_am_comps
        + full_pm_comps
        + full_new_comps
        + full_pm_new_comps
        + full_v019_comps
        + full_v019_pm_comps
        + full_v020_comps
        + full_v020_pm_comps
        + full_v021_comps
    )
    all_oos = (
        oos_am_comps
        + oos_pm_comps
        + oos_new_comps
        + oos_pm_new_comps
        + oos_v019_comps
        + oos_v019_pm_comps
        + oos_v020_comps
        + oos_v020_pm_comps
        + oos_v021_comps
    )

    eligible = [
        c
        for c in all_full
        if c["name"] != "baseline_live_limits"
        and c["n_1h"]
        and c["median_pct_1h"] is not None
        and c.get("partial_promotions", 0) == 0
        and c.get("family") != "ignore_gate"
    ]
    best = None
    if eligible:
        best = max(
            eligible,
            key=lambda c: (
                c["median_pct_1h"],
                c["total_pnl_sol_1h"] if c["total_pnl_sol_1h"] is not None else -1e9,
                c["n_1h"],
            ),
        )

    # OOS hold-up tables
    oos_by_name = {r["name"]: r for r in all_oos}
    am_hold = []
    am_base_med = AM_VARIANT_1H["baseline_live_limits"]["median_pct_1h"]
    for name, am in AM_VARIANT_1H.items():
        if name == "baseline_live_limits":
            continue
        am_d = round(am["median_pct_1h"] - am_base_med, 1)
        oos = oos_by_name.get(name, {})
        oos_d = oos.get("delta_median_vs_baseline_1h")
        promising = am_d > 0
        held = oos_d >= 0 if promising and oos_d is not None else None
        am_hold.append(
            {
                "name": name,
                "am_delta_median_1h": am_d,
                "promising_in_am": promising,
                "oos_n_1h": oos.get("n_1h"),
                "oos_median_pct_1h": oos.get("median_pct_1h"),
                "oos_delta_median_1h": oos_d,
                "held_oos_post_am": held,
            }
        )

    pm_base_med = PM_VARIANT_1H["baseline_live_limits"]["median_pct_1h"]
    pm_hold = []
    for name in [
        "max_order_pct_5_impact_1",
        "max_order_pct_5_holders_20",
        "max_order_pct_3_impact_1",
        "sell_sim_5_order_5",
        "tight_order1_impact1_holders20",
        "dexscreener_source_only",
        "size_half_0.025",
        "exit_always_1h",
        "exit_always_6h",
        "exit_prefer_longest_1h6h",
        "exit_tp20_sl40_else_6h",
        "exit_sl50_else_6h",
        "exit_tp10_else_6h",
        "exit_dead_1h_as_m100",
    ]:
        pm = PM_VARIANT_1H[name]
        pm_d = round(pm["median_pct_1h"] - pm_base_med, 1)
        oos = oos_by_name.get(name, {})
        oos_d = oos.get("delta_median_vs_baseline_1h")
        promising = pm_d > 0
        held = oos_d >= 0 if promising and oos_d is not None else None
        pm_hold.append(
            {
                "name": name,
                "pm_delta_median_1h": pm_d,
                "promising_in_pm": promising,
                "oos_n_1h": oos.get("n_1h"),
                "oos_median_pct_1h": oos.get("median_pct_1h"),
                "oos_delta_median_1h": oos_d,
                "held_oos_post_am": held,
            }
        )

    am_new_hold = []
    for name in sorted(new_names):
        frozen = _load_variant_csv(FROZEN_AM_VARIANTS).get(name, {})
        prior_d = _num(frozen.get("delta_median_vs_baseline_1h"))
        oos = oos_by_name.get(name, {})
        oos_d = oos.get("delta_median_vs_baseline_1h")
        promising = prior_d is not None and prior_d > 0
        held = oos_d >= 0 if promising and oos_d is not None else None
        am_new_hold.append(
            {
                "name": name,
                "am_full_delta_median_1h": prior_d,
                "promising_in_am_full": promising,
                "oos_n_1h": oos.get("n_1h"),
                "oos_median_pct_1h": oos.get("median_pct_1h"),
                "oos_delta_median_1h": oos_d,
                "held_oos_post_am": held,
            }
        )

    # 71 through v0.20 PM. v0.21 AM ideas are the new trials.
    n_prior = 71
    n_new = len(full_v021_comps)
    cumulative = n_prior + n_new

    # Hypotheses
    h1 = run_h1(checks, om, go, reject)
    h2 = run_h2(checks, om, go)
    queued = [
        {
            "id": hid,
            "status": "queued",
            "why": why,
        }
        for hid, why in [
            (
                "H3",
                "EUA April premium needs futures settlements; no free licence-clean "
                "curve (docs/eu-ets.md). Auction proxy only — park.",
            ),
            (
                "H4",
                "Coordinated-holder features need early-tx graph / MELT labels; not in "
                "paper.db gates_json beyond merged top-10.",
            ),
            (
                "H15",
                "MELT offline validation of the preflight gate stack and a "
                "bundle-adjusted holder gate; needs the MELT dataset, not paper.db.",
            ),
            (
                "H17",
                "Henry Hub winter-vs-summer held-to-expiry premium with storage "
                "conditioning; needs EIA contract 1-4 prices + weekly storage.",
            ),

            (
                "H6",
                "Commodity skewness needs a multi-contract free futures panel; Yahoo "
                "continuous roll artefacts contaminate the signal.",
            ),
            (
                "H7",
                "EUA COT + futures prices; same free-price constraint as H3.",
            ),
            (
                "H11",
                "SolRPDS offline rug labels need GitHub dataset + PIT gate-input "
                "reconstruction via RPC; larger offline project.",
            ),
            (
                "H14",
                "EUA auction surprise needs free futures (binding constraint).",
            ),
        ]
    ]

    h2_slice_keys = (
        "n_go_with_peers",
        "go_1h_median_pct",
        "null_1h_median_pct",
        "go_minus_null_median_pp",
        "paired_beat_rate_pct",
        "perm_p_one_sided_go_better",
        "slice",
    )
    h2_post_pm = run_h2(post_v018_pm, om, post_v018_pm_go, seed=20261215)
    h2_post_pm["slice"] = "checks after v0.18 PM max"
    h2["post_v018_pm_slice"] = {k: h2_post_pm.get(k) for k in h2_slice_keys}
    h2_post_v019_am = run_h2(post_v019_am, om, post_v019_am_go, seed=20261215)
    h2_post_v019_am["slice"] = "checks after v0.19 AM max"
    h2["post_v019_am_slice"] = {k: h2_post_v019_am.get(k) for k in h2_slice_keys}
    h2_post_v019_pm = run_h2(post_v019_pm, om, post_v019_pm_go, seed=20261216)
    h2_post_v019_pm["slice"] = "checks after v0.19 PM max"
    h2["post_v019_pm_slice"] = {k: h2_post_v019_pm.get(k) for k in h2_slice_keys}
    h2_post_v020_am = run_h2(post_v020_am, om, post_v020_am_go, seed=20261216)
    h2_post_v020_am["slice"] = "checks after v0.20 AM max"
    h2["post_v020_am_slice"] = {k: h2_post_v020_am.get(k) for k in h2_slice_keys}
    h2_post_v020_pm = run_h2(post_v020_pm, om, post_v020_pm_go, seed=20261217)
    h2_post_v020_pm["slice"] = "checks after v0.20 PM max"
    h2["post_v020_pm_slice"] = {k: h2_post_v020_pm.get(k) for k in h2_slice_keys}
    h8 = run_h8(go, om, post_v020_pm_go)
    h10_path = HERE / "h10_results.json"
    if h10_path.exists():
        h10 = json.loads(h10_path.read_text())
    else:
        h10 = {
            "id": "H10",
            "status": "queued",
            "why": "h10_results.json missing; Binance public-data test was not produced.",
        }
    h5_path = HERE / "h5_results.json"
    if h5_path.exists():
        h5 = json.loads(h5_path.read_text())
    else:
        h5 = {
            "id": "H5",
            "status": "queued",
            "why": "h5_results.json missing; run h5_ng_eia.py first.",
        }
    h13_path = HERE / "h13_results.json"
    if h13_path.exists():
        h13 = json.loads(h13_path.read_text())
    else:
        h13 = {
            "id": "H13",
            "status": "queued",
            "why": (
                "MOM-TOM needs commodity TSMOM panel; Yahoo roll overlap with TOM "
                "window is the main risk — run h13_mom_tom.py."
            ),
        }
    h1["capacity_holdout_post_am"] = {
        "threshold_pool_quote_usd": AM_GO_POOL_QUOTE_USD_MEDIAN,
        "frozen_on": "median pool_quote_usd of the 111 v0.18 AM GO rows",
        "evaluated_on": "GO checks with ts after 2026-12-14T09:39:18.571074+00:00",
        "variant": "pool_quote_usd_min_am_go_median",
        "post_am": next(
            (r for r in all_oos if r["name"] == "pool_quote_usd_min_am_go_median"),
            None,
        ),
        "post_am_baseline_1h_median_pct": oos_base_1h.get("median_pct"),
        "note": (
            "Threshold frozen before scoring this dump. One trial in the tweak ledger. "
            "AM already tried pool_quote_usd_min_1000 and it hurt; this is a second "
            "depth-floor trial, not an independent discovery."
        ),
    }

    # Drop H5 / H13 / H12 / H9 from queued if tested (results files).
    h12_path = HERE / "h12_results.json"
    h12 = None
    if h12_path.exists():
        h12 = json.loads(h12_path.read_text())
    h9_path = HERE / "h9_results.json"
    h9 = None
    if h9_path.exists():
        h9 = json.loads(h9_path.read_text())
    drop_queued = {"H5", "H13"}
    if h12 is not None and h12.get("status") != "queued":
        drop_queued.add("H12")
    if h9 is not None and h9.get("status") != "queued":
        drop_queued.add("H9")
    queued = [q for q in queued if q["id"] not in drop_queued]
    tested = [h1, h2, h8, h10]
    if h5.get("status") != "queued":
        tested.append(h5)
    else:
        queued.append(h5)
    if h13.get("status") != "queued":
        tested.append(h13)
    else:
        queued.append(h13)
    if h12 is not None and h12.get("status") != "queued":
        tested.append(h12)
    if h9 is not None and h9.get("status") != "queued":
        tested.append(h9)
    elif h9 is not None:
        queued.append(h9)
    else:
        queued.append(
            {
                "id": "H9",
                "status": "queued",
                "why": (
                    "CFTC hedging pressure (Basu & Miffre); free COT + Yahoo "
                    "futures — run h9_hedging_pressure.py."
                ),
            }
        )
    h16_path = HERE / "h16_results.json"
    if h16_path.exists():
        h16 = json.loads(h16_path.read_text())
        if h16.get("status") != "queued":
            tested.append(h16)
        else:
            queued.append(h16)
    else:
        queued.append(
            {
                "id": "H16",
                "status": "queued",
                "why": (
                    "Entry-hour conditioning vs the random same-feed null; "
                    "h16_results.json missing — may later be tested by a separate "
                    "script."
                ),
            }
        )
    h18_path = HERE / "h18_results.json"
    if h18_path.exists():
        h18 = json.loads(h18_path.read_text())
        if h18.get("status") != "queued":
            tested.append(h18)
        else:
            queued.append(h18)
    else:
        queued.append(
            {
                "id": "H18",
                "status": "queued",
                "why": (
                    "Slow seasonality (day-of-year / day-of-half-year) on roll-free "
                    "ETF series; h18_results.json missing."
                ),
            }
        )
    hypotheses = {
        "tested": tested,
        "queued": queued,
        "source_files": [
            "sources/ideas-2026-12-14.md",
            "sources/ideas-2026-12-14-b.md",
            "sources/ideas-2026-12-17.md",
        ],
    }

    bot_report = {
        "source": "sources/paper-report-2026-12-17.txt",
        "coins_checked": 4907,
        "go": 362,
        "rejected": 4162,
        "infra_failures": 383,
        "go_rate_pct_of_judged": 8.0,
        "paper_pnl": {
            "positions_with_outcome": 360,
            "total_sol": -8.288581,
            "win_rate_pct": 9.2,
            "median_pct": -65.4,
            "worst_pct": -100.0,
        },
        "note": (
            "paper-report is the 09:12 GMT 17 Dec report. This AM dump "
            "is authoritative and slightly newer."
        ),
    }

    summary = {
        "version": VERSION,
        "harvest": HARVEST,
        "title": "grok-preflight paper trading — morning harvest 2026-12-17",
        "claim_tier": None,
        "evidence_of_alpha": False,
        "market": "solana_memecoin",
        "mode": "paper",
        "strategy": "grok-preflight_7_gate_go_nogo",
        "snapshot": {
            "source_of_truth": "sources/paper-db-dump.sql.gz",
            "sha256": digest,
            "max_check_ts_utc": max_ts_iso,
            "min_check_ts_utc": min_ts_iso,
            "note": (
                "AM dump 2026-12-17 Europe/London. Stored gzipped (pre-commit "
                "check-added-large-files maxkb=2000). OOS for tweaks invented through "
                "the v0.20 PM harvest = checks after 2026-12-16T21:43:17.513350+00:00. "
                "post_v020_am slices retained for JOURNAL continuity vs prior harvest."
            ),
            "uncompressed_sha256": (
                "fee16bb2cc68a279d7bc53330a278b30c835670fa413b9d1d1657cd44c7eef8f"
            ),
        },
        "cohort_cuts": {
            "v017_am_max_check_ts_utc": "2026-12-13T09:17:19.585275+00:00",
            "v017_pm_max_check_ts_utc": "2026-12-13T21:45:04+00:00",
            "n_checks_am_cohort": len(am_cohort),
            "n_checks_pm_window": len(pm_window),
            "v018_am_max_check_ts_utc": "2026-12-14T09:39:18.571074+00:00",
            "v018_pm_max_check_ts_utc": "2026-12-14T21:42:10.194141+00:00",
            "v019_am_max_check_ts_utc": "2026-12-15T09:43:59.027033+00:00",
            "v019_pm_max_check_ts_utc": "2026-12-15T21:40:51.301118+00:00",
            "n_checks_post_pm": len(post_pm),
            "n_go_post_pm": len(post_pm_go),
            "n_checks_post_am": len(post_am),
            "n_go_post_am": len(post_am_go),
            "n_go_pre_am": len(pre_am_go),
            "n_checks_post_v018_pm": len(post_v018_pm),
            "n_go_post_v018_pm": len(post_v018_pm_go),
            "n_go_pre_v018_pm": len(pre_v018_pm_go),
            "n_checks_post_v019_am": len(post_v019_am),
            "n_go_post_v019_am": len(post_v019_am_go),
            "n_go_pre_v019_am": len(pre_v019_am_go),
            "n_checks_post_v019_pm": len(post_v019_pm),
            "n_go_post_v019_pm": len(post_v019_pm_go),
            "n_go_pre_v019_pm": len(pre_v019_pm_go),
            "v020_am_max_check_ts_utc": "2026-12-16T09:35:44.225610+00:00",
            "n_checks_post_v020_am": len(post_v020_am),
            "n_go_post_v020_am": len(post_v020_am_go),
            "n_go_pre_v020_am": len(pre_v020_am_go),
            "v020_pm_max_check_ts_utc": "2026-12-16T21:43:17.513350+00:00",
            "n_checks_post_v020_pm": len(post_v020_pm),
            "n_go_post_v020_pm": len(post_v020_pm_go),
            "n_go_pre_v020_pm": len(pre_v020_pm_go),
        },
        "handling_rules": {
            "ok": "Included in primary return cells: ret_pct=100*(value_sol-size_sol)/size_sol.",
            "pending": "Excluded from n and from return stats.",
            "dead": (
                "Counted in dead_count and in passed-then-rugged when on a GO mint. "
                "Excluded from primary ok-only stats; sensitivity treats dead as -100%."
            ),
            "no_position": "Excluded.",
            "reject_size_sol": (
                "Reject rows carry size_sol=0.1 counterfactual; GO rows are 0.05 SOL."
            ),
        },
        "funnel": {
            "coins_checked": len(checks),
            "go": len(go),
            "rejected": len(reject),
            "infra_failures": len(infra),
            "go_rate_pct_of_judged": pct(len(go), judged),
            "nogo_by_gate": dict(nogo),
            "infra_by_gate": dict(infra_by),
        },
        "signals_by_source": dict(signals_by_source),
        "checks_by_source": {s: dict(v) for s, v in checks_by_source.items()},
        "sell_sim_no_routes": {
            "count": no_routes,
            "from_rugcheck_new": no_routes_rugcheck,
        },
        "outcomes": {
            "rows_total": sum(status_totals.values()),
            "by_status": dict(status_totals),
            "by_horizon_status": status_by_h,
            "dead_rows": dead_rows,
            "dead_rows_on_go_mints": dead_go,
            "horizons_h": list(HORIZONS),
        },
        "go_outcomes": {
            "by_horizon_ok_only": go_by_h,
            "by_horizon_dead_as_minus_100": go_by_h_dead100,
            "longest_elapsed_ok_only": go_longest,
            "pre_pm_remeasured": go_pre_pm,
            "post_pm": go_post_pm,
            "pre_am_remeasured": go_pre_am,
            "post_am": go_post_am,
            "pre_v018_pm_remeasured": go_pre_v018_pm,
            "post_v018_pm": go_post_v018_pm,
            "pre_v019_am_remeasured": go_pre_v019_am,
            "post_v019_am": go_post_v019_am,
            "pre_v019_pm_remeasured": go_pre_v019_pm,
            "post_v019_pm": go_post_v019_pm,
            "pre_v020_am_remeasured": go_pre_v020_am,
            "post_v020_am": go_post_v020_am,
            "pre_v020_pm_remeasured": go_pre_v020_pm,
            "post_v020_pm": go_post_v020_pm,
            "go_then_fell_90pct": fell_90,
            "passed_then_rugged": rugged,
            "go_paper_size_sol_observed": sorted({c.size_sol for c in go}),
        },
        "reject_outcomes": {
            "by_failing_gate": reject_by_gate_h,
            "rejected_then_ran_2x": ran_2x,
            "rejected_then_ran_2x_by_gate": dict(ran_2x_by_gate),
        },
        "bot_report_comparison": {
            "bot": bot_report,
            "dump": {
                "coins_checked": len(checks),
                "go": len(go),
                "rejected": len(reject),
                "infra_failures": len(infra),
                "go_rate_pct_of_judged": pct(len(go), judged),
                "go_1h_ok_only": go_by_h["1"],
                "go_24h_ok_only": go_by_h["24"],
                "go_72h_ok_only": go_by_h["72"],
            },
            "note": (
                "Dump is authoritative. Report may show fewer checks/GO than the dump."
            ),
        },
        "variants": {
            "n_prior_trials": n_prior,
            "n_new_am_variants": n_new,
            "cumulative_distinct_trials": cumulative,
            "baseline_name": "baseline_live_limits",
            "oos_definition": (
                "checks with ts after v0.20 PM max_check_ts "
                "2026-12-16T21:43:17.513350+00:00"
            ),
            "multiple_testing_warning": (
                f"Cumulative distinct trials = {cumulative} "
                f"({n_prior} prior through v0.20 PM + {n_new} new AM). "
                "Partial promotions and ignore-gate variants are not candidates. "
                "Do not promote without a later harvest."
            ),
            "comparisons_1h_full": all_full,
            "comparisons_1h_oos_post_v020_pm": all_oos,
            "am_promising_oos_holdup_post_am": am_hold,
            "pm_promising_oos_holdup_post_am": pm_hold,
            "am_new_ideas_oos_holdup_post_am": am_new_hold,
            "best_partial0_full_sample": best,
            "am_go_pool_quote_usd_median_frozen": AM_GO_POOL_QUOTE_USD_MEDIAN,
        },
        "hypotheses": {
            "tested_ids": [t["id"] for t in tested],
            "queued_ids": [q["id"] for q in queued],
            "detail_file": "hypotheses.json",
        },
        "external_backtest_summary": {
            "source_md": "sources/backtest-2026-12-17-RESULTS.md",
            "relation": (
                "Point-in-time pumpfun_graduates last7d (not this paper.db). "
                "GO 24h median -97.5% (n=15)."
            ),
            "headline_24h": {
                "run": "pumpfun_graduates__last7d",
                "go_n": 15,
                "go_median_pct": -97.5,
                "all_median_pct": -97.4,
                "go_fell_90_pct": 60.0,
            },
        },
        "alphalab_package_version": "0.15.1",
        "alphalab_code_changed": False,
        "repro": {
            "script": "analyze_paper_dump.py",
            "command": "python3 analyze_paper_dump.py",
        },
    }

    (HERE / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    (HERE / "hypotheses.json").write_text(json.dumps(hypotheses, indent=2) + "\n")

    snap = max_ts_iso.replace("+00:00", "Z")
    funnel_rows = [
        ["snapshot_utc", "metric", "gate", "source", "count", "note"],
        [snap, "coins_checked", "", "", len(checks), "from paper-db-dump.sql.gz"],
        [snap, "go", "", "", len(go), ""],
        [snap, "rejected", "", "", len(reject), ""],
        [snap, "infra_failures", "", "", len(infra), ""],
        [snap, "go_rate_pct_of_judged", "", "", pct(len(go), judged), ""],
        [snap, "post_pm_checks", "", "", len(post_pm), "ts > v0.17 PM max"],
        [snap, "post_pm_go", "", "", len(post_pm_go), ""],
    ]
    for g, n in sorted(nogo.items(), key=lambda x: (-x[1], x[0] or "")):
        funnel_rows.append([snap, "nogo", g or "", "", n, ""])
    for g, n in sorted(infra_by.items(), key=lambda x: (-x[1], x[0] or "")):
        funnel_rows.append([snap, "infra", g or "", "", n, ""])
    for st, n in sorted(status_totals.items()):
        funnel_rows.append([snap, f"outcomes_{st}", "", "", n, ""])
    for h, stmap in status_by_h.items():
        for st, n in sorted(stmap.items()):
            funnel_rows.append([snap, f"outcomes_{h}h_{st}", "", "", n, ""])
    for key, cell in [
        ("go_1h_ok", go_by_h["1"]),
        ("go_6h_ok", go_by_h["6"]),
        ("go_24h_ok", go_by_h["24"]),
        ("go_72h_ok", go_by_h["72"]),
    ]:
        funnel_rows.append([snap, f"{key}_n", "", "", cell["n"], ""])
        funnel_rows.append([snap, f"{key}_median_pct", "", "", cell["median_pct"], ""])
        funnel_rows.append(
            [snap, f"{key}_win_rate_pct", "", "", cell["win_rate_pct"], ""]
        )
        funnel_rows.append(
            [snap, f"{key}_total_pnl_sol", "", "", cell["total_pnl_sol"], ""]
        )
    funnel_rows.append([snap, "rejected_then_ran_2x", "", "", len(ran_2x), ""])
    funnel_rows.append([snap, "passed_then_rugged", "", "", len(rugged), ""])
    funnel_rows.append([snap, "cumulative_tweak_trials", "", "", cumulative, ""])
    with (HERE / "funnel.csv").open("w", newline="") as f:
        csv.writer(f).writerows(funnel_rows)

    with (HERE / "outcomes.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "mint",
                "category",
                "failed_gate",
                "source",
                "size_sol",
                "check_ts",
                "cohort",
                "horizon_h",
                "status",
                "value_sol",
                "ret_pct",
                "pnl_sol",
                "handling",
            ]
        )
        for c in sorted(checks, key=lambda x: x.ts):
            if c.ts <= V017_AM_MAX_CHECK_TS + 1e-3:
                cohort = "v017_am"
            elif c.ts <= PREV_PM_MAX_CHECK_TS + 1e-3:
                cohort = "v017_pm"
            elif c.ts <= V018_AM_MAX_CHECK_TS + 1e-3:
                cohort = "v018_am"
            elif c.ts <= V018_PM_MAX_CHECK_TS + 1e-3:
                cohort = "v018_pm"
            elif c.ts <= V019_AM_MAX_CHECK_TS + 1e-3:
                cohort = "v019_am"
            elif c.ts <= V019_PM_MAX_CHECK_TS + 1e-3:
                cohort = "v019_pm"
            elif c.ts <= V020_AM_MAX_CHECK_TS + 1e-3:
                cohort = "v020_am"
            elif c.ts <= V020_PM_MAX_CHECK_TS + 1e-3:
                cohort = "v020_pm"
            else:
                cohort = "post_v020_pm"
            for h in HORIZONS:
                o = om.get(c.mint, {}).get(h)
                if not o:
                    w.writerow(
                        [
                            c.mint,
                            c.category,
                            c.failed_gate or "",
                            source_by_mint.get(c.mint, ""),
                            c.size_sol,
                            c.ts,
                            cohort,
                            h,
                            "",
                            "",
                            "",
                            "",
                            "missing_row",
                        ]
                    )
                    continue
                ret, pnl, tag = ret_pnl(c, o, dead_as_m100=False)
                w.writerow(
                    [
                        c.mint,
                        c.category,
                        c.failed_gate or "",
                        source_by_mint.get(c.mint, ""),
                        c.size_sol,
                        c.ts,
                        cohort,
                        h,
                        o["status"],
                        o["value_sol"],
                        None if ret is None else round(ret, 6),
                        None if pnl is None else round(pnl, 9),
                        tag,
                    ]
                )

    def write_variant_csv(path: Path, rows: list[dict[str, Any]]) -> None:
        with path.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(
                [
                    "name",
                    "family",
                    "first_tried",
                    "n_go",
                    "partial_promotions",
                    "n_1h",
                    "median_pct_1h",
                    "mean_pct_1h",
                    "win_rate_pct_1h",
                    "total_pnl_sol_1h",
                    "delta_median_vs_baseline_1h",
                    "delta_pnl_vs_baseline_1h",
                    "n_6h",
                    "median_pct_6h",
                    "total_pnl_sol_6h",
                ]
            )
            for c in rows:
                w.writerow(
                    [
                        c["name"],
                        c.get("family", ""),
                        c.get("first_tried", ""),
                        c["n_go"],
                        c.get("partial_promotions", 0),
                        c["n_1h"],
                        c["median_pct_1h"],
                        c.get("mean_pct_1h"),
                        c.get("win_rate_pct_1h"),
                        c["total_pnl_sol_1h"],
                        c["delta_median_vs_baseline_1h"],
                        c["delta_pnl_vs_baseline_1h"],
                        c.get("n_6h"),
                        c.get("median_pct_6h"),
                        c.get("total_pnl_sol_6h"),
                    ]
                )

    write_variant_csv(HERE / "variants.csv", all_full)
    write_variant_csv(HERE / "variants_oos.csv", all_oos)

    v019_rationales = {
        "holders_near_miss_30_to_35": (
            "threshold_promote",
            "Promote holders rejects with real_top10 in (30%, 35%] "
            "(source: INSIGHTS 2026-12-15 — one holders 2x-runner was a 30.5% near miss).",
            "Later gates may not have run on pure near-miss promotes — counted as partial.",
        ),
        "chase_near_miss_15_to_20": (
            "threshold_promote",
            "Promote chase rejects with chase_pct in (15%, 20%] "
            "(source: INSIGHTS 2026-12-15 — one chase runner at +15.8% vs 15% cap).",
            "Impact still capped at live 3%. Partial if later gates unrun.",
        ),
        "rugcheck_source_only": (
            "source_filter",
            "Keep only RugCheck-new GOs "
            "(source: INSIGHTS 2026-12-15 — all GO fell-90%+ marks were DexScreener).",
            "DexScreener still dominates GO count; this is a tiny book.",
        ),
        "exit_always_24h": (
            "exit",
            "Mark the GO book at the 24h quote when available "
            "(source: 24h ok cell grew to hundreds of rows; give the horizon proper attention).",
            "Exit mark only. Same GO selection as baseline.",
        ),
    }
    v019_pm_rationales = {
        "max_order_pct_4": (
            "threshold",
            "Interpolate order ladder between 3 and 5 because AM OOS Δ for "
            "max_order_pct_5 collapsed to +0.9 "
            "(source: v0.19 AM RESULTS / TWEAKS OOS decay note).",
            "New grid point between existing ladder values.",
        ),
        "max_order_pct_5_holders_25": (
            "combo_threshold",
            "Soften holders from 20→25 with order-5 "
            "(source: holders_top10_20 tiny-n OOS; holders_top10_25 held at AM).",
            "New combo trial.",
        ),
        "sell_sim_5_order_5_holders_20": (
            "combo_threshold",
            "Extend sell_sim_5_order_5 (held) with holders_top10_20 "
            "(source: TWEAKS promising combos).",
            "New combo trial.",
        ),
        "exit_sl40_else_24h": (
            "exit",
            "If 1h ≤ −40% take that mark else hold to 24h when quoted "
            "(source: thick 24h cell + prior exit_sl50_else_24h family; tighter stop).",
            "Exit mark only. Same GO selection as baseline.",
        ),
    }
    v020_rationales = {
        "exit_always_72h": (
            "exit",
            "Mark GO at the 72h quote when available "
            "(source: first 72h ok quotes arrived; ~150 ok).",
            "Exit mark only. Same GO selection as baseline.",
        ),
        "exit_prefer_longest_1h6h24h72h": (
            "exit",
            "Bot-style longest elapsed among 1h/6h/24h/72h now that 72h quotes exist "
            "(source: extend prefer_longest_1h6h24h).",
            "Exit mark only. Same GO selection as baseline.",
        ),
        "exit_sl40_else_72h": (
            "exit",
            "If 1h ≤ −40% take that mark else hold to 72h when quoted "
            "(source: extend exit_sl40_else_24h family to 72h hold).",
            "Exit mark only. Same GO selection as baseline.",
        ),
        "holders_near_miss_30_to_31": (
            "threshold_promote",
            "Promote holders rejects with real_top10 in (30%, 31%] "
            "(source: INSIGHTS 2026-12-16 — new holders 2x-runners at top10 30.8% and "
            "30.9%; tighter than prior 30_to_35).",
            "Later gates may not have run on pure near-miss promotes — counted as partial.",
        ),
    }
    v020_pm_rationales = {
        "max_order_pct_6": (
            "threshold",
            "Interpolate order ladder between 5 and 8 because max_order_pct_5 kept "
            "positive Δ OOS but absolute median still negative; try 6% as a midpoint "
            "(source: v0.20 AM TWEAKS / JOURNAL OOS hold-up for max_order_pct_5 family).",
            "New grid point between existing ladder values.",
        ),
        "max_order_pct_5_impact_1_holders_25": (
            "combo_threshold",
            "Combine held max_order_pct_5_impact_1 with the softer holders_25 from "
            "v0.19 PM's max_order_pct_5_holders_25 "
            "(source: v0.20 AM JOURNAL OOS table — both families held Δ).",
            "New combo trial.",
        ),
        "exit_tp10_sl40_else_72h": (
            "exit",
            "Take +10% at 1h if hit else −40% stop else hold to 72h "
            "(source: first thick 72h GO cell + prior exit_tp10 / sl40 families).",
            "Exit mark only. Same GO selection as baseline.",
        ),
        "dex_only_order_5_holders_25": (
            "combo_source_threshold",
            "DexScreener-only + order 5% + holders 25% "
            "(source: dexscreener_source_only held in AM post-PM window; soften "
            "holders from prior dex_only_max_order_5).",
            "New combo trial.",
        ),
    }
    v021_rationales = {
        "sell_sim_5_order_5_holders_25": (
            "combo_threshold",
            "Combine held sell_sim_5_order_5 (post-AM Δ+4.3) with softer holders 25% "
            "(source: v0.20 PM OOS table; sell_sim_5_order_5 held; holders_20 combo "
            "tiny-n).",
            "New combo trial.",
        ),
        "max_order_pct_7": (
            "threshold",
            "Continue order ladder between 6 and 8 because max_order_pct_6 first-look "
            "held Δ+2.6 (source: v0.20 PM new ideas).",
            "New grid point between existing ladder values.",
        ),
        "dex_only_sell_sim_5_order_5": (
            "combo_source_threshold",
            "DexScreener-only + sell_sim 5 + order 5 "
            "(source: dex_only_order_5_holders_25 held + sell_sim_5_order_5 held).",
            "New combo trial.",
        ),
        "exit_sl30_else_6h": (
            "exit",
            "If 1h ≤ −30% take that mark else hold to 6h when quoted "
            "(source: INSIGHTS 2026-12-17 GO leak rose to 15.8% and median worsened "
            "to −65.4%; tighter than sl40/sl50 families).",
            "Exit mark only. Same GO selection as baseline.",
        ),
    }
    write_tweaks_md(
        all_full,
        all_oos,
        n_prior_trials=n_prior,
        n_new_trials=n_new,
        cumulative_trials=cumulative,
        new_names=new_names,
        new_pm_names=new_pm_names,
        new_v019_names=new_v019_names,
        new_v019_pm_names=new_v019_pm_names,
        new_v020_names=new_v020_names,
        new_v020_pm_names=new_v020_pm_names,
        new_v021_names=new_v021_names,
        oos_base_med=oos_base_1h.get("median_pct"),
        v019_rationales=v019_rationales,
        v019_pm_rationales=v019_pm_rationales,
        v020_rationales=v020_rationales,
        v020_pm_rationales=v020_pm_rationales,
        v021_rationales=v021_rationales,
    )

    print(f"version={VERSION} harvest={HARVEST}")
    print(f"sha256={digest}")
    print(f"max_check_ts={max_ts_iso}")
    print(f"checked={len(checks)} go={len(go)} reject={len(reject)} infra={len(infra)}")
    print(f"post_pm_checks={len(post_pm)} post_pm_go={len(post_pm_go)}")
    print(f"post_am_checks={len(post_am)} post_am_go={len(post_am_go)}")
    print(f"post_v018_pm_checks={len(post_v018_pm)} post_v018_pm_go={len(post_v018_pm_go)}")
    print(
        f"post_v019_am_checks={len(post_v019_am)} post_v019_am_go={len(post_v019_am_go)}"
    )
    print(
        f"post_v019_pm_checks={len(post_v019_pm)} post_v019_pm_go={len(post_v019_pm_go)}"
    )
    print(
        f"post_v020_am_checks={len(post_v020_am)} post_v020_am_go={len(post_v020_am_go)}"
    )
    print(
        f"post_v020_pm_checks={len(post_v020_pm)} post_v020_pm_go={len(post_v020_pm_go)}"
    )
    print(f"go_1h_ok={go_by_h['1']}")
    print(f"go_6h_ok={go_by_h['6']}")
    print(f"go_24h_ok={go_by_h['24']}")
    print(f"go_72h_ok={go_by_h['72']}")
    print(f"go_post_v019_am_1h={go_post_v019_am['1']}")
    print(f"go_post_v019_am_24h={go_post_v019_am['24']}")
    print(f"go_pre_v019_am_1h={go_pre_v019_am['1']}")
    print(f"go_post_v019_pm_1h={go_post_v019_pm['1']}")
    print(f"go_post_v019_pm_24h={go_post_v019_pm['24']}")
    print(f"go_pre_v019_pm_1h={go_pre_v019_pm['1']}")
    print(f"go_post_v020_am_1h={go_post_v020_am['1']}")
    print(f"go_post_v020_am_24h={go_post_v020_am['24']}")
    print(f"go_pre_v020_am_1h={go_pre_v020_am['1']}")
    print(f"go_post_v020_pm_1h={go_post_v020_pm['1']}")
    print(f"go_post_v020_pm_24h={go_post_v020_pm['24']}")
    print(f"go_pre_v020_pm_1h={go_pre_v020_pm['1']}")
    print(f"oos_baseline_1h={oos_base_1h}")
    print(f"go_longest={go_longest}")
    print(f"ran_2x_n={len(ran_2x)} rugged_n={len(rugged)} fell90_n={len(fell_90)}")
    print(f"n_prior={n_prior} n_new={n_new} cumulative={cumulative}")
    print(f"best_partial0={best}")
    focus_holdup = [
        "max_order_pct_5",
        "max_order_pct_5_holders_20",
        "sell_sim_5_order_5",
        "sell_sim_5_order_5_holders_20",
        "holders_top10_20",
        "max_order_pct_5_impact_1",
        "max_order_pct_4",
        "holders_near_miss_30_to_31",
        *sorted(new_v019_pm_names),
        *sorted(new_v020_names),
        *sorted(new_v020_pm_names),
    ]
    print("focus_oos_holdup_post_v020_pm:")
    for name in focus_holdup:
        full = next((r for r in all_full if r["name"] == name), None)
        oos = oos_by_name.get(name, {})
        if full is None:
            print(f"  {name}: missing")
            continue
        print(
            f"  {name}: full n={full['n_1h']} med={full['median_pct_1h']} "
            f"d={full['delta_median_vs_baseline_1h']} "
            f"oos n={oos.get('n_1h')} med={oos.get('median_pct_1h')} "
            f"d={oos.get('delta_median_vs_baseline_1h')}"
        )
    print("am_promising_holdup:")
    for x in am_hold:
        if x["promising_in_am"]:
            print(
                f"  {x['name']}: am_d={x['am_delta_median_1h']} "
                f"oos_d={x['oos_delta_median_1h']} held={x['held_oos_post_am']}"
            )
    print("pm_promising_holdup:")
    for x in pm_hold:
        if x["promising_in_pm"]:
            print(
                f"  {x['name']}: pm_d={x['pm_delta_median_1h']} "
                f"oos_d={x['oos_delta_median_1h']} held={x['held_oos_post_am']}"
            )
    print("am_new_holdup:")
    for x in am_new_hold:
        if x["promising_in_am_full"]:
            print(
                f"  {x['name']}: am_d={x['am_full_delta_median_1h']} "
                f"oos_d={x['oos_delta_median_1h']} held={x['held_oos_post_am']}"
            )
    print("new_v019_pm_remeasure:")
    for name in sorted(new_v019_pm_names):
        full = next(r for r in all_full if r["name"] == name)
        oos = next(r for r in all_oos if r["name"] == name)
        print(
            f"  {name}: full n={full['n_1h']} med={full['median_pct_1h']} "
            f"d={full['delta_median_vs_baseline_1h']} partial={full.get('partial_promotions')} "
            f"oos n={oos['n_1h']} med={oos['median_pct_1h']} d={oos['delta_median_vs_baseline_1h']}"
        )
    print("new_v020_am_remeasure:")
    for name in sorted(new_v020_names):
        full = next(r for r in all_full if r["name"] == name)
        oos = next(r for r in all_oos if r["name"] == name)
        print(
            f"  {name}: full n={full['n_1h']} med={full['median_pct_1h']} "
            f"d={full['delta_median_vs_baseline_1h']} partial={full.get('partial_promotions')} "
            f"oos n={oos['n_1h']} med={oos['median_pct_1h']} d={oos['delta_median_vs_baseline_1h']}"
        )
    print("new_v020_pm_remeasure:")
    for name in sorted(new_v020_pm_names):
        full = next(r for r in all_full if r["name"] == name)
        oos = next(r for r in all_oos if r["name"] == name)
        print(
            f"  {name}: full n={full['n_1h']} med={full['median_pct_1h']} "
            f"d={full['delta_median_vs_baseline_1h']} partial={full.get('partial_promotions')} "
            f"oos n={oos['n_1h']} med={oos['median_pct_1h']} d={oos['delta_median_vs_baseline_1h']}"
        )
    print("new_v021_am:")
    for name in sorted(new_v021_names):
        full = next(r for r in all_full if r["name"] == name)
        oos = next(r for r in all_oos if r["name"] == name)
        print(
            f"  {name}: full n={full['n_1h']} med={full['median_pct_1h']} "
            f"d={full['delta_median_vs_baseline_1h']} partial={full.get('partial_promotions')} "
            f"oos n={oos['n_1h']} med={oos['median_pct_1h']} d={oos['delta_median_vs_baseline_1h']}"
        )
    print("H8", h8["headline"])
    print("H10", h10.get("status"), h10.get("headline"))
    print("H5", h5.get("status"), h5.get("headline"))
    print("H13", h13.get("status"), h13.get("headline"))
    if h12 is not None:
        print("H12", h12.get("status"), h12.get("verdict") or h12.get("headline"))
    if h9 is not None:
        print("H9", h9.get("status"), h9.get("verdict") or h9.get("headline"))
    print("H1 headline", h1["headline"])
    print(
        "H2",
        {
            k: h2[k]
            for k in (
                "n_go_with_peers",
                "go_1h_median_pct",
                "null_1h_median_pct",
                "go_minus_null_median_pp",
                "paired_beat_rate_pct",
                "perm_p_one_sided_go_better",
            )
            if k in h2
        },
    )
    print("H2 post_v019_am_slice", h2.get("post_v019_am_slice"))
    print("H2 post_v019_pm_slice", h2.get("post_v019_pm_slice"))
    print("H2 post_v020_am_slice", h2.get("post_v020_am_slice"))
    print("H2 post_v020_pm_slice", h2.get("post_v020_pm_slice"))
    print("H16", "tested" if (HERE / "h16_results.json").exists() else "queued")
    print("H18", "tested" if (HERE / "h18_results.json").exists() else "queued")
    print(
        "wrote summary.json hypotheses.json funnel.csv outcomes.csv "
        "variants.csv variants_oos.csv TWEAKS.md"
    )


if __name__ == "__main__":
    main()
