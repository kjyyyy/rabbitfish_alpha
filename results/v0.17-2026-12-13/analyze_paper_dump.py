#!/usr/bin/env python3
"""Recompute grok-preflight paper metrics from the committed SQLite dump.

Source of truth: sources/paper-db-dump.sql (PM harvest; not the bot status report).
AM snapshot for comparison / OOS split: sources/paper-db-dump-am.sql
  (max check ts 2026-12-13T09:17:19.585275+00:00).

Usage (from this folder):
  python3 analyze_paper_dump.py

Writes summary.json, funnel.csv, outcomes.csv, variants.csv, variants_oos.csv
into this folder, and refreshes ../../TWEAKS.md (cumulative ledger).
"""

from __future__ import annotations

import csv
import hashlib
import json
import sqlite3
import statistics
import tempfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

HERE = Path(__file__).resolve().parent
DUMP = HERE / "sources" / "paper-db-dump.sql"
DUMP_AM = HERE / "sources" / "paper-db-dump-am.sql"
TWEAKS_MD = HERE.parent / "TWEAKS.md"
VERSION = "v0.17-2026-12-13"
HARVEST = "PM"
AM_MAX_CHECK_TS = datetime.fromisoformat("2026-12-13T09:17:19.585275+00:00").timestamp()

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

# Live Limits inferred from dump reject reasons / backtest docs (and GO pass bands).
BASE_LIMITS = {
    "sell_sim_max_loss_pct": 10.0,
    "max_order_pct_of_pool": 2.0,
    "holders_top10_pct": 30.0,
    "max_chase_pct": 15.0,
    "max_impact_pct": 3.0,
}

