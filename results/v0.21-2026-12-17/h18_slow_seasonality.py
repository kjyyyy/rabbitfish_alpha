#!/usr/bin/env python3
"""H18 — Slow seasonality (day-of-year) on roll-free ETF total-return proxies.

Pre-registered (ideas-2026-12-17.md H18 / arXiv:2611.15657):
  - Features: day-of-year only (slow feature the source says can survive costs).
    Day-of-half-year is highly collinear; we fix DOY as the single feature.
  - Universe: liquid ETFs (no continuous-futures roll jumps): GLD, SLV, USO, UNG,
    DBA, DBC, TLT, IEF, SPY, EFA (Stooq daily; free, no signup).
  - Per ETF: expanding-window mean of next-day return by calendar day-of-year,
    using only years strictly before the forecast year (annual refit).
  - Signal: equal-weight cross-section of z-scored DOY forecasts / 40-day vol.
  - Execute at next close; fee 10 bp per side on turnover; OOS from 2015-01-01.
  - Baseline: same-turnover random-day placebo (shuffle DOY labels within year
    on the training window only, frozen seed).
  - One trial.

Caveats: ETF history much shorter than the futures sample in the paper; commodity
ETFs embed contango; heavy multiple-testing risk if features were searched; this
is a substitute universe. Claim tier: none unless OOS clears a simple t>2 vs flat
AND beats the placebo — still not Deflated Sharpe.

Usage:
  python3 h18_slow_seasonality.py
"""

from __future__ import annotations

import csv
import json
import math
import random
import statistics
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "h18_results.json"
EVENTS = HERE / "h18_events.csv"

# Pre-specified panel — do not add names after seeing results.
# Stooq CSV was blocked here (JS interstitial); Yahoo chart API is the free
# fallback named in ideas-2026-12-17.md. Same ETF tickers, adjusted closes.
PANEL = [
    "GLD",
    "SLV",
    "USO",
    "UNG",
    "DBA",
    "DBC",
    "TLT",
    "IEF",
    "SPY",
    "EFA",
]
OOS_START = date(2015, 1, 1)
FEE_BPS_ONE_SIDE = 10.0
VOL_WINDOW = 40
SEED = 20261217
# ~1990-01-01 through a fixed end (research day); do not extend after seeing results.
PERIOD1 = 631152000
PERIOD2 = 1765929600  # 2026-12-17 00:00 UTC


def fetch_yahoo(symbol: str) -> list[dict]:
    url = (
        f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
        f"?period1={PERIOD1}&period2={PERIOD2}&interval=1d&events=history"
    )
    req = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0 rabbitfish-alpha-research"}
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            payload = json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Yahoo HTTP {e.code} for {symbol}") from e
    result = payload.get("chart", {}).get("result") or []
    if not result:
        raise SystemExit(f"Yahoo empty for {symbol}")
    result = result[0]
    ts = result.get("timestamp") or []
    adj = (result.get("indicators", {}).get("adjclose") or [{}])[0].get("adjclose")
    quote = (result.get("indicators", {}).get("quote") or [{}])[0]
    closes = adj if adj else quote.get("close")
    if not closes:
        raise SystemExit(f"Yahoo no closes for {symbol}")
    rows = []
    for i, t in enumerate(ts):
        c = closes[i]
        if c is None:
            continue
        d = datetime.fromtimestamp(t, tz=timezone.utc).date()
        rows.append({"date": d, "close": float(c)})
    rows.sort(key=lambda r: r["date"])
    return rows


def newey_west_t(xs: list[float], lag: int = 5) -> float | None:
    n = len(xs)
    if n < lag + 3:
        return None
    m = statistics.mean(xs)
    gamma0 = sum((x - m) ** 2 for x in xs) / n
    var = gamma0
    for l in range(1, lag + 1):
        w = 1.0 - l / (lag + 1)
        cov = sum((xs[i] - m) * (xs[i - l] - m) for i in range(l, n)) / n
        var += 2 * w * cov
    if var <= 0:
        return None
    return m / math.sqrt(var / n)


