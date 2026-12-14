#!/usr/bin/env python3
"""H10: extreme-negative Binance BTCUSDT funding vs next-24h spot return.

Pre-registered in sources/ideas-2026-12-14.md (rank 10). One decile cutoff.
Not a grok-preflight tweak and not added to results/TWEAKS.md trial count.

Free data only: https://data.binance.vision/ monthly (and daily, for the
current month) USDT-M fundingRate and spot 1h klines for BTCUSDT.
No signup, no key, no orders.

Rule (fixed before looking at this download):
  At each funding timestamp T, rank the funding rate against funding prints
  in [T-180d, T). Signal when the current rate is at or below the 10th
  percentile of that window, the window reaches back a full 180 days, and
  it has at least 300 prints. Outcome is the BTCUSDT spot simple return from
  the 1h candle open at T to the 1h candle open at T+24h.
  Train: T < 2024-01-01. Test: T >= 2024-01-01.
  Pre-registered contrast (same hypothesis text): rate at or above the 90th
  percentile. Not a second searched cutoff.
  Cost assumption, labelled as such: 10 bps spot taker each side (20 bps
  round trip), subtracted from the simple return. Gross is also reported.
"""

from __future__ import annotations

import csv
import io
import json
import math
import random
import statistics
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE = Path("/tmp/h10-binance")
OUT_JSON = HERE / "h10_results.json"
OUT_CSV = HERE / "h10_events.csv"

BASE = "https://data.binance.vision/data"
TRAIN_END = datetime(2024, 1, 1, tzinfo=timezone.utc).timestamp() * 1000
DAY_MS = 24 * 60 * 60 * 1000
HOUR_MS = 60 * 60 * 1000
WINDOW_MS = 180 * DAY_MS
FEE_PER_SIDE = 0.001  # assumed Binance spot VIP0 taker, 10 bps
ROUND_TRIP = 2 * FEE_PER_SIDE
SEED = 20261214
MIN_PRIOR = 300


def months(start: tuple[int, int], end: tuple[int, int]) -> list[str]:
    y, m = start
    out = []
    while (y, m) <= end:
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def fetch(url: str, dest: Path) -> bool:
    if dest.exists() and dest.stat().st_size > 0:
        return True
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        urllib.request.urlretrieve(url, dest)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return False
        raise
    return dest.exists() and dest.stat().st_size > 0


def read_zip_csv(path: Path) -> list[list[str]]:
    with zipfile.ZipFile(path) as zf:
        name = zf.namelist()[0]
        raw = zf.read(name).decode("utf-8", errors="replace")
    rows = list(csv.reader(io.StringIO(raw)))
    if rows and rows[0] and not rows[0][0][:1].isdigit():
        rows = rows[1:]
    return rows


def load_funding() -> list[tuple[int, float]]:
    """(calc_time_ms, funding_rate) sorted, deduped."""
    points: dict[int, float] = {}
    for ym in months((2019, 9), (2026, 11)):
        url = (
            f"{BASE}/futures/um/monthly/fundingRate/BTCUSDT/"
            f"BTCUSDT-fundingRate-{ym}.zip"
        )
        dest = CACHE / f"funding-{ym}.zip"
        if not fetch(url, dest):
            continue
        for row in read_zip_csv(dest):
            if len(row) < 2:
                continue
            ts = to_ms(int(float(row[0])))
            # monthly files are calc_time, funding_interval_hours, last_funding_rate
            rate = float(row[-1])
            points[ts] = rate
    # Current month is published as daily files, not a monthly zip.
    for day in range(1, 15):
        stamp = f"2026-12-{day:02d}"
        url = (
            f"{BASE}/futures/um/daily/fundingRate/BTCUSDT/"
            f"BTCUSDT-fundingRate-{stamp}.zip"
        )
        dest = CACHE / f"funding-{stamp}.zip"
        if not fetch(url, dest):
            continue
        for row in read_zip_csv(dest):
            if len(row) < 2:
                continue
            ts = to_ms(int(float(row[0])))
            points[ts] = float(row[-1])
    return sorted(points.items())


def load_opens() -> dict[int, float]:
    """1h candle open_time_ms -> open price."""
    opens: dict[int, float] = {}
    for ym in months((2019, 9), (2026, 11)):
        url = f"{BASE}/spot/monthly/klines/BTCUSDT/1h/BTCUSDT-1h-{ym}.zip"
        dest = CACHE / f"kline-{ym}.zip"
        if not fetch(url, dest):
            continue
        for row in read_zip_csv(dest):
            if len(row) < 2:
                continue
            opens[to_ms(int(float(row[0])))] = float(row[1])
    for day in range(1, 15):
        stamp = f"2026-12-{day:02d}"
        url = f"{BASE}/spot/daily/klines/BTCUSDT/1h/BTCUSDT-1h-{stamp}.zip"
        dest = CACHE / f"kline-{stamp}.zip"
        if not fetch(url, dest):
            continue
        for row in read_zip_csv(dest):
            if len(row) < 2:
                continue
            opens[to_ms(int(float(row[0])))] = float(row[1])
    return opens