# AM in-sample 1h medians (from sources/variants-am.csv / PR #2) for OOS comparison.
AM_VARIANT_1H = {
    "baseline_live_limits": {"n_1h": 25, "median_pct_1h": -22.9, "total_pnl_sol_1h": -0.4537},
    "ignore_gate_1_authority": {"n_1h": 25, "median_pct_1h": -22.9, "total_pnl_sol_1h": -0.4537},
    "ignore_gate_2_sell_sim": {"n_1h": 27, "median_pct_1h": -24.6, "total_pnl_sol_1h": -0.553663},
    "ignore_gate_3_liquidity": {"n_1h": 113, "median_pct_1h": -4.3, "total_pnl_sol_1h": -1.110252},
    "ignore_gate_4_holders": {"n_1h": 37, "median_pct_1h": -24.6, "total_pnl_sol_1h": -0.705323},
    "ignore_gate_5_creator": {"n_1h": 25, "median_pct_1h": -22.9, "total_pnl_sol_1h": -0.4537},
    "ignore_gate_6_chase_impact": {"n_1h": 29, "median_pct_1h": -24.6, "total_pnl_sol_1h": -0.551575},
    "ignore_gate_7_freshness": {"n_1h": 25, "median_pct_1h": -22.9, "total_pnl_sol_1h": -0.4537},
    "sell_sim_max_loss_5": {"n_1h": 24, "median_pct_1h": -22.7, "total_pnl_sol_1h": -0.420817},
    "sell_sim_max_loss_10": {"n_1h": 25, "median_pct_1h": -22.9, "total_pnl_sol_1h": -0.4537},
    "sell_sim_max_loss_15": {"n_1h": 25, "median_pct_1h": -22.9, "total_pnl_sol_1h": -0.4537},
    "sell_sim_max_loss_20": {"n_1h": 25, "median_pct_1h": -22.9, "total_pnl_sol_1h": -0.4537},
    "max_order_pct_1": {"n_1h": 18, "median_pct_1h": -45.9, "total_pnl_sol_1h": -0.39786},
    "max_order_pct_2": {"n_1h": 25, "median_pct_1h": -22.9, "total_pnl_sol_1h": -0.4537},
    "max_order_pct_3": {"n_1h": 30, "median_pct_1h": -20.8, "total_pnl_sol_1h": -0.326144},
    "max_order_pct_5": {"n_1h": 38, "median_pct_1h": -16.4, "total_pnl_sol_1h": -0.354251},
    "holders_top10_20": {"n_1h": 7, "median_pct_1h": -20.3, "total_pnl_sol_1h": -0.082464},
    "holders_top10_30": {"n_1h": 25, "median_pct_1h": -22.9, "total_pnl_sol_1h": -0.4537},
    "holders_top10_40": {"n_1h": 34, "median_pct_1h": -31.2, "total_pnl_sol_1h": -0.650463},
    "holders_top10_50": {"n_1h": 34, "median_pct_1h": -31.2, "total_pnl_sol_1h": -0.650463},
    "max_impact_pct_1": {"n_1h": 13, "median_pct_1h": -17.9, "total_pnl_sol_1h": -0.186832},
    "max_impact_pct_3": {"n_1h": 25, "median_pct_1h": -22.9, "total_pnl_sol_1h": -0.4537},
    "max_impact_pct_5": {"n_1h": 27, "median_pct_1h": -22.9, "total_pnl_sol_1h": -0.493094},
    "max_impact_pct_8": {"n_1h": 28, "median_pct_1h": -23.8, "total_pnl_sol_1h": -0.512674},
    "max_chase_pct_5": {"n_1h": 25, "median_pct_1h": -22.9, "total_pnl_sol_1h": -0.4537},
    "max_chase_pct_10": {"n_1h": 25, "median_pct_1h": -22.9, "total_pnl_sol_1h": -0.4537},
    "max_chase_pct_15": {"n_1h": 25, "median_pct_1h": -22.9, "total_pnl_sol_1h": -0.4537},
    "max_chase_pct_25": {"n_1h": 25, "median_pct_1h": -22.9, "total_pnl_sol_1h": -0.4537},
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_db(dump: Path) -> sqlite3.Connection:
    tmp = tempfile.NamedTemporaryFile(prefix="paper_v017_", suffix=".db", delete=False)
    tmp.close()
    con = sqlite3.connect(tmp.name)
    con.row_factory = sqlite3.Row
    with dump.open() as f:
        con.executescript(f.read())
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
    if pnls:
        out["total_pnl_sol"] = round(sum(pnls), 6)
    else:
        out["total_pnl_sol"] = None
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
    """Return (ret_pct, pnl_sol, handling_tag)."""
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
    """True when failure is not a numeric-threshold miss (cannot be replayed by relaxing caps)."""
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
    """True if recorded numeric metrics would fail under limits."""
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
    """Replay recorded gate metrics under alternate limits / ignored gates."""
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
    """Per mint, use the longest priced ok horizon among `horizons`."""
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
    """Post-entry exit rules using recorded 1h/6h Jupiter quotes (GO set only).

    Rules are counterfactual on quotes already observed — not live path-dependent exits.
    """
    rets: list[float] = []
    pnls: list[float] = []
    exits: Counter[str] = Counter()

    for c in checks:
        o1 = om.get(c.mint, {}).get(1)
        o6 = om.get(c.mint, {}).get(6)
        r1 = ret_pnl(c, o1, dead_as_m100=False) if o1 else (None, None, "missing")
        r6 = ret_pnl(c, o6, dead_as_m100=False) if o6 else (None, None, "missing")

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
            # Sensitivity: treat 1h dead as -100%; else use 1h ok.
            if o1 and o1["status"] == "dead":
                chosen_ret = -100.0
                exit_tag = "dead_m100"
            elif r1[2] == "ok":
                chosen_ret = r1[0]
                exit_tag = "1h"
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


def write_tweaks_md(
    am_rows: list[dict[str, Any]],
    full_rows: list[dict[str, Any]],
    oos_rows: list[dict[str, Any]],
    new_rows: list[dict[str, Any]],
    *,
    n_am_trials: int,
    n_new_trials: int,
    cumulative_trials: int,
) -> None:
    """Cumulative ledger of every variant ever tried across harvests."""
    oos_by = {r["name"]: r for r in oos_rows}
    full_by = {r["name"]: r for r in full_rows}

    lines: list[str] = []
    lines.append("# Gate / strategy tweak ledger (grok-preflight paper)")
    lines.append("")
    lines.append("*Research ledger, not advice. Nothing here places orders.*")
    lines.append("")
    lines.append(
        "Every threshold / ignore-gate / exit / sizing idea tried against recorded "
        "`gates_json` + Jupiter outcome quotes. **Cumulative distinct trials: "
        f"{cumulative_trials}** ({n_am_trials} AM gate/threshold variants in v0.17 AM, "
        f"+ {n_new_trials} new PM ideas). Re-measuring an earlier tweak on newer data "
        "is an out-of-sample check, not a new trial."
    )
    lines.append("")
    lines.append("## Multiple-testing caveat")
    lines.append("")
    lines.append(
        f"With **I = {cumulative_trials}** trials on overlapping paper samples, the "
        "expected max Sharpe under pure noise is roughly √(2 log I) "
        f"(≈ {round((2 * __import__('math').log(max(cumulative_trials, 2))) ** 0.5, 2)} "
        "in Sharpe-like units). López de Prado notes ~20 iterations can manufacture a "
        "false edge at conventional significance. **No tweak is promoted** unless it "
        "beats baseline on a pre-registered later window; even then confidence stays low "
        "while n is tens of GO positions, fees/slippage are incomplete, and memecoin "
        "Jupiter quotes are unreliable."
    )
    lines.append("")
    lines.append("## How to read columns")
    lines.append("")
    lines.append("| Column | Meaning |")
    lines.append("|---|---|")
    lines.append("| AM 1h | In-sample on AM dump (max check 09:17 UTC) |")
    lines.append(
        "| PM full 1h | Same variant on the full PM dump (all checks through ~21:45 UTC) |"
    )
    lines.append(
        "| OOS NEW 1h | Checks with `ts` **after** AM max only (true post-AM sample) |"
    )
    lines.append(
        "| Held OOS? | Did Δ median vs NEW baseline stay ≥ 0 when AM Δ median was > 0? |"
    )
    lines.append("")
    lines.append("Primary cell: 1h `ok` only (pending/dead/no_position excluded from n).")
    lines.append("Variant PnL standardised to **0.05 SOL** notional.")
    lines.append("")
    lines.append("## AM cohort (28 variants from v0.17 AM harvest)")
    lines.append("")
    lines.append(
        "| variant | AM n | AM med% | AM Δmed | PM full n | PM full med% | "
        "OOS n | OOS med% | OOS Δmed vs NEW baseline | held_oos |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|---|")

    new_base = oos_by.get("baseline_live_limits", {})
    new_base_med = new_base.get("median_pct_1h")

    for r in am_rows:
        name = r["name"]
        am = AM_VARIANT_1H.get(name, {})
        full = full_by.get(name, {})
        oos = oos_by.get(name, {})
        am_med = am.get("median_pct_1h")
        am_base = AM_VARIANT_1H["baseline_live_limits"]["median_pct_1h"]
        am_d = None if am_med is None else round(am_med - am_base, 1)
        oos_med = oos.get("median_pct_1h")
        oos_d = oos.get("delta_median_vs_baseline_1h")
        held = "n/a"
        if name == "baseline_live_limits":
            held = "—"
        elif am_d is not None and am_d > 0 and oos_d is not None:
            held = "yes" if oos_d >= 0 else "no"
        elif am_d is not None and am_d <= 0:
            held = "was_not_better_AM"
        lines.append(
            f"| `{name}` | {am.get('n_1h')} | {am_med} | {am_d} | "
            f"{full.get('n_1h')} | {full.get('median_pct_1h')} | "
            f"{oos.get('n_1h')} | {oos_med} | {oos_d} | {held} |"
        )

    lines.append("")
    lines.append("## New PM ideas (first tried on this harvest)")
    lines.append("")
    lines.append(
        "The NEW column for these rows is a **same-day cohort split**, not a discovery "
        "holdout — these ideas were invented with the PM dump visible. True OOS for them "
        "requires a later harvest."
    )
    lines.append("")
    lines.append(
        "| variant | family | rationale / source | full n | full med% | "
        "full Δmed | OOS n | OOS med% | OOS Δmed | notes |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|---|")

    rationales = {
        "exit_always_1h": (
            "exit",
            "Holding-horizon choice: mark-to-market at +1h only "
            "(memecoin half-life often < few hours; cf. graduates backtest 1h vs 24h decay).",
            "Compare to baseline 1h cell (identical selection).",
        ),
        "exit_always_6h": (
            "exit",
            "Holding-horizon choice: prefer +6h quote when present else +1h.",
            "Tests whether waiting helps on this book.",
        ),
        "exit_prefer_longest_1h6h": (
            "exit",
            "Bot-style longest elapsed among 1h/6h on the GO book.",
            "Same selection as baseline; different exit mark.",
        ),
        "exit_tp20_sl40_else_6h": (
            "exit",
            "Take-profit +20% / stop −40% at 1h using available quote; else hold to 6h. "
            "Classic discretionary exit scaffolding; not path-dependent intrabar.",
            "Counterfactual on discrete Jupiter prints only.",
        ),
        "exit_sl50_else_6h": (
            "exit",
            "Stop −50% at 1h else hold to 6h — cut left-tail early.",
            "Inspired by large left-tail in memecoin returns (backtest fell-90% ~70%).",
        ),
        "exit_tp10_else_6h": (
            "exit",
            "Take +10% at 1h else hold to 6h — bank small winners in a negative-drift book.",
            "Symmetric to stop idea; low bar given negative median.",
        ),
        "exit_dead_1h_as_m100": (
            "exit_sensitivity",
            "Treat 1h `dead` (no Jupiter sell route) as −100% on the GO book.",
            "Honest dead handling; primary cells still exclude dead.",
        ),
        "size_half_0.025": (
            "sizing",
            "Halve paper notional to 0.025 SOL (percent returns unchanged; PnL scales).",
            "Risk budget / Kelly-style smaller bets under uncertainty.",
        ),
        "dexscreener_source_only": (
            "source_filter",
            "Keep only DexScreener-profile GOs / promotions. Bot finding: RugCheck new "
            "is mostly Jupiter NO_ROUTES (INSIGHTS.md).",
            "Selection filter on recorded source, not a gate threshold.",
        ),
        "max_order_pct_5_impact_1": (
            "combo_threshold",
            "Combine AM median leader (order cap 5%) with AM runner-up flavour "
            "(impact ≤ 1%).",
            "First combo try — counts as a new trial.",
        ),
        "max_order_pct_5_holders_20": (
            "combo_threshold",
            "Looser order cap + tighter holder concentration (liquidity vs insider risk).",
            "From AM: holders_top10_20 had better median but tiny n=7.",
        ),
        "max_order_pct_3_impact_1": (
            "combo_threshold",
            "Milder order relaxation (3%) with tight impact.",
            "Less aggressive than order=5 combo.",
        ),
        "sell_sim_5_order_5": (
            "combo_threshold",
            "Tighter round-trip loss cap (5%) with looser order cap (5%).",
            "Trade sell-sim strictness for more depth tolerance.",
        ),
        "tight_order1_impact1_holders20": (
            "combo_threshold",
            "Very tight liquidity + impact + holders bundle.",
            "Safety-first stack; expect fewer GOs.",
        ),
    }

    for r in new_rows:
        name = r["name"]
        fam, rationale, note = rationales.get(name, ("other", "", ""))
        oos = oos_by.get(name, {})
        # For exit rules evaluated on GO set, OOS uses NEW GO subset via same name in oos_rows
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
        "the OOS NEW window, (2) n_OOS is not trivially smaller in a way that selects "
        "away the left tail without a mechanism, (3) partial ignore-gate promotions are "
        "excluded, and (4) the cumulative trial count is disclosed. Even then confidence "
        "is **low** until 24h/72h outcomes exist and a later harvest replicates."
    )
    lines.append("")
    lines.append(
        f"Generated by `{VERSION}` / `{HARVEST}` via `analyze_paper_dump.py`. "
        f"Baseline NEW median (OOS): **{new_base_med}**%."
    )
    lines.append("")
    TWEAKS_MD.write_text("\n".join(lines))


