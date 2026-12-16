#!/usr/bin/env python3
"""H9 — CFTC hedging-pressure long-short (commodity futures).

Pre-registered rule (ideas-2026-12-14.md H9 / Basu & Miffre JBF 2013 summary):
  - Signal: Producer/Merchant net-short share of open interest from the CFTC
    disaggregated futures-only Commitments of Traders report
    (prod_merc_short - prod_merc_long) / open_interest_all.
  - Cross-section: equal-weight long the top tercile (hedgers most net short),
    short the bottom tercile; hold until the next weekly report (≈5 trading days).
  - Report lag: signal uses report_date (as-of Tuesday) but is tradeable only
    after Friday publication — we shift the signal forward to the first trading
    day on/after report_date + 3 calendar days (conservative lag).
  - In-sample: report weeks with tradeable signal date < 2015-01-01.
  - Out-of-sample: 2015-01-01 onward.
  - Fee: 10 bps round-trip charged once when a name's signed weight flips
    (stated; Yahoo continuous is not a fill).

Data (no signup, no payment):
  - CFTC SODA: https://publicreporting.cftc.gov/resource/72hh-3qpy.json
  - Yahoo Finance chart API continuous futures (same pattern as h5/h13).

Material biases (declared): Yahoo continuous roll artefacts; COT category /
contract-code mapping risk; published factor likely decayed; no term-structure
control (carry overlap untestable without a free curve).

Usage:
  python3 h9_hedging_pressure.py
"""

from __future__ import annotations

import csv
import json
import math
import statistics
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "h9_results.json"
EVENTS = HERE / "h9_events.csv"

# Pre-specified panel: (CFTC contract_market_name substring match, Yahoo symbol).
# Do not add / replace names after seeing returns.
PANEL: list[tuple[str, str]] = [
    ("CRUDE OIL, LIGHT SWEET - NEW YORK MERCANTILE EXCHANGE", "CL=F"),
    ("NATURAL GAS - NEW YORK MERCANTILE EXCHANGE", "NG=F"),
    ("GOLD - COMMODITY EXCHANGE INC.", "GC=F"),
    ("SILVER - COMMODITY EXCHANGE INC.", "SI=F"),
    ("COPPER-GRADE #1 - COMMODITY EXCHANGE INC.", "HG=F"),
    ("CORN - CHICAGO BOARD OF TRADE", "ZC=F"),
    ("WHEAT-SRW - CHICAGO BOARD OF TRADE", "ZW=F"),
    ("SOYBEANS - CHICAGO BOARD OF TRADE", "ZS=F"),
    ("COFFEE C - ICE FUTURES U.S.", "KC=F"),
    ("SUGAR NO. 11 - ICE FUTURES U.S.", "SB=F"),
    ("COTTON NO. 2 - ICE FUTURES U.S.", "CT=F"),
]

OOS_START = date(2015, 1, 1)
FEE_BPS_RT = 10.0
COT_LAG_DAYS = 3  # Tue as-of → Fri publish (conservative +3 calendar days)
MIN_NAMES = 6  # need enough names for terciles


def _get_json(url: str) -> object:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 rabbitfish-alpha-research"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode())


def fetch_yahoo(symbol: str, period1: int, period2: int) -> list[dict]:
    url = (
        f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
        f"?period1={period1}&period2={period2}&interval=1d&events=history"
    )
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 rabbitfish-alpha-research"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            payload = json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Yahoo HTTP {e.code} for {symbol}") from e
    result = payload["chart"]["result"]
    if not result:
        return []
    result = result[0]
    ts = result.get("timestamp") or []
    q = result["indicators"]["quote"][0]
    rows = []
    for i, t in enumerate(ts):
        c = q["close"][i]
        if c is None:
            continue
        rows.append(
            {
                "date": datetime.fromtimestamp(t, tz=timezone.utc).date(),
                "close": float(c),
            }
        )
    return rows


