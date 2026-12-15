#!/usr/bin/env python3
"""H13 — MOM-TOM: commodity TSMOM P&L concentrated on turn-of-month days.

Pre-registered rule (ideas-2026-12-14-b.md H13 / Van Hemert MOM-TOM):
  - Build a fixed 12-month time-series momentum signal per commodity (sign of
    prior 252 trading-day return; no look-ahead; signal fixed, not tuned).
  - Decompose daily signed returns into TOM days (last 2 trading days of a
    calendar month + first trading day of the next) vs other days.
  - In-sample: through 2014-03-31 (publication-era window in the source summary).
  - Out-of-sample: 2014-04-01 onward.
  - Fee assumption: 10 bps round-trip charged once when the signed position
    flips (stated; Yahoo continuous is not a fill).

Data (no signup, no payment): Yahoo Finance chart API continuous futures for a
pre-specified liquid commodity panel. Roll artefacts on continuous series are the
main look-alike risk (rolls cluster near month-end — exactly the TOM window).

Usage:
  python3 h13_mom_tom.py
"""

from __future__ import annotations

import json
import math
import statistics
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "h13_results.json"
EVENTS = HERE / "h13_events.csv"

# Pre-specified panel (ideas card examples). Do not add names after seeing results.
PANEL = [
    "CL=F",  # WTI crude
    "NG=F",  # natural gas
    "GC=F",  # gold
    "SI=F",  # silver
    "HG=F",  # copper
    "ZC=F",  # corn
    "ZW=F",  # wheat
    "ZS=F",  # soybeans
    "KC=F",  # coffee
    "SB=F",  # sugar
    "CT=F",  # cotton
]

LOOKBACK = 252  # trading days; fixed
OOS_START = date(2014, 4, 1)
FEE_BPS_RT = 10.0  # stated assumption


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
        d = datetime.fromtimestamp(t, timezone.utc).date()
        rows.append({"date": d, "close": float(c)})
    return rows


def mean(xs: list[float]) -> float | None:
    return None if not xs else statistics.mean(xs)


def median(xs: list[float]) -> float | None:
    return None if not xs else statistics.median(xs)


def newey_west_t(xs: list[float], lag: int = 5) -> float | None:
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


def pack(label: str, xs: list[float]) -> dict:
    return {
        "label": label,
        "n": len(xs),
        "mean_pct": None if not xs else round(mean(xs), 4),  # type: ignore[arg-type]
        "median_pct": None if not xs else round(median(xs), 4),  # type: ignore[arg-type]
        "win_rate_pct": None
        if not xs
        else round(100.0 * sum(1 for x in xs if x > 0) / len(xs), 1),
        "nw_t_lag5": None
        if not xs
        else (None if newey_west_t(xs) is None else round(newey_west_t(xs), 3)),  # type: ignore[arg-type]
    }


def tom_mask(trading_days: list[date]) -> dict[date, bool]:
    """True on last 2 TD of month and first TD of next month."""
    by_ym: dict[tuple[int, int], list[date]] = {}
    for d in trading_days:
        by_ym.setdefault((d.year, d.month), []).append(d)
    tom: dict[date, bool] = {d: False for d in trading_days}
    months = sorted(by_ym)
    for yi, (y, m) in enumerate(months):
        days = by_ym[(y, m)]
        for d in days[-2:]:
            tom[d] = True
        if yi + 1 < len(months):
            nxt = by_ym[months[yi + 1]]
            if nxt:
                tom[nxt[0]] = True
    return tom