def main() -> None:
    if not DUMP.exists():
        raise SystemExit(f"missing dump: {DUMP}")
    digest = sha256_file(DUMP)
    digest_am = sha256_file(DUMP_AM) if DUMP_AM.exists() else None
    con = load_db(DUMP)
    checks = parse_checks(con)
    om = outcome_map(con)
    signals = list(con.execute("SELECT mint, source, detected_at FROM signals"))
    source_by_mint = {r["mint"]: r["source"] for r in signals}

    go = [c for c in checks if c.category == "go" or c.go == 1]
    reject = [c for c in checks if c.category == "reject"]
    infra = [c for c in checks if c.category == "infra"]
    judged = len(go) + len(reject)

    # AM vs NEW split on check timestamp (AM dump max_check_ts).
    am_checks = [c for c in checks if c.ts <= AM_MAX_CHECK_TS + 1e-3]
    new_checks = [c for c in checks if c.ts > AM_MAX_CHECK_TS + 1e-3]
    am_go = [c for c in go if c.ts <= AM_MAX_CHECK_TS + 1e-3]
    new_go = [c for c in go if c.ts > AM_MAX_CHECK_TS + 1e-3]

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
    go_am_by_h = {
        str(h): collect_cell(am_go, om, h, dead_as_m100=False) for h in HORIZONS
    }
    go_new_by_h = {
        str(h): collect_cell(new_go, om, h, dead_as_m100=False) for h in HORIZONS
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
                    }
        if best:
            ran_2x.append(best)
    ran_2x_by_gate = Counter(x["failed_gate"] for x in ran_2x)

    fell_90 = []
    for c in go:
        for h in HORIZONS:
            o = om.get(c.mint, {}).get(h)
            ret, _, tag = ret_pnl(c, o, dead_as_m100=False) if o else (None, None, "missing")
            if tag == "ok" and ret is not None and ret <= -90.0:
                fell_90.append({"mint": c.mint, "horizon_h": h, "ret_pct": round(ret, 1)})
                break

    # Passed-then-rugged: GO then dead OR ok ret <= -90 at any priced horizon.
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
    dead_reject = sum(
        1
        for c in reject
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
            ]
            partial = sum(
                1
                for c in selected
                if c.category == "reject"
                and c.failed_gate
                and c.failed_gate.replace("_recheck", "") in ignore
            )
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

    def build_am_cohort(pool: list[Check], *, label_baseline_go: list[Check] | None) -> list[dict[str, Any]]:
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
            # Use raw size for baseline GO PnL to match paper book (0.05 observed).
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
                    f"Treat recorded failures of {gate} as passes. Later gates often did not run — partial.",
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
                    "Replay round_trip_loss_pct vs alternate cap; hard no-route rejects stay out.",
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
                    "Replay order_pct_of_pool vs alternate cap; LP/no-pool hard fails stay out.",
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
                    "Replay impact_pct vs alternate cap (chase cap held at 15%).",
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
                    "Replay chase_pct vs alternate cap (impact cap held at 3%).",
                    pool,
                    first_tried="v0.17-AM",
                    family="threshold",
                )
            )
        return variants

    def build_new_ideas(
        pool: list[Check],
        go_pool: list[Check],
        base_1h_for_delta: dict[str, Any],
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Return (gate_like_variants, exit_rule_comparison_rows)."""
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

        add_combo("max_order_pct_5_impact_1", max_order_pct_of_pool=5.0, max_impact_pct=1.0)
        add_combo(
            "max_order_pct_5_holders_20",
            max_order_pct_of_pool=5.0,
            holders_top10_pct=20.0,
        )
        add_combo("max_order_pct_3_impact_1", max_order_pct_of_pool=3.0, max_impact_pct=1.0)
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

        # DexScreener-only: recorded GOs from that source (plus reject promotions that
        # would pass under live limits — but we only keep dexscreener mints).
        def dex_only(c: Check) -> bool:
            return source_by_mint.get(c.mint) == "dexscreener_profiles"

        variants.append(
            eval_gate_variant(
                "dexscreener_source_only",
                baseline_limits,
                set(),
                "Source filter: DexScreener profiles only (RugCheck mostly no-route).",
                pool,
                first_tried="v0.17-PM",
                family="source_filter",
                source_filter=dex_only,
                force_go=[c for c in go_pool if dex_only(c)],
            )
        )

        # Size half: same GO selection, PnL at 0.025 notional; report via synthetic metrics.
        half = {
            "name": "size_half_0.025",
            "family": "sizing",
            "first_tried": "v0.17-PM",
            "n_go": len(go_pool),
            "n_promoted_reject_partial": 0,
            "limits": baseline_limits,
            "ignore_gates": [],
            "notes": "Same GO set; PnL at 0.025 SOL notional (percent returns unchanged).",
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
            # Fabricate 1h-shaped comparison: treat exit mark as the "1h" cell for ledger.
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

    # Full-sample AM cohort + new ideas
    full_am_variants = build_am_cohort(checks, label_baseline_go=go)
    full_base_1h = full_am_variants[0]["by_horizon"]["1"]
    full_new_variants, full_exit_rows = build_new_ideas(checks, go, full_base_1h)

    # OOS NEW-only
    oos_am_variants = build_am_cohort(new_checks, label_baseline_go=new_go)
    oos_base_1h = oos_am_variants[0]["by_horizon"]["1"]
    # Standardise OOS baseline metrics with notional for fair delta vs variants
    oos_base_1h_std = collect_cell(
        new_go, om, 1, dead_as_m100=False, pnl_notional_sol=0.05
    )
    oos_base_6h_std = collect_cell(
        new_go, om, 6, dead_as_m100=False, pnl_notional_sol=0.05
    )
    oos_am_variants[0]["by_horizon"]["1"] = oos_base_1h_std
    oos_am_variants[0]["by_horizon"]["6"] = oos_base_6h_std
    oos_base_1h = oos_base_1h_std
    oos_new_variants, oos_exit_rows = build_new_ideas(new_checks, new_go, oos_base_1h)

    def comps(variants: list[dict[str, Any]], base_1h: dict[str, Any]) -> list[dict[str, Any]]:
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

    full_am_comps = comps(full_am_variants, full_base_1h)
    full_new_comps = comps(full_new_variants, full_base_1h) + full_exit_rows
    oos_am_comps = comps(oos_am_variants, oos_base_1h)
    oos_new_comps = comps(oos_new_variants, oos_base_1h) + oos_exit_rows

    all_full_comps = full_am_comps + full_new_comps
    all_oos_comps = oos_am_comps + oos_new_comps

    # Best honest (partial=0) on full sample among ALL variants that have a 1h cell
    # Exit rules use fabricated 1h cell — include them but flag family.
    eligible = [
        c
        for c in all_full_comps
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

    # OOS hold-up for AM promising (AM Δmed > 0, partial 0)
    oos_hold: list[dict[str, Any]] = []
    oos_by_name = {r["name"]: r for r in oos_am_comps}
    am_base_med = AM_VARIANT_1H["baseline_live_limits"]["median_pct_1h"]
    for name, am in AM_VARIANT_1H.items():
        if name == "baseline_live_limits":
            continue
        am_d = round(am["median_pct_1h"] - am_base_med, 1)
        oos = oos_by_name.get(name, {})
        oos_d = oos.get("delta_median_vs_baseline_1h")
        promising_am = am_d > 0
        held = None
        if promising_am and oos_d is not None:
            held = oos_d >= 0
        oos_hold.append(
            {
                "name": name,
                "am_median_pct_1h": am["median_pct_1h"],
                "am_delta_median_1h": am_d,
                "am_n_1h": am["n_1h"],
                "oos_n_1h": oos.get("n_1h"),
                "oos_median_pct_1h": oos.get("median_pct_1h"),
                "oos_delta_median_1h": oos_d,
                "promising_in_am": promising_am,
                "held_oos": held,
            }
        )

    n_am_trials = 28  # including baseline as one of the 28 recorded AM variants
    n_new_trials = len(full_new_comps)
    cumulative_trials = n_am_trials + n_new_trials

    # Bot report (still the AM cut — PM bot report not attached)
    bot_report = {
        "source": "sources/paper-report-2026-12-13.txt (AM cut; also paper-report-2026-12-13-am.txt)",
        "coins_checked": 261,
        "go": 25,
        "rejected": 226,
        "infra_failures": 10,
        "go_rate_pct_of_judged": 10.0,
        "paper_pnl": {
            "positions_with_outcome": 20,
            "total_sol": -0.399333,
            "win_rate_pct": 10.0,
            "median_pct": -27.7,
            "worst_pct": -90.3,
        },
        "note": (
            "Bot status report attached with this harvest is still the AM (~09:00 GMT) cut. "
            "PM dump (max_check_ts ~21:45 UTC) is authoritative for this folder update."
        ),
    }

    am_snapshot_note = {
        "am_dump": "sources/paper-db-dump-am.sql",
        "am_sha256": digest_am,
        "am_max_check_ts_utc": "2026-12-13T09:17:19.585275+00:00",
        "am_funnel": {"coins_checked": 266, "go": 27, "rejected": 228, "infra": 11},
        "am_go_1h_ok_at_am_time": {
            "n": 25,
            "median_pct": -22.9,
            "win_rate_pct": 8.0,
            "total_pnl_sol": -0.4537,
        },
        "am_go_outcomes_remeasured_on_pm_quotes": go_am_by_h,
        "new_checks_since_am": len(new_checks),
        "new_go_since_am": len(new_go),
    }

    summary = {
        "version": VERSION,
        "harvest": HARVEST,
        "title": "grok-preflight paper trading — PM harvest (~22.5h)",
        "claim_tier": None,
        "evidence_of_alpha": False,
        "market": "solana_memecoin",
        "mode": "paper",
        "strategy": "grok-preflight_7_gate_go_nogo",
        "snapshot": {
            "source_of_truth": "sources/paper-db-dump.sql",
            "sha256": digest,
            "max_check_ts_utc": max_ts_iso,
            "min_check_ts_utc": min_ts_iso,
            "note": (
                "PM dump taken ~21:45 UK on 2026-12-13. Updates v0.17 folder in place "
                "(same calendar day as AM harvest). AM dump preserved as "
                "sources/paper-db-dump-am.sql for comparison and OOS split."
            ),
        },
        "am_comparison": am_snapshot_note,
        "handling_rules": {
            "ok": "Included in primary return cells: ret_pct=100*(value_sol-size_sol)/size_sol.",
            "pending": "Excluded from n and from return stats (horizon not elapsed / not priced).",
            "dead": (
                "Counted in dead_count and in passed-then-rugged when on a GO mint. "
                "Excluded from primary ok-only stats; sensitivity treats dead as -100% / -size_sol. "
                "Dead = Jupiter returned no sell route at that horizon (not a priced near-zero)."
            ),
            "no_position": "Excluded (no paper position for that mint/horizon).",
            "reject_size_sol": (
                "Reject rows carry size_sol=0.1 counterfactual notional in this dump; GO rows "
                "are 0.05 SOL (creator-history half). Multiples use each row's own size_sol."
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
            "dead_rows_on_reject_mints": dead_reject,
            "horizons_h": list(HORIZONS),
        },
        "go_outcomes": {
            "by_horizon_ok_only": go_by_h,
            "by_horizon_dead_as_minus_100": go_by_h_dead100,
            "longest_elapsed_ok_only": go_longest,
            "am_cohort_remeasured": go_am_by_h,
            "new_since_am": go_new_by_h,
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
                "outcomes_pending": status_totals.get("pending", 0),
                "go_longest_elapsed": go_longest,
                "go_1h_ok_only": go_by_h["1"],
            },
        },
        "variants": {
            "n_am_variants": n_am_trials,
            "n_new_pm_variants": n_new_trials,
            "cumulative_distinct_trials": cumulative_trials,
            "baseline_name": "baseline_live_limits",
            "multiple_testing_warning": (
                f"Cumulative distinct trials = {cumulative_trials} "
                f"({n_am_trials} AM + {n_new_trials} new PM). "
                "Any in-sample 'best' on the full PM dump mixes discovery and confirmation. "
                "OOS = checks with ts after AM max_check_ts only. "
                "Ignore-gate variants remain partial. Do not promote without OOS hold-up."
            ),
            "comparisons_1h_full": all_full_comps,
            "comparisons_1h_oos_new": all_oos_comps,
            "am_promising_oos_holdup": oos_hold,
            "best_partial0_full_sample": best,
            "details_full_am_cohort": full_am_variants,
            "details_full_new": full_new_variants,
            "exit_rules_full": full_exit_rows,
        },
        "external_backtest_summary": {
            "source_md": "sources/backtest-2026-12-13-RESULTS.md",
            "source_json": "sources/backtest-2026-12-13-results.json",
            "coins_csv": "sources/pumpfun_graduates__last7d.coins.csv",
            "relation": (
                "Point-in-time pumpfun_graduates historical backtest (not this paper.db). "
                "Sell-sim and holders unavailable PIT (assumed pass). Prior that GO medians "
                "are deeply negative at 24h; not a substitute for paper outcomes."
            ),
            "headline_24h": {
                "run": "pumpfun_graduates__last7d",
                "go_n": 20,
                "go_median_pct": -95.0,
                "all_median_pct": -95.0,
                "go_fell_90_pct": 70.0,
                "dsr_24h_go": 0.0,
            },
        },
        "alphalab_package_version": "0.15.1",
        "alphalab_code_changed": False,
        "repro": {
            "script": "analyze_paper_dump.py",
            "command": "python3 analyze_paper_dump.py",
        },
    }

    (HERE / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=False) + "\n")

    snap = max_ts_iso.replace("+00:00", "Z")
    funnel_rows = [
        ["snapshot_utc", "metric", "gate", "source", "count", "note"],
        [snap, "coins_checked", "", "", len(checks), "from paper-db-dump.sql checks"],
        [snap, "go", "", "", len(go), ""],
        [snap, "rejected", "", "", len(reject), "category=reject"],
        [snap, "infra_failures", "", "", len(infra), "category=infra; excluded from gate reject stats"],
        [snap, "go_rate_pct_of_judged", "", "", pct(len(go), judged), "100*go/(go+rejected)"],
        [snap, "am_coins_checked", "", "", len(am_checks), "ts <= AM max_check_ts"],
        [snap, "new_coins_checked", "", "", len(new_checks), "ts > AM max_check_ts"],
        [snap, "am_go", "", "", len(am_go), ""],
        [snap, "new_go", "", "", len(new_go), ""],
    ]
    for g, n in sorted(nogo.items(), key=lambda x: (-x[1], x[0])):
        funnel_rows.append([snap, "nogo", g or "", "", n, ""])
    for g, n in sorted(infra_by.items(), key=lambda x: (-x[1], x[0])):
        funnel_rows.append([snap, "infra", g or "", "", n, ""])
    funnel_rows.append(
        [snap, "sell_sim_no_routes", "2_sell_sim", "rugcheck_new", no_routes_rugcheck, "jupiter NO_ROUTES_FOUND"]
    )
    for src, n in sorted(signals_by_source.items()):
        funnel_rows.append([snap, "signals", "", src, n, ""])
    for src, cats in sorted(checks_by_source.items()):
        for cat, n in sorted(cats.items()):
            funnel_rows.append([snap, f"checks_{cat}", "", src, n, ""])
    for st, n in sorted(status_totals.items()):
        funnel_rows.append([snap, f"outcomes_{st}", "", "", n, ""])
    for h, stmap in status_by_h.items():
        for st, n in sorted(stmap.items()):
            funnel_rows.append([snap, f"outcomes_{h}h_{st}", "", "", n, ""])
    funnel_rows.append([snap, "go_1h_ok_n", "", "", go_by_h["1"]["n"], "primary cell"])
    funnel_rows.append([snap, "go_1h_ok_median_pct", "", "", go_by_h["1"]["median_pct"], ""])
    funnel_rows.append([snap, "go_1h_ok_win_rate_pct", "", "", go_by_h["1"]["win_rate_pct"], ""])
    funnel_rows.append([snap, "go_1h_ok_total_pnl_sol", "", "", go_by_h["1"]["total_pnl_sol"], ""])
    funnel_rows.append([snap, "go_6h_ok_n", "", "", go_by_h["6"]["n"], ""])
    funnel_rows.append([snap, "go_6h_ok_median_pct", "", "", go_by_h["6"]["median_pct"], ""])
    funnel_rows.append([snap, "go_6h_ok_total_pnl_sol", "", "", go_by_h["6"]["total_pnl_sol"], ""])
    funnel_rows.append([snap, "go_longest_n", "", "", go_longest["n"], "bot-style longest elapsed ok"])
    funnel_rows.append([snap, "go_longest_median_pct", "", "", go_longest["median_pct"], ""])
    funnel_rows.append([snap, "go_longest_total_pnl_sol", "", "", go_longest["total_pnl_sol"], ""])
    funnel_rows.append([snap, "rejected_then_ran_2x", "", "", len(ran_2x), ""])
    funnel_rows.append([snap, "go_then_fell_90pct", "", "", len(fell_90), ""])
    funnel_rows.append([snap, "passed_then_rugged", "", "", len(rugged), "dead or ok<=-90"])
    funnel_rows.append([snap, "cumulative_tweak_trials", "", "", cumulative_trials, ""])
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
            cohort = "am" if c.ts <= AM_MAX_CHECK_TS + 1e-3 else "new"
            for h in HORIZONS:
                o = om.get(c.mint, {}).get(h)
                if not o:
                    w.writerow(
                        [
                            c.mint,
                            c.category,
                            c.failed_gate,
                            source_by_mint.get(c.mint),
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

    write_variant_csv(HERE / "variants.csv", all_full_comps)
    write_variant_csv(HERE / "variants_oos.csv", all_oos_comps)

    write_tweaks_md(
        full_am_comps,
        full_am_comps,
        oos_am_comps + oos_new_comps,
        full_new_comps,
        n_am_trials=n_am_trials,
        n_new_trials=n_new_trials,
        cumulative_trials=cumulative_trials,
    )

    print(f"version={VERSION} harvest={HARVEST}")
    print(f"sha256={digest}")
    print(f"checked={len(checks)} go={len(go)} reject={len(reject)} infra={len(infra)}")
    print(f"am_checks={len(am_checks)} new_checks={len(new_checks)} new_go={len(new_go)}")
    print(f"go_1h_ok={go_by_h['1']}")
    print(f"go_6h_ok={go_by_h['6']}")
    print(f"go_longest={go_longest}")
    print(f"ran_2x={ran_2x}")
    print(f"fell_90={fell_90}")
    print(f"rugged={rugged}")
    print(f"n_am={n_am_trials} n_new={n_new_trials} cumulative={cumulative_trials}")
    print(f"best_partial0={best}")
    promising = [x for x in oos_hold if x["promising_in_am"]]
    print("oos_promising_holdup:")
    for x in promising:
        print(f"  {x['name']}: am_d={x['am_delta_median_1h']} oos_d={x['oos_delta_median_1h']} held={x['held_oos']}")
    print("wrote summary.json funnel.csv outcomes.csv variants.csv variants_oos.csv TWEAKS.md")


if __name__ == "__main__":
    main()