def fetch_cot_for_markets(
    market_names: list[str],
) -> dict[str, list[dict]]:
    """Pull weekly disaggregated futures-only rows for the named markets."""
    out: dict[str, list[dict]] = {m: [] for m in market_names}
    # SODA $in syntax for market_and_exchange_names
    quoted = ",".join("'" + m.replace("'", "''") + "'" for m in market_names)
    where = f"market_and_exchange_names in ({quoted})"
    offset = 0
    limit = 50000
    while True:
        params = urllib.parse.urlencode(
            {
                "$where": where,
                "$order": "report_date_as_yyyy_mm_dd ASC",
                "$limit": str(limit),
                "$offset": str(offset),
                "$select": (
                    "market_and_exchange_names,report_date_as_yyyy_mm_dd,"
                    "open_interest_all,prod_merc_positions_long,"
                    "prod_merc_positions_short"
                ),
            }
        )
        url = f"https://publicreporting.cftc.gov/resource/72hh-3qpy.json?{params}"
        batch = _get_json(url)
        if not isinstance(batch, list) or not batch:
            break
        for row in batch:
            name = row["market_and_exchange_names"]
            if name not in out:
                continue
            oi = float(row.get("open_interest_all") or 0)
            if oi <= 0:
                continue
            long_ = float(row.get("prod_merc_positions_long") or 0)
            short_ = float(row.get("prod_merc_positions_short") or 0)
            rd = row["report_date_as_yyyy_mm_dd"][:10]
            report_d = date.fromisoformat(rd)
            hp = (short_ - long_) / oi  # net short share of OI
            out[name].append(
                {
                    "report_date": report_d,
                    "tradeable_date": report_d + timedelta(days=COT_LAG_DAYS),
                    "hedging_pressure": hp,
                    "open_interest": oi,
                }
            )
        if len(batch) < limit:
            break
        offset += limit
        time.sleep(0.2)
    return out


def newey_west_t(xs: list[float], lags: int = 5) -> float | None:
    n = len(xs)
    if n < lags + 3:
        return None
    mean = statistics.mean(xs)
    gamma0 = sum((x - mean) ** 2 for x in xs) / n
    var = gamma0
    for lag in range(1, lags + 1):
        w = 1.0 - lag / (lags + 1)
        cov = sum((xs[i] - mean) * (xs[i - lag] - mean) for i in range(lag, n)) / n
        var += 2.0 * w * cov
    if var <= 0:
        return None
    se = math.sqrt(var / n)
    if se == 0:
        return None
    return mean / se