def build_returns(panel: dict[str, list[dict]]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for sym, rows in panel.items():
        series = []
        for i in range(len(rows) - 1):
            c0, c1 = rows[i]["close"], rows[i + 1]["close"]
            if c0 <= 0:
                continue
            ret = (c1 / c0) - 1.0
            series.append(
                {
                    "date": rows[i]["date"],
                    "ret_next": ret,
                    "doy": rows[i]["date"].timetuple().tm_yday,
                    "close": c0,
                }
            )
        out[sym] = series
    return out


def expanding_doy_forecast(
    series: list[dict], *, shuffle_seed: int | None = None
) -> list[dict]:
    """Annual refit: mean next-day ret by DOY using only prior calendar years."""
    by_year: dict[int, list[dict]] = defaultdict(list)
    for r in series:
        by_year[r["date"].year].append(r)
    years = sorted(by_year)
    preds: list[dict] = []
    hist: list[dict] = []
    for y in years:
        # train on hist only
        train = list(hist)
        if shuffle_seed is not None and train:
            rng = random.Random(shuffle_seed + y)
            # shuffle DOY labels within each training year
            by_ty: dict[int, list[dict]] = defaultdict(list)
            for r in train:
                by_ty[r["date"].year].append(r)
            shuffled_train = []
            for _ty, rows in by_ty.items():
                doys = [r["doy"] for r in rows]
                rng.shuffle(doys)
                for r, d in zip(rows, doys, strict=True):
                    shuffled_train.append({**r, "doy": d})
            train = shuffled_train
        bucket: dict[int, list[float]] = defaultdict(list)
        for r in train:
            bucket[r["doy"]].append(r["ret_next"])
        means = {d: statistics.mean(xs) for d, xs in bucket.items() if xs}
        # vol from prior closes' next returns
        recent = train[-VOL_WINDOW:] if len(train) >= VOL_WINDOW else train
        if len(recent) >= 5:
            vol = statistics.pstdev([r["ret_next"] for r in recent]) or 1e-8
        else:
            vol = 1e-8
        for r in by_year[y]:
            if r["doy"] not in means:
                continue
            raw = means[r["doy"]]
            preds.append(
                {
                    "date": r["date"],
                    "ret_next": r["ret_next"],
                    "forecast": raw / vol,
                    "doy": r["doy"],
                }
            )
        hist.extend(by_year[y])
    return preds


def portfolio_pnl(
    forecasts: dict[str, list[dict]], *, fee_bps: float
) -> list[dict]:
    """Equal-weight cross-sectional signal; long/short by sign of forecast."""
    by_date: dict[date, list[tuple[str, dict]]] = defaultdict(list)
    for sym, rows in forecasts.items():
        for r in rows:
            by_date[r["date"]].append((sym, r))
    rows_out = []
    prev_w: dict[str, float] = {}
    for d in sorted(by_date):
        items = by_date[d]
        # z-score forecasts cross-sectionally
        vals = [r["forecast"] for _, r in items]
        if len(vals) < 3:
            continue
        mu = statistics.mean(vals)
        sd = statistics.pstdev(vals) or 1e-8
        weights: dict[str, float] = {}
        for sym, r in items:
            z = (r["forecast"] - mu) / sd
            weights[sym] = 1.0 if z > 0 else (-1.0 if z < 0 else 0.0)
        # equal gross
        gross = sum(abs(w) for w in weights.values()) or 1.0
        weights = {s: w / gross for s, w in weights.items()}
        # turnover vs previous
        names = set(weights) | set(prev_w)
        turnover = 0.5 * sum(abs(weights.get(s, 0.0) - prev_w.get(s, 0.0)) for s in names)
        fee = turnover * (fee_bps / 10000.0) * 2.0  # both sides approx via turnover
        gross_ret = 0.0
        for sym, r in items:
            gross_ret += weights.get(sym, 0.0) * r["ret_next"]
        net = gross_ret - fee
        rows_out.append(
            {
                "date": d.isoformat(),
                "n_names": len(items),
                "gross": gross_ret,
                "net": net,
                "turnover": turnover,
            }
        )
        prev_w = weights
    return rows_out


def summarize(xs: list[float], label: str) -> dict:
    if not xs:
        return {"label": label, "n": 0}
    m = statistics.mean(xs)
    return {
        "label": label,
        "n": len(xs),
        "mean_daily": round(m, 6),
        "ann_pct_approx": round(m * 252 * 100, 2),
        "nw_t": None if newey_west_t(xs) is None else round(newey_west_t(xs), 3),
        "hit_rate_pct": round(100.0 * sum(1 for x in xs if x > 0) / len(xs), 1),
    }


def main() -> None:
    panel_raw: dict[str, list[dict]] = {}
    fetch_errors: dict[str, str] = {}
    for sym in PANEL:
        try:
            rows = fetch_yahoo(sym)
            if len(rows) < 300:
                fetch_errors[sym] = f"too_short n={len(rows)}"
                continue
            panel_raw[sym] = rows
        except SystemExit as e:
            fetch_errors[sym] = str(e)
        except Exception as e:  # noqa: BLE001 — record and continue
            fetch_errors[sym] = repr(e)

    if len(panel_raw) < 5:
        result = {
            "id": "H18",
            "status": "queued",
            "why": "Yahoo fetch failed or panel too thin (Stooq was JS-blocked)",
            "fetch_errors": fetch_errors,
            "claim_tier": None,
        }
        OUT.write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result, indent=2))
        raise SystemExit(1)

    rets = build_returns(panel_raw)
    real_fc = {s: expanding_doy_forecast(series) for s, series in rets.items()}
    placebo_fc = {
        s: expanding_doy_forecast(series, shuffle_seed=SEED)
        for s, series in rets.items()
    }

    real_pnl = portfolio_pnl(real_fc, fee_bps=FEE_BPS_ONE_SIDE)
    placebo_pnl = portfolio_pnl(placebo_fc, fee_bps=FEE_BPS_ONE_SIDE)

    def split(rows: list[dict]) -> tuple[list[float], list[float]]:
        is_, oos = [], []
        for r in rows:
            d = date.fromisoformat(r["date"])
            (is_ if d < OOS_START else oos).append(r["net"])
        return is_, oos

    real_is, real_oos = split(real_pnl)
    plc_is, plc_oos = split(placebo_pnl)

    # Also report gross OOS for transparency
    real_oos_gross = [
        r["gross"]
        for r in real_pnl
        if date.fromisoformat(r["date"]) >= OOS_START
    ]

    with EVENTS.open("w", newline="") as f:
        w = csv.DictWriter(
            f, fieldnames=["date", "n_names", "gross", "net", "turnover"]
        )
        w.writeheader()
        for r in real_pnl:
            if date.fromisoformat(r["date"]) >= OOS_START:
                w.writerow(r)

    oos_t = newey_west_t(real_oos)
    clears_flat = oos_t is not None and oos_t > 2.0
    beats_placebo = (
        real_oos
        and plc_oos
        and statistics.mean(real_oos) > statistics.mean(plc_oos)
    )
    passes = bool(clears_flat and beats_placebo)

    result = {
        "id": "H18",
        "title": "Slow day-of-year seasonality on roll-free ETF panel",
        "status": "tested",
        "source": "ideas-2026-12-17.md H18; arXiv:2611.15657 (slow features)",
        "data": {
            "provider": "yahoo finance chart API (adj close); Stooq CSV JS-blocked",
            "panel": sorted(panel_raw),
            "fetch_errors": fetch_errors,
            "n_symbols_used": len(panel_raw),
        },
        "params": {
            "feature": "day_of_year",
            "oos_start": OOS_START.isoformat(),
            "fee_bps_one_side": FEE_BPS_ONE_SIDE,
            "vol_window": VOL_WINDOW,
            "seed": SEED,
            "placebo": "shuffle DOY labels within each training year",
            "execution": "signal on close d, earn ret into close d+1 (declared)",
        },
        "is_net": summarize(real_is, "IS net"),
        "oos_net": summarize(real_oos, "OOS net"),
        "oos_gross": summarize(real_oos_gross, "OOS gross"),
        "placebo_is_net": summarize(plc_is, "placebo IS net"),
        "placebo_oos_net": summarize(plc_oos, "placebo OOS net"),
        "clears_nw_t_gt_2_vs_flat": clears_flat,
        "beats_placebo_oos_mean": beats_placebo,
        "passes_pre_registered_bar": passes,
        "limitation": (
            "ETF substitute for futures panel; shorter history; commodity ETF contango; "
            "simple DOY mean is a coarse smoother; fees approximated via turnover; "
            "not Deflated Sharpe; Yahoo/Stooq terms — research use only."
        ),
        "verdict": (
            "OOS net must clear NW t>2 vs flat and beat the DOY-shuffle placebo. "
            f"{'PASS bar (still claim tier none — single substitute universe).' if passes else 'FAIL / does not clear bar.'}"
        ),
        "claim_tier": None,
        "confidence": "low",
        "events_csv": str(EVENTS.name),
        "one_line": (
            f"OOS net ann≈{(statistics.mean(real_oos)*252*100) if real_oos else float('nan'):.2f}% "
            f"NW t={None if oos_t is None else round(oos_t, 2)}; "
            f"placebo ann≈{(statistics.mean(plc_oos)*252*100) if plc_oos else float('nan'):.2f}%; "
            f"{'clears' if passes else 'fails'} pre-registered bar."
        ),
    }
    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    print(f"wrote {OUT} and {EVENTS}")


if __name__ == "__main__":
    main()
