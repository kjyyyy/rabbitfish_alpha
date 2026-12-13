#!/usr/bin/env python3
"""Recompute grok-preflight paper metrics from the committed SQLite dump.

Source of truth: sources/paper-db-dump.sql (not the bot status report).

Usage (from this folder):
  python3 analyze_paper_dump.py

Writes summary.json, funnel.csv, outcomes.csv, variants.csv into this folder.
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
from typing import Any

HERE = Path(__file__).resolve().parent
DUMP = HERE / "sources" / "paper-db-dump.sql"
VERSION = "v0.17-2026-12-13"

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
        "total_pnl_sol": None,  # filled by caller with real pnls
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


def ret_pnl(check: Check, o: dict[str, Any], *, dead_as_m100: bool) -> tuple[float | None, float | None, str]:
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
        # LP burn/lock, no pool, vault cross-check, DLMM ownership, etc.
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
    """Replay recorded gate metrics under alternate limits / ignored gates.

    Coins that never reached a later gate keep their recorded first failure unless that
    failing gate is ignored or its numeric threshold is relaxed enough to pass.
    """
    failed = check.failed_gate
    if check.category == "infra":
        return False

    if check.go == 1:
        # Demote a recorded GO when a tightening makes a numeric metric fail.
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

    # Rejects: promote only if failing gate is ignored or numeric threshold now passes.
    if check.category != "reject" or not failed:
        return False
    base_failed = failed.replace("_recheck", "")
    if base_failed in ignore_gates:
        return True  # subsequent gates unknown — flagged by caller as partial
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
    """Aggregate returns for a check set.

    If pnl_notional_sol is set, total_pnl_sol is sum(ret/100 * notional) so variant
    comparisons are not distorted by reject rows carrying size_sol=0.1 vs GO 0.05.
    """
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
) -> dict[str, Any]:
    """Bot headline style: per mint, use the longest priced ok horizon."""
    rets: list[float] = []
    pnls: list[float] = []
    horizons_used: Counter[int] = Counter()
    for c in checks:
        chosen = None
        for h in HORIZONS:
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
            pnls.append(pnl)
    out = stats_with_pnl(rets, pnls)
    out["horizons_used"] = {str(k): v for k, v in sorted(horizons_used.items())}
    return out


def main() -> None:
    if not DUMP.exists():
        raise SystemExit(f"missing dump: {DUMP}")
    digest = sha256_file(DUMP)
    con = load_db(DUMP)
    checks = parse_checks(con)
    om = outcome_map(con)
    signals = list(con.execute("SELECT mint, source, detected_at FROM signals"))
    source_by_mint = {r["mint"]: r["source"] for r in signals}

    go = [c for c in checks if c.category == "go" or c.go == 1]
    reject = [c for c in checks if c.category == "reject"]
    infra = [c for c in checks if c.category == "infra"]
    judged = len(go) + len(reject)

    max_ts = max(c.ts for c in checks)
    min_ts = min(c.ts for c in checks)
    max_ts_iso = datetime.fromtimestamp(max_ts, timezone.utc).isoformat()
    min_ts_iso = datetime.fromtimestamp(min_ts, timezone.utc).isoformat()

    nogo = Counter(c.failed_gate for c in reject)
    infra_by = Counter(c.failed_gate for c in infra)

    # Sell-sim no-routes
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

    # Outcome status totals
    status_totals = Counter(
        r["status"] for r in con.execute("SELECT status FROM outcomes")
    )

    # Primary GO metrics: ok-only per horizon (pending/dead/no_position excluded from n)
    go_by_h = {
        str(h): collect_cell(go, om, h, dead_as_m100=False) for h in HORIZONS
    }
    go_by_h_dead100 = {
        str(h): collect_cell(go, om, h, dead_as_m100=True) for h in HORIZONS
    }
    go_longest = longest_elapsed_metrics(go, om)

    # Rejected by failing gate, ok-only
    reject_by_gate_h: dict[str, dict[str, Any]] = {}
    for gate in GATE_ORDER:
        subset = [c for c in reject if c.failed_gate == gate]
        reject_by_gate_h[gate] = {
            "n_checks": len(subset),
            "by_horizon": {
                str(h): collect_cell(subset, om, h, dead_as_m100=False) for h in HORIZONS
            },
            "longest_elapsed": longest_elapsed_metrics(subset, om),
        }

    # Rejected-then-ran-2x (any ok horizon with value/size >= 2); report max multiple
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

    # GO-then-fell-90% on any ok horizon
    fell_90 = []
    for c in go:
        for h in HORIZONS:
            o = om.get(c.mint, {}).get(h)
            ret, _, tag = ret_pnl(c, o, dead_as_m100=False) if o else (None, None, "missing")
            if tag == "ok" and ret is not None and ret <= -90.0:
                fell_90.append({"mint": c.mint, "horizon_h": h, "ret_pct": round(ret, 1)})
                break

    # Dead outcome counts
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

    # --- Variants ---
    variants = []
    baseline_limits = dict(BASE_LIMITS)

    def eval_variant(name: str, limits: dict[str, float], ignore: set[str], notes: str) -> dict[str, Any]:
        selected = [c for c in checks if passes_under_limits(c, limits, ignore)]
        # Partial caveat: ignore-gate promotions have unknown later gates
        partial = sum(
            1
            for c in selected
            if c.category == "reject"
            and c.failed_gate
            and c.failed_gate.replace("_recheck", "") in ignore
        )
        # Standardise PnL to the observed GO size (0.05 SOL) so reject counterfactual
        # rows that store size_sol=0.1 do not double-weight variant totals.
        metrics = {
            str(h): collect_cell(
                selected, om, h, dead_as_m100=False, pnl_notional_sol=0.05
            )
            for h in HORIZONS
        }
        longest = longest_elapsed_metrics(selected, om)
        return {
            "name": name,
            "n_go": len(selected),
            "n_promoted_reject_partial": partial,
            "limits": limits,
            "ignore_gates": sorted(ignore),
            "notes": notes,
            "by_horizon": metrics,
            "longest_elapsed": longest,
        }

    baseline = eval_variant(
        "baseline_live_limits",
        baseline_limits,
        set(),
        "Recorded GO set under live Limits (sell_sim 10%, order 2%, top10 30%, chase 15%, impact 3%).",
    )
    # Force baseline selected set to exact recorded GOs for fair comparison of metrics
    baseline["n_go"] = len(go)
    baseline["by_horizon"] = go_by_h
    baseline["longest_elapsed"] = go_longest
    baseline["n_promoted_reject_partial"] = 0
    variants.append(baseline)

    # Gate off (each gate): treat failed_gate==G as pass (partial — later gates unknown)
    for gate in GATE_ORDER:
        variants.append(
            eval_variant(
                f"ignore_gate_{gate}",
                baseline_limits,
                {gate},
                f"Treat recorded failures of {gate} as passes. Later gates often did not run — partial.",
            )
        )

    # Threshold grids (one lever at a time)
    for loss in (5.0, 10.0, 15.0, 20.0):
        lim = dict(baseline_limits)
        lim["sell_sim_max_loss_pct"] = loss
        variants.append(
            eval_variant(
                f"sell_sim_max_loss_{loss:g}",
                lim,
                set(),
                "Replay round_trip_loss_pct vs alternate cap; hard no-route rejects stay out.",
            )
        )
    for order in (1.0, 2.0, 3.0, 5.0):
        lim = dict(baseline_limits)
        lim["max_order_pct_of_pool"] = order
        variants.append(
            eval_variant(
                f"max_order_pct_{order:g}",
                lim,
                set(),
                "Replay order_pct_of_pool vs alternate cap; LP/no-pool hard fails stay out.",
            )
        )
    for top10 in (20.0, 30.0, 40.0, 50.0):
        lim = dict(baseline_limits)
        lim["holders_top10_pct"] = top10
        variants.append(
            eval_variant(
                f"holders_top10_{top10:g}",
                lim,
                set(),
                "Replay real_top10_pct vs alternate concentration cap.",
            )
        )
    for impact in (1.0, 3.0, 5.0, 8.0):
        lim = dict(baseline_limits)
        lim["max_impact_pct"] = impact
        variants.append(
            eval_variant(
                f"max_impact_pct_{impact:g}",
                lim,
                set(),
                "Replay impact_pct vs alternate cap (chase cap held at 15%).",
            )
        )
    for chase in (5.0, 10.0, 15.0, 25.0):
        lim = dict(baseline_limits)
        lim["max_chase_pct"] = chase
        variants.append(
            eval_variant(
                f"max_chase_pct_{chase:g}",
                lim,
                set(),
                "Replay chase_pct vs alternate cap (impact cap held at 3%).",
            )
        )

    # Compare variants on 1h ok-only median / total pnl vs baseline
    base_1h = go_by_h["1"]
    comparisons = []
    for v in variants:
        m = v["by_horizon"]["1"]
        comparisons.append(
            {
                "name": v["name"],
                "n_go": v["n_go"],
                "n_1h": m["n"],
                "median_pct_1h": m["median_pct"],
                "mean_pct_1h": m["mean_pct"],
                "win_rate_pct_1h": m["win_rate_pct"],
                "total_pnl_sol_1h": m["total_pnl_sol"],
                "delta_median_vs_baseline_1h": (
                    None
                    if m["median_pct"] is None or base_1h["median_pct"] is None
                    else round(m["median_pct"] - base_1h["median_pct"], 1)
                ),
                "delta_pnl_vs_baseline_1h": (
                    None
                    if m["total_pnl_sol"] is None or base_1h["total_pnl_sol"] is None
                    else round(m["total_pnl_sol"] - base_1h["total_pnl_sol"], 6)
                ),
                "partial_promotions": v["n_promoted_reject_partial"],
            }
        )

    # Best variant by 1h median among those with n_1h >= baseline n_1h and not pure ignore-all noise
    # Prefer same-or-larger sample; exclude variants with partial promotions for "best" claim,
    # but still report the raw best including partials separately.
    eligible = [
        c
        for c in comparisons
        if c["name"] != "baseline_live_limits"
        and c["n_1h"]
        and c["median_pct_1h"] is not None
        and c["partial_promotions"] == 0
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
    best_any = max(
        (c for c in comparisons if c["name"] != "baseline_live_limits" and c["median_pct_1h"] is not None),
        key=lambda c: (c["median_pct_1h"], c["n_1h"]),
        default=None,
    )

    # Bot report claims (for explicit diff)
    bot_report = {
        "source": "sources/paper-report-2026-12-13.txt",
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
        "rejected_then_ran_2x": 1,
        "ran_2x_gate": {"3_liquidity": 1},
        "go_then_fell_90pct": 1,
        "outcomes_pending": 563,
        "note": (
            "Earlier cut (~09:00–09:15 GMT). Dump max_check_ts is later and is authoritative. "
            "Bot headline P&L uses longest elapsed ok horizon per GO; at report time only 20 GOs "
            "had a priced horizon (later GOs still pending 1h)."
        ),
    }

    # Reproduce bot headline on the first 20 GOs by ts with any ok outcome (longest horizon)
    go_sorted = sorted(go, key=lambda c: c.ts)
    early20 = []
    for c in go_sorted:
        longest_elapsed_metrics([c], om)
        m = longest_elapsed_metrics([c], om)
        if m["n"]:
            early20.append(c)
        if len(early20) == 20:
            break
    bot_repro = longest_elapsed_metrics(early20, om)

    summary = {
        "version": VERSION,
        "title": "grok-preflight paper trading — first outcomes (~10h)",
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
                "Dump taken ~09:39 UK on 2026-12-13; later and slightly larger than the bot "
                "09:00/09:15 GMT status report. Dump counts are authoritative for this folder."
            ),
        },
        "handling_rules": {
            "ok": "Included in primary return cells: ret_pct=100*(value_sol-size_sol)/size_sol.",
            "pending": "Excluded from n and from return stats (horizon not elapsed / not priced).",
            "dead": (
                "Counted in dead_count. Excluded from primary stats; sensitivity table treats "
                "dead as -100% / -size_sol."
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
            "nogo_by_gate": {g: nogo.get(g, 0) for g in GATE_ORDER},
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
            "dead_rows": dead_rows,
            "dead_rows_on_go_mints": dead_go,
            "dead_rows_on_reject_mints": dead_reject,
            "horizons_h": list(HORIZONS),
        },
        "go_outcomes": {
            "by_horizon_ok_only": go_by_h,
            "by_horizon_dead_as_minus_100": go_by_h_dead100,
            "longest_elapsed_ok_only": go_longest,
            "go_then_fell_90pct": fell_90,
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
            "bot_headline_reproduced_on_first_20_go_by_ts": bot_repro,
            "differences_explained": [
                f"Dump has {len(checks)} checks vs bot 261 (+{len(checks)-261}); max_check_ts {max_ts_iso} is after the bot last_check ~09:00 GMT.",
                f"Dump GO {len(go)} vs bot 25; reject {len(reject)} vs 226; infra {len(infra)} vs 10.",
                "Bot P&L n=20 matches the first 20 GOs by check time that already had a priced ok horizon, using the longest elapsed horizon (not strictly 1h).",
                f"Dump GO longest-elapsed n={go_longest['n']} median={go_longest['median_pct']} total_pnl={go_longest['total_pnl_sol']}; 1h ok-only n={go_by_h['1']['n']} median={go_by_h['1']['median_pct']} total_pnl={go_by_h['1']['total_pnl_sol']}.",
                f"Rejected-then-ran-2x: dump finds {len(ran_2x)} mint(s) (bot reported 1); gate counts={dict(ran_2x_by_gate)}.",
                f"GO-then-fell-90%: dump {len(fell_90)} (bot 1).",
            ],
        },
        "variants": {
            "n_variants_tried": len(variants),
            "baseline_name": "baseline_live_limits",
            "multiple_testing_warning": (
                f"{len(variants)} variants were compared on the same small paper sample. "
                "Any 'best' pick is an in-sample winner and is not evidence of a better filter. "
                "Ignore-gate variants are partial (later gates unobserved). Prefer pre-registered "
                "threshold changes on a later holdout."
            ),
            "comparisons_1h": comparisons,
            "best_threshold_or_replay_partial0": best,
            "best_including_partial_ignore_gates": best_any,
            "details": variants,
        },
        "external_backtest_summary": {
            "source_md": "sources/backtest-2026-12-13-RESULTS.md",
            "source_json": "sources/backtest-2026-12-13-results.json",
            "relation": (
                "Point-in-time pumpfun_graduates historical backtest (not this paper.db). "
                "Sell-sim and holders unavailable PIT (assumed pass), so GO set is looser than live. "
                "Useful as a prior that GO medians are deeply negative at 24h; not a substitute for "
                "paper outcomes in this snapshot."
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

    # Write JSON
    (HERE / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=False) + "\n")

    # funnel.csv
    snap = max_ts_iso.replace("+00:00", "Z")
    funnel_rows = [
        ["snapshot_utc", "metric", "gate", "source", "count", "note"],
        [snap, "coins_checked", "", "", len(checks), "from paper-db-dump.sql checks"],
        [snap, "go", "", "", len(go), ""],
        [snap, "rejected", "", "", len(reject), "category=reject"],
        [snap, "infra_failures", "", "", len(infra), "category=infra; excluded from gate reject stats"],
        [snap, "go_rate_pct_of_judged", "", "", pct(len(go), judged), "100*go/(go+rejected)"],
    ]
    for g in GATE_ORDER:
        funnel_rows.append([snap, "nogo", g, "", nogo.get(g, 0), ""])
    for g, n in sorted(infra_by.items(), key=lambda x: (-x[1], x[0])):
        funnel_rows.append([snap, "infra", g, "", n, ""])
    funnel_rows.append([snap, "sell_sim_no_routes", "2_sell_sim", "rugcheck_new", no_routes_rugcheck, "jupiter NO_ROUTES_FOUND"])
    for src, n in sorted(signals_by_source.items()):
        funnel_rows.append([snap, "signals", "", src, n, ""])
    for src, cats in sorted(checks_by_source.items()):
        for cat, n in sorted(cats.items()):
            funnel_rows.append([snap, f"checks_{cat}", "", src, n, ""])
    for st, n in sorted(status_totals.items()):
        funnel_rows.append([snap, f"outcomes_{st}", "", "", n, ""])
    funnel_rows.append([snap, "go_1h_ok_n", "", "", go_by_h["1"]["n"], "primary cell"])
    funnel_rows.append([snap, "go_1h_ok_median_pct", "", "", go_by_h["1"]["median_pct"], ""])
    funnel_rows.append([snap, "go_1h_ok_win_rate_pct", "", "", go_by_h["1"]["win_rate_pct"], ""])
    funnel_rows.append([snap, "go_1h_ok_total_pnl_sol", "", "", go_by_h["1"]["total_pnl_sol"], ""])
    funnel_rows.append([snap, "go_longest_n", "", "", go_longest["n"], "bot-style longest elapsed ok"])
    funnel_rows.append([snap, "go_longest_median_pct", "", "", go_longest["median_pct"], ""])
    funnel_rows.append([snap, "go_longest_total_pnl_sol", "", "", go_longest["total_pnl_sol"], ""])
    funnel_rows.append([snap, "rejected_then_ran_2x", "", "", len(ran_2x), ""])
    funnel_rows.append([snap, "go_then_fell_90pct", "", "", len(fell_90), ""])
    with (HERE / "funnel.csv").open("w", newline="") as f:
        csv.writer(f).writerows(funnel_rows)

    # outcomes.csv — one row per check x horizon
    with (HERE / "outcomes.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "mint",
                "category",
                "failed_gate",
                "source",
                "size_sol",
                "horizon_h",
                "status",
                "value_sol",
                "ret_pct",
                "pnl_sol",
                "handling",
            ]
        )
        for c in sorted(checks, key=lambda x: x.ts):
            for h in HORIZONS:
                o = om.get(c.mint, {}).get(h)
                if not o:
                    w.writerow([c.mint, c.category, c.failed_gate, source_by_mint.get(c.mint), c.size_sol, h, "", "", "", "", "missing_row"])
                    continue
                ret, pnl, tag = ret_pnl(c, o, dead_as_m100=False)
                w.writerow(
                    [
                        c.mint,
                        c.category,
                        c.failed_gate or "",
                        source_by_mint.get(c.mint, ""),
                        c.size_sol,
                        h,
                        o["status"],
                        o["value_sol"],
                        None if ret is None else round(ret, 6),
                        None if pnl is None else round(pnl, 9),
                        tag,
                    ]
                )

    # variants.csv
    with (HERE / "variants.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "name",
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
        for v, c in zip(variants, comparisons, strict=False):
            m6 = v["by_horizon"]["6"]
            w.writerow(
                [
                    c["name"],
                    c["n_go"],
                    c["partial_promotions"],
                    c["n_1h"],
                    c["median_pct_1h"],
                    c["mean_pct_1h"],
                    c["win_rate_pct_1h"],
                    c["total_pnl_sol_1h"],
                    c["delta_median_vs_baseline_1h"],
                    c["delta_pnl_vs_baseline_1h"],
                    m6["n"],
                    m6["median_pct"],
                    m6["total_pnl_sol"],
                ]
            )

    # Console summary
    print(f"version={VERSION}")
    print(f"sha256={digest}")
    print(f"checked={len(checks)} go={len(go)} reject={len(reject)} infra={len(infra)}")
    print(f"go_1h_ok={go_by_h['1']}")
    print(f"go_longest={go_longest}")
    print(f"bot_repro_first20={bot_repro}")
    print(f"ran_2x={ran_2x}")
    print(f"fell_90={fell_90}")
    print(f"n_variants={len(variants)}")
    print(f"best_partial0={best}")
    print(f"best_any={best_any}")
    print("wrote summary.json funnel.csv outcomes.csv variants.csv")


if __name__ == "__main__":
    main()