def main() -> None:
    market_names = [m for m, _ in PANEL]
    yahoo_by_market = {m: y for m, y in PANEL}

    print("fetching CFTC COT…")
    cot = fetch_cot_for_markets(market_names)
    for m in market_names:
        print(f"  {m[:40]:40s} n_reports={len(cot[m])}")

    period1 = int(datetime(2006, 1, 1, tzinfo=timezone.utc).timestamp())
    period2 = int(datetime.now(tz=timezone.utc).timestamp())
    prices: dict[str, list[dict]] = {}
    print("fetching Yahoo…")
    for m, sym in PANEL:
        time.sleep(0.4)
        rows = fetch_yahoo(sym, period1, period2)
        prices[m] = rows
        print(f"  {sym:6s} n={len(rows)}")

    # Build daily returns per market
    daily_ret: dict[str, dict[date, float]] = {}
    all_dates: set[date] = set()
    for m, rows in prices.items():
        by_d: dict[date, float] = {}
        for i in range(1, len(rows)):
            d0, d1 = rows[i - 1]["date"], rows[i]["date"]
            c0, c1 = rows[i - 1]["close"], rows[i]["close"]
            if c0 and c0 > 0:
                by_d[d1] = (c1 / c0) - 1.0
                all_dates.add(d1)
        daily_ret[m] = by_d

    trading_days = sorted(all_dates)

    # Align COT → tradeable signal dates (map lag date to next trading day)
    def next_trading_day(d: date) -> date | None:
        for td in trading_days:
            if td >= d:
                return td
        return None

    # Per market: signal_date -> hedging_pressure
    signal_by_m: dict[str, dict[date, float]] = {m: {} for m in market_names}
    for m, rows in cot.items():
        for r in rows:
            td = next_trading_day(r["tradeable_date"])
            if td is None:
                continue
            signal_by_m[m][td] = r["hedging_pressure"]

    signal_dates = sorted(
        {d for m in market_names for d in signal_by_m[m]}
    )

    # For each signal date, form tercile L/S and hold until next signal date
    event_rows: list[dict] = []
    ls_daily: list[tuple[date, float, str]] = []  # date, gross ret, slice

    for i, sd in enumerate(signal_dates):
        end = signal_dates[i + 1] if i + 1 < len(signal_dates) else trading_days[-1]
        # Snapshot HP available on sd
        snap = []
        for m in market_names:
            # Use latest signal on or before sd
            hist = [(d, hp) for d, hp in signal_by_m[m].items() if d <= sd]
            if not hist:
                continue
            hist.sort()
            snap.append((m, hist[-1][1]))
        if len(snap) < MIN_NAMES:
            continue
        snap.sort(key=lambda x: x[1])  # ascending HP (most net long → most net short)
        n = len(snap)
        k = max(1, n // 3)
        short_leg = [m for m, _ in snap[:k]]  # hedgers least net short / net long
        long_leg = [m for m, _ in snap[-k:]]  # hedgers most net short
        slice_tag = "IS" if sd < OOS_START else "OOS"

        hold_days = [d for d in trading_days if sd < d <= end]
        for d in hold_days:
            longs = [daily_ret[m][d] for m in long_leg if d in daily_ret[m]]
            shorts = [daily_ret[m][d] for m in short_leg if d in daily_ret[m]]
            if not longs or not shorts:
                continue
            # Equal-weight long top, short bottom
            r = statistics.mean(longs) - statistics.mean(shorts)
            ls_daily.append((d, r, slice_tag))

        event_rows.append(
            {
                "signal_date": sd.isoformat(),
                "hold_end": end.isoformat(),
                "slice": slice_tag,
                "n_names": n,
                "k": k,
                "long_leg": "|".join(yahoo_by_market[m] for m in long_leg),
                "short_leg": "|".join(yahoo_by_market[m] for m in short_leg),
                "hp_long_mean": round(
                    statistics.mean([hp for m, hp in snap if m in long_leg]), 4
                ),
                "hp_short_mean": round(
                    statistics.mean([hp for m, hp in snap if m in short_leg]), 4
                ),
            }
        )

    def summarise(slice_tag: str) -> dict:
        xs = [r for d, r, s in ls_daily if s == slice_tag]
        if not xs:
            return {"n_days": 0}
        mean = statistics.mean(xs)
        # crude annualisation: ~252 trading days
        ann = mean * 252.0
        # Fee drag: charge RT when any name flips between consecutive signal weeks.
        # Approximate as FEE_BPS_RT * (n_signal_weeks / n_days) * 2 legs / 1e4 per day.
        n_sig = sum(1 for e in event_rows if e["slice"] == slice_tag)
        fee_per_day = (FEE_BPS_RT / 1e4) * (n_sig / max(len(xs), 1)) * 2.0
        mean_net = mean - fee_per_day
        t = newey_west_t(xs, lags=5)
        return {
            "n_days": len(xs),
            "n_signal_weeks": n_sig,
            "mean_daily_pct": round(100.0 * mean, 4),
            "ann_mean_pct_gross": round(100.0 * ann, 2),
            "mean_daily_pct_net_fee": round(100.0 * mean_net, 4),
            "ann_mean_pct_net_fee": round(100.0 * mean_net * 252.0, 2),
            "newey_west_t_gross": None if t is None else round(t, 3),
            "fee_bps_rt_assumed": FEE_BPS_RT,
            "approx_fee_drag_pp_per_day": round(100.0 * fee_per_day, 5),
        }

    # Equal-weight long-only benchmark on same panel (gross)
    ew_daily = []
    for d in trading_days:
        rs = [daily_ret[m][d] for m in market_names if d in daily_ret[m]]
        if len(rs) >= MIN_NAMES:
            ew_daily.append((d, statistics.mean(rs)))

    def ew_sum(start: date | None, end: date | None) -> dict:
        xs = [
            r
            for d, r in ew_daily
            if (start is None or d >= start) and (end is None or d < end)
        ]
        if not xs:
            return {"n_days": 0}
        mean = statistics.mean(xs)
        return {
            "n_days": len(xs),
            "mean_daily_pct": round(100.0 * mean, 4),
            "ann_mean_pct": round(100.0 * mean * 252.0, 2),
        }

    is_stats = summarise("IS")
    oos_stats = summarise("OOS")
    result = {
        "id": "H9",
        "title": "CFTC hedging-pressure long-short",
        "status": "tested",
        "claim_tier": None,
        "pre_registered": {
            "signal": "(prod_merc_short - prod_merc_long) / open_interest_all",
            "portfolio": "long top HP tercile / short bottom, equal weight",
            "hold": "until next weekly COT signal",
            "cot_lag_calendar_days": COT_LAG_DAYS,
            "oos_start": OOS_START.isoformat(),
            "fee_bps_rt": FEE_BPS_RT,
            "panel": [{"cftc_market": m, "yahoo": y} for m, y in PANEL],
        },
        "data": {
            "cot": "CFTC SODA 72hh-3qpy (disaggregated futures-only)",
            "prices": "Yahoo continuous futures",
            "n_markets_with_cot": sum(1 for m in market_names if cot[m]),
            "n_markets_with_prices": sum(1 for m in market_names if prices[m]),
            "n_signal_weeks_total": len(event_rows),
        },
        "is": is_stats,
        "oos": oos_stats,
        "benchmark_ew_long_only": {
            "is": ew_sum(None, OOS_START),
            "oos": ew_sum(OOS_START, None),
        },
        "verdict": None,  # filled below
        "caveats": [
            "Yahoo continuous roll artefacts (same class of risk as H6/H13).",
            "COT category / market-name mapping may misalign vs academic sample.",
            "No term-structure / carry control — published factor likely overlaps carry.",
            "Report-lag handling is conservative (+3 calendar days) but not exchange-clock exact.",
            "Fee model is a flip-count approximation, not fills or margin.",
            "Not a memecoin tweak; not counted in the paper-gate trial ledger.",
        ],
    }

    oos_mean = oos_stats.get("mean_daily_pct")
    ew_oos = result["benchmark_ew_long_only"]["oos"].get("mean_daily_pct")
    if oos_mean is None:
        result["verdict"] = "insufficient_oos"
    elif oos_mean <= 0:
        result["verdict"] = (
            f"OOS mean daily L/S {oos_mean}% ≤ 0 — fails vs flat. "
            f"EW long-only OOS mean {ew_oos}%/day. Confidence low."
        )
    else:
        # Positive but still not a claim without DSR / costs clarity
        t = oos_stats.get("newey_west_t_gross")
        result["verdict"] = (
            f"OOS mean daily L/S {oos_mean}% (NW t={t}); net of stated fee "
            f"{oos_stats.get('mean_daily_pct_net_fee')}%/day. "
            "Absolute magnitude small; Yahoo roll + carry overlap unresolved. "
            "Claim tier none."
        )

    with EVENTS.open("w", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=list(event_rows[0].keys()) if event_rows else ["signal_date"],
        )
        w.writeheader()
        for row in event_rows:
            w.writerow(row)

    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: result[k] for k in ("id", "status", "is", "oos", "verdict")}, indent=2))
    print(f"wrote {OUT} and {EVENTS}")


if __name__ == "__main__":
    main()