def main() -> None:
    now = datetime.now(timezone.utc)
    period1 = int(datetime(2000, 1, 1, tzinfo=timezone.utc).timestamp())
    period2 = int(now.timestamp())

    series: dict[str, list[dict]] = {}
    skipped: list[str] = []
    for sym in PANEL:
        rows = fetch_yahoo(sym, period1, period2)
        if len(rows) < LOOKBACK + 50:
            skipped.append(sym)
            continue
        series[sym] = rows

    if len(series) < 6:
        raise SystemExit(f"too few symbols loaded: {list(series)} skipped={skipped}")

    # Align on union of dates; build equal-weight TSMOM book daily P&L in percent.
    all_dates = sorted({r["date"] for rows in series.values() for r in rows})
    close: dict[str, dict[date, float]] = {
        s: {r["date"]: r["close"] for r in rows} for s, rows in series.items()
    }

    # Per-symbol daily close-to-close return (%)
    rets: dict[str, dict[date, float]] = {s: {} for s in series}
    for s, rows in series.items():
        for i in range(1, len(rows)):
            d0, d1 = rows[i - 1]["date"], rows[i]["date"]
            c0, c1 = rows[i - 1]["close"], rows[i]["close"]
            if c0 > 0:
                rets[s][d1] = 100.0 * (c1 - c0) / c0

    # Signal at day t uses return from t-LOOKBACK close to t-1 close (no same-day look-ahead).
    # Position held on day t earns ret[t] * sign(signal_{t-1}).
    signed_daily: dict[date, list[float]] = {}
    position_by_sym_date: dict[tuple[str, date], int] = {}

    for s, rows in series.items():
        dates_s = [r["date"] for r in rows]
        idx = {d: i for i, d in enumerate(dates_s)}
        for i in range(LOOKBACK + 1, len(dates_s)):
            d_sig = dates_s[i - 1]  # signal known at prior close
            d_trade = dates_s[i]
            c_now = close[s][d_sig]
            c_past = close[s][dates_s[i - 1 - LOOKBACK]]
            if c_past <= 0:
                continue
            mom = (c_now / c_past) - 1.0
            pos = 1 if mom > 0 else (-1 if mom < 0 else 0)
            position_by_sym_date[(s, d_trade)] = pos
            r = rets[s].get(d_trade)
            if r is None or pos == 0:
                continue
            signed_daily.setdefault(d_trade, []).append(pos * r)

    # Equal-weight across names with a position that day
    book_ret: dict[date, float] = {
        d: statistics.mean(xs) for d, xs in signed_daily.items() if xs
    }
    trading_days = sorted(book_ret)
    tom = tom_mask(trading_days)

    fee_pct = FEE_BPS_RT / 100.0

    # Turnover fee: when the cross-sectional average absolute position change is >0,
    # approximate one RT fee on the fraction that flipped. Simpler stated rule used
    # in headline: subtract fee_pct from a day when ANY symbol flips sign vs prior day.
    flip_days: set[date] = set()
    prev_pos: dict[str, int] = {}
    for d in trading_days:
        flipped = False
        for s in series:
            p = position_by_sym_date.get((s, d))
            if p is None:
                continue
            if s in prev_pos and prev_pos[s] != p and prev_pos[s] != 0 and p != 0:
                flipped = True
            prev_pos[s] = p
        if flipped:
            flip_days.add(d)

    book_net = {
        d: book_ret[d] - (fee_pct if d in flip_days else 0.0) for d in trading_days
    }

    def split(use_net: bool = False) -> tuple[list[float], list[float], list[float], list[float]]:
        src = book_net if use_net else book_ret
        tom_is = [src[d] for d in trading_days if tom[d] and d < OOS_START]
        oth_is = [src[d] for d in trading_days if not tom[d] and d < OOS_START]
        tom_oos = [src[d] for d in trading_days if tom[d] and d >= OOS_START]
        oth_oos = [src[d] for d in trading_days if not tom[d] and d >= OOS_START]
        return tom_is, oth_is, tom_oos, oth_oos

    tom_is, oth_is, tom_oos, oth_oos = split(False)
    tom_is_n, oth_is_n, tom_oos_n, oth_oos_n = split(True)

    # Share of cumulative gross book return on TOM days (full sample)
    cum_tom = sum(book_ret[d] for d in trading_days if tom[d])
    cum_all = sum(book_ret[d] for d in trading_days)
    share = None if cum_all == 0 else cum_tom / cum_all

    # Always-hold vs TOM-only cumulative (OOS)
    oos_days = [d for d in trading_days if d >= OOS_START]
    always_oos = sum(book_ret[d] for d in oos_days)
    tom_only_oos = sum(book_ret[d] for d in oos_days if tom[d])

    events_lines = ["date,is_tom,book_ret_pct,book_net_pct,n_names\n"]
    for d in trading_days:
        events_lines.append(
            f"{d.isoformat()},{1 if tom[d] else 0},{book_ret[d]:.6f},"
            f"{book_net[d]:.6f},{len(signed_daily[d])}\n"
        )
    EVENTS.write_text("".join(events_lines))

    result = {
        "id": "H13",
        "title": "MOM-TOM: commodity TSMOM P&L on turn-of-month days",
        "status": "tested",
        "claim_tier": None,
        "confidence": "low",
        "data": {
            "prices": "Yahoo Finance chart API continuous futures (pre-specified panel)",
            "symbols_requested": PANEL,
            "symbols_loaded": sorted(series.keys()),
            "symbols_skipped": skipped,
            "n_book_days": len(trading_days),
            "first_book_day": trading_days[0].isoformat() if trading_days else None,
            "last_book_day": trading_days[-1].isoformat() if trading_days else None,
            "lookback_trading_days": LOOKBACK,
            "fee_assumption": (
                f"{FEE_BPS_RT:g} bps round-trip on days where any name flips sign "
                "(stated; not a fill model)"
            ),
        },
        "limitation": (
            "Yahoo continuous futures splice on roll days; commodity rolls often "
            "cluster near month-end, which is exactly the TOM window — the dominant "
            "look-alike risk. Equal-weight cross-section is not the Newedge Trend "
            "Index. No contract-level roll calendar. UK retail access not verified."
        ),
        "design": {
            "signal": (
                f"per-name sign of prior-{LOOKBACK}-day return; long if positive, "
                "short if negative; equal-weight across names with a signal"
            ),
            "tom_definition": "last 2 trading days of month + first trading day of next",
            "benchmark": "same TSMOM book on non-TOM days",
            "is_end": "2014-03-31",
            "oos_start": OOS_START.isoformat(),
            "source": (
                "ideas-2026-12-14-b.md H13 / Van Hemert SSRN 2515900 "
                "(MOM-TOM; CXO Advisory summary)"
            ),
        },
        "full_sample": {
            "tom_days": pack("tom", [book_ret[d] for d in trading_days if tom[d]]),
            "other_days": pack(
                "other", [book_ret[d] for d in trading_days if not tom[d]]
            ),
            "mean_spread_tom_minus_other_pp": (
                None
                if not trading_days
                else round(
                    mean([book_ret[d] for d in trading_days if tom[d]])  # type: ignore[arg-type]
                    - mean([book_ret[d] for d in trading_days if not tom[d]]),  # type: ignore[arg-type]
                    4,
                )
            ),
            "share_of_cumulative_return_on_tom_days": None
            if share is None
            else round(share, 4),
        },
        "in_sample_through_2014_03": {
            "tom_days": pack("tom_is", tom_is),
            "other_days": pack("other_is", oth_is),
            "mean_spread_pp": (
                None
                if not tom_is or not oth_is
                else round(mean(tom_is) - mean(oth_is), 4)  # type: ignore[arg-type]
            ),
        },
        "oos_2014_04_onward": {
            "tom_days": pack("tom_oos", tom_oos),
            "other_days": pack("other_oos", oth_oos),
            "mean_spread_pp": (
                None
                if not tom_oos or not oth_oos
                else round(mean(tom_oos) - mean(oth_oos), 4)  # type: ignore[arg-type]
            ),
            "tom_days_net_stated_fee": pack("tom_oos_net", tom_oos_n),
            "always_hold_cum_pct": round(always_oos, 4),
            "tom_only_cum_pct": round(tom_only_oos, 4),
            "tom_only_share_of_always_cum": (
                None if always_oos == 0 else round(tom_only_oos / always_oos, 4)
            ),
        },
        "headline": {},
        "verdict": "",
        "not_a_memecoin_tweak": True,
    }

    oos_tom = result["oos_2014_04_onward"]["tom_days"]
    oos_oth = result["oos_2014_04_onward"]["other_days"]
    spread = result["oos_2014_04_onward"]["mean_spread_pp"]
    result["headline"] = {
        "oos_tom_n": oos_tom["n"],
        "oos_tom_mean_pct": oos_tom["mean_pct"],
        "oos_tom_median_pct": oos_tom["median_pct"],
        "oos_tom_nw_t": oos_tom["nw_t_lag5"],
        "oos_other_mean_pct": oos_oth["mean_pct"],
        "oos_spread_pp": spread,
        "oos_tom_net_mean_pct": result["oos_2014_04_onward"]["tom_days_net_stated_fee"][
            "mean_pct"
        ],
        "full_share_cumret_on_tom": result["full_sample"][
            "share_of_cumulative_return_on_tom_days"
        ],
        "oos_tom_only_share_of_always_cum": result["oos_2014_04_onward"][
            "tom_only_share_of_always_cum"
        ],
        "n_symbols": len(series),
    }
    result["verdict"] = (
        f"OOS (2014-04+): TOM-day mean {oos_tom['mean_pct']}% vs other-day "
        f"{oos_oth['mean_pct']}% (spread {spread} pp, n_TOM={oos_tom['n']}, "
        f"NW t={oos_tom['nw_t_lag5']}). TOM-only share of OOS cumulative book "
        f"return: {result['oos_2014_04_onward']['tom_only_share_of_always_cum']}. "
        "Yahoo continuous-roll contamination of the TOM window remains open. "
        "Claim tier: none. Not counted in the memecoin tweak trial ledger."
    )
    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result["headline"], indent=2))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