def to_ms(ts: int) -> int:
    """Binance bulk klines switch from milliseconds to microseconds in 2025."""
    while ts > 10**14:
        ts //= 1000
    return ts


def snap_hour(ts: int) -> int | None:
    """Binance funding calc_time is sometimes 1 ms past the hour. Snap those."""
    snapped = int(round(ts / HOUR_MS) * HOUR_MS)
    if abs(snapped - ts) > 5_000:
        return None
    return snapped


def percentile(xs: list[float], q: float) -> float:
    s = sorted(xs)
    k = (len(s) - 1) * (q / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return s[int(k)]
    return s[f] * (c - k) + s[c] * (k - f)


def newey_west_t(values: list[float], lag: int = 2) -> float | None:
    n = len(values)
    if n < 3:
        return None
    mean = statistics.fmean(values)
    demeaned = [v - mean for v in values]
    gamma0 = sum(d * d for d in demeaned) / n
    var = gamma0
    for L in range(1, lag + 1):
        w = 1.0 - L / (lag + 1.0)
        gamma = sum(demeaned[i] * demeaned[i - L] for i in range(L, n)) / n
        var += 2.0 * w * gamma
    if var <= 0:
        return None
    se = math.sqrt(var / n)
    if se == 0:
        return None
    return mean / se


def pack(rows: list[dict[str, float | int | str]], key: str) -> dict[str, float | int | None]:
    xs = [float(r[key]) for r in rows]
    if not xs:
        return {"n": 0, "mean": None, "median": None, "win_rate": None, "nw_t_lag2": None}
    wins = sum(1 for x in xs if x > 0)
    return {
        "n": len(xs),
        "mean": round(statistics.fmean(xs), 6),
        "median": round(statistics.median(xs), 6),
        "win_rate": round(wins / len(xs), 4),
        "nw_t_lag2": None
        if newey_west_t(xs) is None
        else round(float(newey_west_t(xs)), 3),
    }


def slice_rows(rows: list[dict[str, float | int | str]], start_ms: float | None, end_ms: float | None):
    out = []
    for r in rows:
        ts = int(r["ts_ms"])
        if start_ms is not None and ts < start_ms:
            continue
        if end_ms is not None and ts >= end_ms:
            continue
        out.append(r)
    return out


def main() -> None:
    funding = load_funding()
    opens = load_opens()
    if len(funding) < MIN_PRIOR:
        raise SystemExit(f"funding history too short: {len(funding)}")

    snapped_funding: list[tuple[int, float]] = []
    dropped_offhour = 0
    for ts, rate in funding:
        snapped = snap_hour(ts)
        if snapped is None:
            dropped_offhour += 1
            continue
        snapped_funding.append((snapped, rate))
    # Last print wins if two raw timestamps snap to one hour.
    dedup: dict[int, float] = {}
    for ts, rate in snapped_funding:
        dedup[ts] = rate
    funding = sorted(dedup.items())

    events: list[dict[str, float | int | str]] = []
    missed_price = 0
    # Two-pointer over the sorted funding list for the trailing window.
    left = 0
    for i, (ts, rate) in enumerate(funding):
        while left < i and funding[left][0] < ts - WINDOW_MS:
            left += 1
        prior = [funding[j][1] for j in range(left, i)]
        if len(prior) < MIN_PRIOR:
            continue
        if funding[left][0] > ts - WINDOW_MS:
            # Window does not reach a full 180 days back.
            continue
        px0 = opens.get(ts)
        px1 = opens.get(ts + DAY_MS)
        if px0 is None or px1 is None or px0 <= 0:
            missed_price += 1
            continue
        gross = px1 / px0 - 1.0
        lo = percentile(prior, 10)
        hi = percentile(prior, 90)
        band = "low" if rate <= lo else ("high" if rate >= hi else "mid")
        events.append(
            {
                "ts_ms": ts,
                "ts_utc": datetime.fromtimestamp(ts / 1000, timezone.utc).strftime(
                    "%Y-%m-%dT%H:%M:%SZ"
                ),
                "funding_rate": rate,
                "p10": lo,
                "p90": hi,
                "band": band,
                "gross_ret": gross,
                "net_ret": gross - ROUND_TRIP,
                "hour_utc": datetime.fromtimestamp(ts / 1000, timezone.utc).hour,
            }
        )

    def report(rows: list[dict[str, float | int | str]]) -> dict[str, object]:
        low = [r for r in rows if r["band"] == "low"]
        high = [r for r in rows if r["band"] == "high"]
        low00 = [r for r in low if int(r["hour_utc"]) == 0]
        uncond = pack(rows, "gross_ret")
        # One pre-registered random draw with the same count as the low-decile set.
        rng = random.Random(SEED)
        draw_n = len(low)
        draw = rng.sample(rows, draw_n) if draw_n and len(rows) >= draw_n else []
        return {
            "n_events_with_24h": len(rows),
            "unconditional_gross": uncond,
            "low_decile_gross": pack(low, "gross_ret"),
            "low_decile_net_20bps": pack(low, "net_ret"),
            "high_decile_gross": pack(high, "gross_ret"),
            "high_decile_net_20bps": pack(high, "net_ret"),
            "low_decile_00utc_only_gross": pack(low00, "gross_ret"),
            "random_draw_same_n_gross": pack(draw, "gross_ret"),
            "low_minus_uncond_mean_gross": (
                None
                if not low or uncond["mean"] is None
                else round(float(pack(low, "gross_ret")["mean"]) - float(uncond["mean"]), 6)
            ),
        }

    test_rows = slice_rows(events, TRAIN_END, None)
    train_rows = slice_rows(events, None, TRAIN_END)
    first = events[0]["ts_utc"] if events else None
    last = events[-1]["ts_utc"] if events else None
    low_test = [r for r in test_rows if r["band"] == "low"]
    low_mean = pack(low_test, "net_ret")["mean"]
    # Honest read, written after the numbers exist but the decision rule was
    # fixed: no promotion unless test-set net mean is positive AND the
    # Newey-West t on gross is large. This sample is one hypothesis.
    result = {
        "id": "H10",
        "title": "Extreme-negative BTCUSDT funding, next 24h spot return",
        "status": "tested",
        "claim_tier": None,
        "confidence": "low",
        "data": {
            "source": "https://data.binance.vision/",
            "funding": "futures/um fundingRate BTCUSDT",
            "spot": "spot/klines BTCUSDT 1h open-to-open 24h",
            "n_funding_prints": len(funding),
            "n_hourly_opens": len(opens),
            "dropped_off_hour": dropped_offhour,
            "missed_price": missed_price,
            "last_funding_utc": datetime.fromtimestamp(
                funding[-1][0] / 1000, timezone.utc
            ).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "last_open_utc": datetime.fromtimestamp(
                max(opens) / 1000, timezone.utc
            ).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "first_scored_utc": first,
            "last_scored_utc": last,
            "fee_assumption": (
                "10 bps per side spot taker (20 bps round trip) subtracted from "
                "the simple return. Assumption, not an account fill. Gross is "
                "the fee-free figure."
            ),
        },
        "rule": {
            "window_days": 180,
            "min_prior_prints": MIN_PRIOR,
            "low_decile": "rate <= trailing p10, current print excluded",
            "high_decile_contrast": "rate >= trailing p90",
            "split": "train T<2024-01-01, test T>=2024-01-01",
            "seed_random_draw": SEED,
            "overlap": (
                "Funding every 8h and a 24h return overlap. nw_t_lag2 is a "
                "Newey-West t on the event series with Bartlett lag 2. "
                "00:00 UTC rows are the non-overlapping companion of the same rule."
            ),
        },
        "train_2019_2023": report(train_rows),
        "test_2024_2026": report(test_rows),
        "headline": report(test_rows),
        "verdict": (
            "Test window is the only window that can support a claim. "
            "Train is a replication description, not a licence to retune the decile. "
            "No other cutoff was tried. Claim tier stays none: one asset, overlapping "
            "returns, a published and contested effect, and a fee assumption."
        ),
    }
    # Attach a one-line decision without changing the rule.
    test_net = result["test_2024_2026"]["low_decile_net_20bps"]
    test_gross = result["test_2024_2026"]["low_decile_gross"]
    result["beats_unconditional_on_test_gross_mean"] = (
        result["test_2024_2026"]["low_minus_uncond_mean_gross"] is not None
        and float(result["test_2024_2026"]["low_minus_uncond_mean_gross"]) > 0
    )
    result["test_low_net_mean"] = test_net["mean"]
    result["test_low_gross_nw_t"] = test_gross["nw_t_lag2"]
    result["promoted"] = False
    OUT_JSON.write_text(json.dumps(result, indent=2) + "\n")
    with OUT_CSV.open("w", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "ts_utc",
                "funding_rate",
                "p10",
                "p90",
                "band",
                "gross_ret",
                "net_ret",
                "hour_utc",
            ],
        )
        w.writeheader()
        for r in events:
            w.writerow({k: r[k] for k in w.fieldnames})
    print(
        f"funding={len(funding)} opens={len(opens)} scored={len(events)} "
        f"{first} -> {last}"
    )
    print("test", json.dumps(result["test_2024_2026"], indent=2))
    print("train low gross", result["train_2019_2023"]["low_decile_gross"])
    print("wrote", OUT_JSON, "csv_rows", len(events), "net_mean_unused", low_mean)


if __name__ == "__main__":
    main()
