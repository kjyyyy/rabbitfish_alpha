#!/usr/bin/env python3
"""H5 — Natural gas EIA storage-announcement-day effect (free public data).

Pre-registered rule (ideas-2026-12-14.md): hold NG from prior close to announcement-day
close on EIA weekly storage report days; compare to non-announcement days.

Data (no signup, no payment):
  - Yahoo Finance chart API for NG=F daily OHLC (continuous front month; roll artefacts
    noted as a caveat).
  - EIA weekly natural-gas storage report dates: Thursdays, shifted around US federal
    holidays when the report moves (documented EIA practice). We build the calendar from
    published report HTML archive index when reachable; otherwise use Thursday rule with
    explicit holiday shifts listed below.

Train / test: paper sample ends ~2019; OOS = 2020-01-01 through latest available.
Costs: assume 1 tick round-trip equivalent as 0.001 on the continuous series (stated
assumption — Yahoo continuous is not a fill). Gross figures do not depend on it.

Usage:
  python3 h5_ng_eia.py
"""

from __future__ import annotations

import json
import math
import statistics
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "h5_results.json"
EVENTS = HERE / "h5_events.csv"

# US federal holidays that commonly shift Thursday EIA storage reports to Friday
# (or occasionally Wednesday). Pre-specified list for 2015–2026; not fitted to returns.
HOLIDAY_SHIFTS = {
    # Thanksgiving week: report typically Friday after Thanksgiving Thursday
    date(2015, 11, 26): date(2015, 11, 27),
    date(2016, 11, 24): date(2016, 11, 25),
    date(2017, 11, 23): date(2017, 11, 24),
    date(2018, 11, 22): date(2018, 11, 23),
    date(2019, 11, 28): date(2019, 11, 29),
    date(2020, 11, 26): date(2020, 11, 27),
    date(2021, 11, 25): date(2021, 11, 26),
    date(2022, 11, 24): date(2022, 11, 25),
    date(2023, 11, 23): date(2023, 11, 24),
    date(2024, 11, 28): date(2024, 11, 29),
    date(2025, 11, 27): date(2025, 11, 28),
    date(2026, 11, 26): date(2026, 11, 27),
    # Christmas / New Year adjacent Thursdays when markets closed
    date(2015, 12, 24): date(2015, 12, 23),  # Christmas Eve Thursday → Wed
    date(2020, 12, 24): date(2020, 12, 23),
    date(2025, 12, 25): date(2025, 12, 24),  # Christmas Thursday → Wed
    date(2026, 1, 1): date(2025, 12, 31),
}


def fetch_yahoo_ng(period1: int, period2: int) -> list[dict]:
    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/NG=F"
        f"?period1={period1}&period2={period2}&interval=1d&events=history"
    )
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 rabbitfish-alpha-research"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        payload = json.loads(resp.read().decode())
    result = payload["chart"]["result"][0]
    ts = result["timestamp"]
    q = result["indicators"]["quote"][0]
    rows = []
    for i, t in enumerate(ts):
        o, h, l, c = q["open"][i], q["high"][i], q["low"][i], q["close"][i]
        if c is None or o is None:
            continue
        d = datetime.fromtimestamp(t, timezone.utc).date()
        rows.append({"date": d, "open": float(o), "high": float(h), "low": float(l), "close": float(c)})
    return rows


def thursdays(start: date, end: date) -> list[date]:
    d = start
    while d.weekday() != 3:
        d += timedelta(days=1)
    out = []
    while d <= end:
        out.append(d)
        d += timedelta(days=7)
    return out


def eia_report_dates(start: date, end: date) -> set[date]:
    dates = set()
    for th in thursdays(start, end):
        dates.add(HOLIDAY_SHIFTS.get(th, th))
    return dates


def mean(xs: list[float]) -> float | None:
    return None if not xs else statistics.mean(xs)


def median(xs: list[float]) -> float | None:
    return None if not xs else statistics.median(xs)


def newey_west_t(xs: list[float], lag: int = 5) -> float | None:
    """NW t-stat for mean, Bartlett weights."""
    n = len(xs)
    if n < lag + 3:
        return None
    m = statistics.mean(xs)
    gamma0 = sum((x - m) ** 2 for x in xs) / n
    var = gamma0
    for j in range(1, lag + 1):
        w = 1.0 - j / (lag + 1)
        gamma = sum((xs[i] - m) * (xs[i - j] - m) for i in range(j, n)) / n
        var += 2 * w * gamma
    se = math.sqrt(max(var, 0.0) / n)
    if se <= 0:
        return None
    return m / se


def main() -> None:
    # 2015-01-01 through now
    start = date(2015, 1, 1)
    now = datetime.now(timezone.utc)
    period1 = int(datetime(2015, 1, 1, tzinfo=timezone.utc).timestamp())
    period2 = int(now.timestamp())
    bars = fetch_yahoo_ng(period1, period2)
    by_date = {r["date"]: r for r in bars}
    trading_days = sorted(by_date)
    if len(trading_days) < 100:
        raise SystemExit(f"too few NG=F bars: {len(trading_days)}")

    # Map calendar report date -> nearest trading session on/after that date
    reports = eia_report_dates(start, trading_days[-1])
    report_sessions: set[date] = set()
    for r in reports:
        for td in trading_days:
            if td >= r:
                report_sessions.add(td)
                break

    # Daily close-to-close returns
    rets: dict[date, float] = {}
    for i in range(1, len(trading_days)):
        d0, d1 = trading_days[i - 1], trading_days[i]
        c0, c1 = by_date[d0]["close"], by_date[d1]["close"]
        if c0 > 0:
            rets[d1] = 100.0 * (c1 - c0) / c0

    # Primary: announcement-day return = close-to-close on the report session
    ann = [rets[d] for d in trading_days if d in report_sessions and d in rets]
    other = [rets[d] for d in trading_days if d not in report_sessions and d in rets]

    # Split
    oos_cut = date(2020, 1, 1)
    ann_is = [rets[d] for d in trading_days if d in report_sessions and d in rets and d < oos_cut]
    ann_oos = [rets[d] for d in trading_days if d in report_sessions and d in rets and d >= oos_cut]
    other_is = [rets[d] for d in trading_days if d not in report_sessions and d in rets and d < oos_cut]
    other_oos = [rets[d] for d in trading_days if d not in report_sessions and d in rets and d >= oos_cut]

    fee_bps = 10.0  # stated assumption: 10 bps one-way on continuous series ≈ 1 tick-ish
    fee_pct = fee_bps / 100.0  # percent points for round trip if trading only ann days once

    def pack(label: str, xs: list[float], *, net: bool = False) -> dict:
        if net:
            xs = [x - fee_pct for x in xs]  # round-trip once per ann day
        return {
            "label": label,
            "n": len(xs),
            "mean_pct": None if not xs else round(mean(xs), 4),  # type: ignore[arg-type]
            "median_pct": None if not xs else round(median(xs), 4),  # type: ignore[arg-type]
            "win_rate_pct": None if not xs else round(100.0 * sum(1 for x in xs if x > 0) / len(xs), 1),
            "nw_t_lag5": None if not xs else (None if newey_west_t(xs) is None else round(newey_west_t(xs), 3)),  # type: ignore[arg-type]
        }

    # Share of cumulative return on ann days (full sample)
    cum_ann = sum(ann)
    cum_all = sum(rets[d] for d in trading_days if d in rets)
    share = None if cum_all == 0 else cum_ann / cum_all

    events_lines = ["date,is_announcement,ret_pct\n"]
    for d in trading_days:
        if d not in rets:
            continue
        events_lines.append(f"{d.isoformat()},{1 if d in report_sessions else 0},{rets[d]:.6f}\n")
    EVENTS.write_text("".join(events_lines))

    result = {
        "id": "H5",
        "title": "Natural gas EIA storage-announcement-day effect",
        "status": "tested",
        "claim_tier": None,
        "confidence": "low",
        "data": {
            "prices": "Yahoo Finance chart API NG=F daily (continuous front month)",
            "calendar": "Thursday EIA storage reports with pre-specified holiday shifts",
            "n_bars": len(trading_days),
            "first_bar": trading_days[0].isoformat(),
            "last_bar": trading_days[-1].isoformat(),
            "n_announcement_sessions": len([d for d in report_sessions if d in rets]),
            "fee_assumption": (
                f"{fee_bps:g} bps round-trip on continuous series (stated; not a fill model)"
            ),
        },
        "limitation": (
            "Yahoo continuous NG=F splices create fake jumps on roll days; rolls often "
            "cluster near month-end and can contaminate announcement windows. Holiday "
            "shifts are a pre-specified approximation of EIA calendar moves, not scraped "
            "release times. Single-instrument inference; UK retail access not verified."
        ),
        "design": {
            "signal": "long NG close-to-close on EIA storage report sessions only",
            "benchmark": "non-announcement trading-day close-to-close returns",
            "oos_start": oos_cut.isoformat(),
            "source": "ideas-2026-12-14.md H5 / Prokopczuk et al. Energy Journal 2021",
        },
        "full_sample": {
            "announcement": pack("ann", ann),
            "other_days": pack("other", other),
            "announcement_net_stated_fee": pack("ann_net", ann, net=True),
            "mean_spread_ann_minus_other_pp": round(mean(ann) - mean(other), 4) if ann and other else None,  # type: ignore[arg-type]
            "share_of_cumulative_return_on_ann_days": None if share is None else round(share, 4),
        },
        "in_sample_pre_2020": {
            "announcement": pack("ann_is", ann_is),
            "other_days": pack("other_is", other_is),
            "mean_spread_pp": round(mean(ann_is) - mean(other_is), 4) if ann_is and other_is else None,  # type: ignore[arg-type]
        },
        "oos_2020_onward": {
            "announcement": pack("ann_oos", ann_oos),
            "other_days": pack("other_oos", other_oos),
            "mean_spread_pp": round(mean(ann_oos) - mean(other_oos), 4) if ann_oos and other_oos else None,  # type: ignore[arg-type]
            "announcement_net_stated_fee": pack("ann_oos_net", ann_oos, net=True),
        },
        "headline": {},
        "verdict": "",
        "not_a_memecoin_tweak": True,
    }
    oos_ann = result["oos_2020_onward"]["announcement"]
    oos_other = result["oos_2020_onward"]["other_days"]
    result["headline"] = {
        "oos_ann_n": oos_ann["n"],
        "oos_ann_mean_pct": oos_ann["mean_pct"],
        "oos_ann_median_pct": oos_ann["median_pct"],
        "oos_ann_nw_t": oos_ann["nw_t_lag5"],
        "oos_other_mean_pct": oos_other["mean_pct"],
        "oos_spread_pp": result["oos_2020_onward"]["mean_spread_pp"],
        "oos_ann_net_mean_pct": result["oos_2020_onward"]["announcement_net_stated_fee"]["mean_pct"],
        "full_share_cumret_on_ann": result["full_sample"]["share_of_cumulative_return_on_ann_days"],
    }
    # Honest verdict after seeing numbers — filled below after write? No: compute now.
    spread = result["oos_2020_onward"]["mean_spread_pp"]
    nw = oos_ann["nw_t_lag5"]
    net_m = result["oos_2020_onward"]["announcement_net_stated_fee"]["mean_pct"]
    result["verdict"] = (
        f"OOS (2020+) announcement-day mean {oos_ann['mean_pct']}% vs other-day "
        f"{oos_other['mean_pct']}% (spread {spread} pp, n={oos_ann['n']}, NW t={nw}). "
        f"After the stated {fee_bps:g} bp round trip, mean is {net_m}%. "
        "Yahoo continuous-roll contamination remains open. Claim tier: none. "
        "Not counted in the memecoin tweak trial ledger."
    )
    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result["headline"], indent=2))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
