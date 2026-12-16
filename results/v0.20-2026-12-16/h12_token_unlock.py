#!/usr/bin/env python3
"""H12 — Token-unlock avoidance overlay (crypto liquid alts).

Pre-registered rule (ideas-2026-12-14-b.md H12 / Animoca Brands Research 2025):
  - Tokens with a single-day unlock >1% of circulating underperform in a
    [-7, +7] calendar-day window around the unlock.
  - Overlay: equal-weight long-only panel, skip (redistribute) names inside
    such a window. Threshold 1% and window ±7 are fixed — do not optimise.
  - In-sample: before 2024-10-01 (Animoca sample end).
  - Out-of-sample: 2024-10-01 through latest.
  - Fee: 10 bps round-trip charged on days a name's inclusion flips
    (stated spot-taker assumption; not a fill model).

Data (no signup, no payment):
  - DefiLlama emissions JSON:
    https://defillama-datasets.llama.fi/emissions/{protocol}
    Daily unlock = sum across documentedData.data[*] of day-over-day delta of
    `unlocked` (rawEmission often equals cumulative unlocked in these files,
    so deltas are the reliable daily emission).
  - Circulating proxy = cumulative unlocked to date (matches supplyMetrics
    adjustedSupply when present).
  - Prices: Yahoo Finance chart API *-USD (same pattern as h5/h13).

Material bias: the DefiLlama emissions file is as-of today, not a historical
snapshot — schedule revisions are look-ahead. Declared in results.

Usage:
  python3 h12_token_unlock.py
"""

from __future__ import annotations

import csv
import json
import math
import statistics
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "h12_results.json"
EVENTS = HERE / "h12_events.csv"

# Pre-specified panel. Do not add / replace names after seeing returns.
PANEL: list[tuple[str, str]] = [
    ("aave", "AAVE-USD"),
    ("pendle", "PENDLE-USD"),
    ("ethena", "ENA-USD"),
    ("pyth", "PYTH-USD"),  # gecko_id pyth-network
    ("arbitrum", "ARB-USD"),
    ("aptos", "APT-USD"),
    ("sui", "SUI-USD"),
    ("sei", "SEI-USD"),
]

UNLOCK_PCT_THRESHOLD = 0.01  # pre-registered
WINDOW_DAYS = 7  # pre-registered ±7 calendar days
IS_END = date(2024, 9, 30)
OOS_START = date(2024, 10, 1)
FEE_BPS_RT = 10.0  # stated spot taker round-trip
EPS = 1e-12
UA = "Mozilla/5.0 rabbitfish-alpha-research"
SHARPE_DAYS = 365  # crypto calendar-day convention; stated in results
# Pre-specified Yahoo hygiene (not fitted to H12 returns): drop single-day
# |return| above this as continuous/spot artefacts. Skip a series if Yahoo's
# chart shortName does not contain the protocol key (catches wrong-asset
# tickers such as ARB-USD → "ARbit" rather than Arbitrum).
MAX_ABS_DAILY_RET_PCT = 100.0


def fetch_json(url: str, retries: int = 5) -> dict | list | None:
    """GET JSON with User-Agent and exponential backoff on 429/5xx."""
    last_err: Exception | None = None
    for attempt in range(retries):
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                return json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code == 404:
                return None
            if e.code in (429, 500, 502, 503, 504) and attempt + 1 < retries:
                time.sleep(2 ** attempt)
                continue
            raise
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            last_err = e
            if attempt + 1 < retries:
                time.sleep(2 ** attempt)
                continue
            raise
    if last_err:
        raise last_err
    return None


def fetch_emissions(protocol: str) -> dict | None:
    url = f"https://defillama-datasets.llama.fi/emissions/{protocol}"
    payload = fetch_json(url)
    if payload is None or not isinstance(payload, dict):
        return None
    return payload


def fetch_yahoo(symbol: str, period1: int, period2: int) -> tuple[list[dict], dict]:
    """Return (rows, meta). rows empty on missing chart."""
    url = (
        f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
        f"?period1={period1}&period2={period2}&interval=1d&events=history"
    )
    payload = fetch_json(url)
    if not isinstance(payload, dict):
        return [], {}
    result = (payload.get("chart") or {}).get("result") or []
    if not result:
        return [], {}
    result = result[0]
    meta = result.get("meta") or {}
    ts = result.get("timestamp") or []
    q = result["indicators"]["quote"][0]
    rows = []
    for i, t in enumerate(ts):
        c = q["close"][i]
        if c is None:
            continue
        d = datetime.fromtimestamp(t, timezone.utc).date()
        rows.append({"date": d, "close": float(c)})
    return rows, meta


def daily_unlocks_from_emissions(payload: dict) -> dict[date, float]:
    """Sum day-over-day delta(unlocked) across documentedData sections.

    rawEmission is often a copy of cumulative unlocked in these files; deltas
    of unlocked are the reliable daily unlock amounts. Matches adjustedSupply
    when cumulative is taken as circulating.
    """
    sections = (payload.get("documentedData") or {}).get("data") or []
    by_day: dict[date, float] = {}
    for sec in sections:
        rows = sec.get("data") or []
        prev = 0.0
        for row in rows:
            ts = row.get("timestamp")
            if ts is None:
                continue
            d = datetime.fromtimestamp(int(ts), timezone.utc).date()
            unlocked = float(row.get("unlocked") or 0.0)
            delta = unlocked - prev
            # Defensive: ignore tiny float noise / rare decreases
            if delta > EPS:
                by_day[d] = by_day.get(d, 0.0) + delta
            prev = unlocked
    return by_day


def circulating_and_unlock_pct(
    unlocks: dict[date, float],
) -> tuple[dict[date, float], dict[date, float]]:
    """Return (circulating_before_unlock, unlock_pct) keyed by calendar day."""
    circ: dict[date, float] = {}
    pct: dict[date, float] = {}
    cum = 0.0
    for d in sorted(unlocks):
        em = unlocks[d]
        circ_before = max(cum, EPS)
        circ[d] = circ_before
        pct[d] = em / circ_before if cum > EPS else (1.0 if em > EPS else 0.0)
        cum += em
    return circ, pct


def mean(xs: list[float]) -> float | None:
    return None if not xs else statistics.mean(xs)


def median(xs: list[float]) -> float | None:
    return None if not xs else statistics.median(xs)


def stdev(xs: list[float]) -> float | None:
    if len(xs) < 2:
        return None
    return statistics.stdev(xs)


def sharpe_like(xs: list[float], periods_per_year: int = SHARPE_DAYS) -> float | None:
    if len(xs) < 2:
        return None
    m = statistics.mean(xs)
    s = statistics.stdev(xs)
    if s <= 0:
        return None
    return (m / s) * math.sqrt(periods_per_year)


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
    sh = sharpe_like(xs)
    nw = newey_west_t(xs)
    return {
        "label": label,
        "n": len(xs),
        "mean_pct": None if not xs else round(mean(xs), 4),  # type: ignore[arg-type]
        "median_pct": None if not xs else round(median(xs), 4),  # type: ignore[arg-type]
        "std_pct": None if stdev(xs) is None else round(stdev(xs), 4),  # type: ignore[arg-type]
        "cum_pct": None if not xs else round(sum(xs), 4),
        "win_rate_pct": None
        if not xs
        else round(100.0 * sum(1 for x in xs if x > 0) / len(xs), 1),
        "sharpe_like_sqrt365": None if sh is None else round(sh, 3),
        "nw_t_lag5": None if nw is None else round(nw, 3),
    }


def pack_book(label: str, rets: list[float]) -> dict:
    """Book-level pack: cum is sum of daily % (simple, matches h5/h13 style)."""
    sh = sharpe_like(rets)
    return {
        "label": label,
        "n": len(rets),
        "mean_pct": None if not rets else round(statistics.mean(rets), 4),
        "median_pct": None if not rets else round(statistics.median(rets), 4),
        "std_pct": None if len(rets) < 2 else round(statistics.stdev(rets), 4),
        "cum_pct": None if not rets else round(sum(rets), 4),
        "sharpe_like_sqrt365": None if sh is None else round(sh, 3),
    }


def window_dates(event: date, half: int = WINDOW_DAYS) -> set[date]:
    return {event + timedelta(days=k) for k in range(-half, half + 1)}


def cum_return_on_calendar(
    close_by_date: dict[date, float],
    center: date,
    start_offset: int,
    end_offset: int,
) -> float | None:
    """Cumulative simple return from closest close on/before center+start
    to closest close on/before center+end. Returns percent.
    """
    d0 = center + timedelta(days=start_offset)
    d1 = center + timedelta(days=end_offset)
    # walk back to available closes
    c0 = None
    for back in range(0, 10):
        c0 = close_by_date.get(d0 - timedelta(days=back))
        if c0 is not None:
            break
    c1 = None
    for back in range(0, 10):
        c1 = close_by_date.get(d1 - timedelta(days=back))
        if c1 is not None:
            break
    if c0 is None or c1 is None or c0 <= 0:
        return None
    return 100.0 * (c1 / c0 - 1.0)


def main() -> None:
    as_of = datetime.now(timezone.utc)
    period1 = int(datetime(2018, 1, 1, tzinfo=timezone.utc).timestamp())
    period2 = int(as_of.timestamp())

    skips: list[dict] = []
    loaded: dict[str, dict] = {}  # protocol -> payload bits

    for protocol, yahoo in PANEL:
        try:
            em = fetch_emissions(protocol)
        except Exception as e:  # noqa: BLE001 — record and skip
            skips.append(
                {
                    "protocol": protocol,
                    "yahoo": yahoo,
                    "reason": f"emissions_fetch_error: {e}",
                }
            )
            continue
        if em is None:
            skips.append(
                {"protocol": protocol, "yahoo": yahoo, "reason": "emissions_404"}
            )
            continue
        unlocks = daily_unlocks_from_emissions(em)
        if not unlocks:
            skips.append(
                {
                    "protocol": protocol,
                    "yahoo": yahoo,
                    "reason": "emissions_empty_unlocks",
                }
            )
            continue
        circ, pct = circulating_and_unlock_pct(unlocks)

        try:
            prices, ymeta = fetch_yahoo(yahoo, period1, period2)
        except Exception as e:  # noqa: BLE001
            skips.append(
                {
                    "protocol": protocol,
                    "yahoo": yahoo,
                    "reason": f"yahoo_fetch_error: {e}",
                }
            )
            continue
        if len(prices) < 30:
            skips.append(
                {
                    "protocol": protocol,
                    "yahoo": yahoo,
                    "reason": f"yahoo_empty_or_short_n={len(prices)}",
                }
            )
            continue

        short = str(ymeta.get("shortName") or ymeta.get("symbol") or "").lower()
        # Require protocol key in Yahoo shortName (pre-specified identity check).
        # Special-case ethena: Yahoo often labels "Ethena USD" or "ENA USD".
        identity_ok = protocol.lower() in short
        if protocol == "ethena" and ("ethena" in short or "ena" in short):
            identity_ok = True
        if protocol == "pyth" and "pyth" in short:
            identity_ok = True
        if not identity_ok:
            skips.append(
                {
                    "protocol": protocol,
                    "yahoo": yahoo,
                    "reason": (
                        f"yahoo_wrong_asset_shortName={ymeta.get('shortName')!r} "
                        f"(expected to contain {protocol!r})"
                    ),
                }
            )
            continue

        close = {r["date"]: r["close"] for r in prices}
        # daily pct returns keyed by date of the later close; drop |r|>100% days
        rets: dict[date, float] = {}
        n_dropped_artefact = 0
        for i in range(1, len(prices)):
            c0, c1 = prices[i - 1]["close"], prices[i]["close"]
            if c0 <= 0:
                continue
            r = 100.0 * (c1 - c0) / c0
            if abs(r) > MAX_ABS_DAILY_RET_PCT:
                n_dropped_artefact += 1
                continue
            rets[prices[i]["date"]] = r
        if len(rets) < 30:
            skips.append(
                {
                    "protocol": protocol,
                    "yahoo": yahoo,
                    "reason": (
                        f"yahoo_too_few_clean_rets_n={len(rets)} "
                        f"dropped_artefact={n_dropped_artefact}"
                    ),
                }
            )
            continue

        big_events = sorted(d for d, p in pct.items() if p > UNLOCK_PCT_THRESHOLD)
        # Only keep events that fall within / near price history (±7 around)
        if prices:
            p0, p1 = prices[0]["date"], prices[-1]["date"]
            big_events = [
                d
                for d in big_events
                if (p0 - timedelta(days=WINDOW_DAYS))
                <= d
                <= (p1 + timedelta(days=WINDOW_DAYS))
            ]

        sm = em.get("supplyMetrics") or {}
        loaded[protocol] = {
            "yahoo": yahoo,
            "yahoo_shortName": ymeta.get("shortName"),
            "gecko_id": em.get("gecko_id"),
            "unlocks": unlocks,
            "circ": circ,
            "pct": pct,
            "close": close,
            "rets": rets,
            "price_dates": [r["date"] for r in prices],
            "big_events": big_events,
            "supplyMetrics": sm,
            "final_cum_unlocked": sum(unlocks.values()),
            "n_dropped_yahoo_artefact_days": n_dropped_artefact,
        }
        time.sleep(0.35)  # be polite to Yahoo / DefiLlama

    if len(loaded) < 3:
        raise SystemExit(
            f"too few panel names loaded ({len(loaded)}); skips={skips}"
        )

    # ---- Event study ----
    event_rows: list[dict] = []
    event_car_m7_p7: list[float] = []
    event_car_m7_m1: list[float] = []
    event_car_0_p7: list[float] = []
    # "Other" day CARs: random non-window centers with same CAR length, equal-weight
    # Simpler pre-registered contrast: mean daily return on unlock-window days
    # vs non-window days (equal-weight across names with a return that day).

    for protocol, info in loaded.items():
        for ev in info["big_events"]:
            car_full = cum_return_on_calendar(info["close"], ev, -WINDOW_DAYS, WINDOW_DAYS)
            car_pre = cum_return_on_calendar(info["close"], ev, -WINDOW_DAYS, -1)
            car_post = cum_return_on_calendar(info["close"], ev, 0, WINDOW_DAYS)
            row = {
                "protocol": protocol,
                "yahoo": info["yahoo"],
                "event_date": ev.isoformat(),
                "unlock_amount": round(info["unlocks"][ev], 6),
                "circulating_before": round(info["circ"][ev], 6),
                "unlock_pct": round(info["pct"][ev], 6),
                "car_m7_p7_pct": None if car_full is None else round(car_full, 4),
                "car_m7_m1_pct": None if car_pre is None else round(car_pre, 4),
                "car_0_p7_pct": None if car_post is None else round(car_post, 4),
                "sample": "IS" if ev < OOS_START else "OOS",
            }
            event_rows.append(row)
            if car_full is not None:
                event_car_m7_p7.append(car_full)
            if car_pre is not None:
                event_car_m7_m1.append(car_pre)
            if car_post is not None:
                event_car_0_p7.append(car_post)

    # Build per-name unlock-window mask (calendar days)
    in_window: dict[str, set[date]] = {}
    for protocol, info in loaded.items():
        win: set[date] = set()
        for ev in info["big_events"]:
            win |= window_dates(ev)
        in_window[protocol] = win

    # Panel calendar = union of return dates
    all_days = sorted({d for info in loaded.values() for d in info["rets"]})

    # Equal-weight mean daily return on window vs non-window name-days
    window_name_day_rets: list[float] = []
    other_name_day_rets: list[float] = []
    for protocol, info in loaded.items():
        win = in_window[protocol]
        for d, r in info["rets"].items():
            if d in win:
                window_name_day_rets.append(r)
            else:
                other_name_day_rets.append(r)

    # ---- Overlay: EW long-only vs unlock-avoidance ----
    baseline_ret: dict[date, float] = {}
    overlay_ret_gross: dict[date, float] = {}
    overlay_ret_net: dict[date, float] = {}
    included_prev: dict[str, bool] = {p: True for p in loaded}  # start invested

    for d in all_days:
        base_xs: list[float] = []
        over_xs: list[float] = []
        flips = 0
        for protocol, info in loaded.items():
            r = info["rets"].get(d)
            if r is None:
                continue
            base_xs.append(r)
            included = d not in in_window[protocol]
            if included:
                over_xs.append(r)
            if included != included_prev[protocol]:
                flips += 1
            included_prev[protocol] = included

        if not base_xs:
            continue
        baseline_ret[d] = statistics.mean(base_xs)
        if over_xs:
            n_over = len(over_xs)
            gross = statistics.mean(over_xs)
            # Each flip: pay RT fee on that name's equal weight ≈ 1/n_over of book
            book_fee_pct = (flips / n_over) * (FEE_BPS_RT / 100.0)
            overlay_ret_gross[d] = gross
            overlay_ret_net[d] = gross - book_fee_pct
        else:
            # All names in unlock windows → cash; fee on flips vs prior inclusion
            n_base = len(base_xs)
            book_fee_pct = (flips / max(n_base, 1)) * (FEE_BPS_RT / 100.0)
            overlay_ret_gross[d] = 0.0
            overlay_ret_net[d] = 0.0 - book_fee_pct

    def slice_rets(book: dict[date, float], start: date | None, end: date | None) -> list[float]:
        out = []
        for d, r in sorted(book.items()):
            if start is not None and d < start:
                continue
            if end is not None and d > end:
                continue
            out.append(r)
        return out

    is_base = slice_rets(baseline_ret, None, IS_END)
    is_over_g = slice_rets(overlay_ret_gross, None, IS_END)
    is_over_n = slice_rets(overlay_ret_net, None, IS_END)
    oos_base = slice_rets(baseline_ret, OOS_START, None)
    oos_over_g = slice_rets(overlay_ret_gross, OOS_START, None)
    oos_over_n = slice_rets(overlay_ret_net, OOS_START, None)

    # Event study IS/OOS splits
    def event_cars(sample: str, field: str) -> list[float]:
        return [
            float(r[field])
            for r in event_rows
            if r["sample"] == sample and r[field] is not None
        ]

    # Write events CSV
    with EVENTS.open("w", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "protocol",
                "yahoo",
                "event_date",
                "unlock_amount",
                "circulating_before",
                "unlock_pct",
                "car_m7_p7_pct",
                "car_m7_m1_pct",
                "car_0_p7_pct",
                "sample",
            ],
        )
        w.writeheader()
        for r in sorted(event_rows, key=lambda x: (x["event_date"], x["protocol"])):
            w.writerow(r)

    panel_loaded = [
        {
            "protocol": p,
            "yahoo": info["yahoo"],
            "yahoo_shortName": info.get("yahoo_shortName"),
            "gecko_id": info["gecko_id"],
            "n_price_days": len(info["price_dates"]),
            "n_clean_return_days": len(info["rets"]),
            "n_dropped_yahoo_artefact_days": info.get("n_dropped_yahoo_artefact_days"),
            "first_price": info["price_dates"][0].isoformat(),
            "last_price": info["price_dates"][-1].isoformat(),
            "n_big_unlock_events": len(info["big_events"]),
            "final_cum_unlocked": round(info["final_cum_unlocked"], 4),
            "adjustedSupply": (info["supplyMetrics"] or {}).get("adjustedSupply"),
        }
        for p, info in sorted(loaded.items())
    ]

    oos_base_pack = pack_book("oos_baseline_ew", oos_base)
    oos_over_g_pack = pack_book("oos_overlay_gross", oos_over_g)
    oos_over_n_pack = pack_book("oos_overlay_net_10bps_rt", oos_over_n)
    is_base_pack = pack_book("is_baseline_ew", is_base)
    is_over_g_pack = pack_book("is_overlay_gross", is_over_g)
    is_over_n_pack = pack_book("is_overlay_net_10bps_rt", is_over_n)

    def spread(a: dict, b: dict, key: str = "mean_pct") -> float | None:
        if a.get(key) is None or b.get(key) is None:
            return None
        return round(float(a[key]) - float(b[key]), 4)

    oos_mean_lift_g = spread(oos_over_g_pack, oos_base_pack)
    oos_mean_lift_n = spread(oos_over_n_pack, oos_base_pack)
    oos_cum_lift_g = spread(oos_over_g_pack, oos_base_pack, "cum_pct")
    oos_cum_lift_n = spread(oos_over_n_pack, oos_base_pack, "cum_pct")

    # Verdict heuristic: overlay should lift OOS mean and/or Sharpe vs baseline;
    # event CARs should be negative if mechanism holds. Claim only if both lean
    # the right way with non-trivial OOS N — still conservative / no claim tier.
    event_oos_full = event_cars("OOS", "car_m7_p7_pct")
    mechanism_sign_ok = (
        bool(event_oos_full) and statistics.mean(event_oos_full) < 0
    ) or (
        bool(window_name_day_rets)
        and bool(other_name_day_rets)
        and statistics.mean(window_name_day_rets) < statistics.mean(other_name_day_rets)
    )
    overlay_oos_ok = (
        oos_mean_lift_g is not None
        and oos_mean_lift_g > 0
        and oos_over_g_pack.get("sharpe_like_sqrt365") is not None
        and oos_base_pack.get("sharpe_like_sqrt365") is not None
        and oos_over_g_pack["sharpe_like_sqrt365"] > oos_base_pack["sharpe_like_sqrt365"]
    )

    if mechanism_sign_ok and overlay_oos_ok:
        status = "tested"
        confidence = "low"
        claim_tier = None
        verdict_core = (
            f"OOS overlay gross mean {oos_over_g_pack['mean_pct']}% vs baseline "
            f"{oos_base_pack['mean_pct']}% (lift {oos_mean_lift_g} pp); "
            f"cum {oos_over_g_pack['cum_pct']}% vs {oos_base_pack['cum_pct']}% "
            f"(lift {oos_cum_lift_g} pp). Mechanism direction partly supported, but "
            f"schedule look-ahead and small panel block any claim."
        )
    elif oos_mean_lift_g is not None and oos_mean_lift_g <= 0:
        status = "tested"
        confidence = "low"
        claim_tier = None
        verdict_core = (
            f"OOS overlay gross mean {oos_over_g_pack['mean_pct']}% vs baseline "
            f"{oos_base_pack['mean_pct']}% (lift {oos_mean_lift_g} pp) — no lift. "
            f"Claim tier: none."
        )
    else:
        status = "tested_partial"
        confidence = "low"
        claim_tier = None
        verdict_core = (
            f"OOS overlay gross mean {oos_over_g_pack['mean_pct']}% vs baseline "
            f"{oos_base_pack['mean_pct']}% (lift {oos_mean_lift_g} pp). "
            f"Partial / mixed; schedule look-ahead is material. Claim tier: none."
        )

    results = {
        "id": "H12",
        "title": "Token-unlock avoidance overlay (>1% unlock, ±7d window)",
        "status": status,
        "claim_tier": claim_tier,
        "confidence": confidence,
        "data": {
            "emissions": "DefiLlama emissions JSON documentedData delta(unlocked)",
            "emissions_url_template": "https://defillama-datasets.llama.fi/emissions/{protocol}",
            "emissions_as_of_utc": as_of.isoformat(),
            "prices": "Yahoo Finance chart API *-USD daily",
            "panel_requested": [{"protocol": p, "yahoo": y} for p, y in PANEL],
            "panel_loaded": panel_loaded,
            "panel_skipped": skips,
            "n_big_unlock_events": len(event_rows),
            "n_book_days": len(baseline_ret),
            "first_book_day": all_days[0].isoformat() if all_days else None,
            "last_book_day": all_days[-1].isoformat() if all_days else None,
            "fee_assumption": (
                f"{FEE_BPS_RT:.0f} bps round-trip on days a name's inclusion flips "
                "(stated spot taker; not a fill model)"
            ),
            "sharpe_convention": f"mean/std * sqrt({SHARPE_DAYS}) on daily % returns",
            "yahoo_artefact_filter": (
                f"drop days with |daily return| > {MAX_ABS_DAILY_RET_PCT:.0f}%; "
                "skip series whose Yahoo shortName lacks the protocol key "
                "(do not substitute alternate Yahoo coin-id tickers after the fact)"
            ),
        },
        "limitation": (
            "MATERIAL LOOK-AHEAD: DefiLlama emissions files are current as-of today, "
            "not historically snapshotted — revised schedules contaminate past events. "
            "Yahoo continuous/spot USD pairs can have gaps and corporate-action artefacts; "
            f"days with |r|>{MAX_ABS_DAILY_RET_PCT:.0f}% are dropped. "
            "Small fixed panel (not the Animoca 89-token universe); several suggested "
            "Yahoo tickers 404 or resolve to the wrong asset and are skipped without "
            "replacement. Multiple-testing: this is one hypothesis trial, not counted "
            "in the 67 memecoin gate trials. Fees/slippage beyond the stated 10 bps RT "
            "are ignored."
        ),
        "design": {
            "threshold_unlock_pct_of_circulating": UNLOCK_PCT_THRESHOLD,
            "window_calendar_days": WINDOW_DAYS,
            "circulating_proxy": "cumulative unlocked to date (pre-day)",
            "daily_unlock": "sum across sections of max(delta unlocked, 0)",
            "overlay": (
                "equal-weight long-only panel; skip names inside a >1% unlock "
                "[-7,+7] window and redistribute across remaining names; cash if none"
            ),
            "is_end": IS_END.isoformat(),
            "oos_start": OOS_START.isoformat(),
            "source": "ideas-2026-12-14-b.md H12 / Animoca Brands Research 2025",
            "pre_registered": True,
            "not_optimised": True,
        },
        "event_study": {
            "full_sample": {
                "n_events": len(event_rows),
                "car_m7_p7": pack("car_m7_p7", event_car_m7_p7),
                "car_m7_m1": pack("car_m7_m1", event_car_m7_m1),
                "car_0_p7": pack("car_0_p7", event_car_0_p7),
                "unlock_window_name_day_rets": pack(
                    "unlock_window_days", window_name_day_rets
                ),
                "other_name_day_rets": pack("other_days", other_name_day_rets),
                "mean_spread_window_minus_other_pp": (
                    None
                    if not window_name_day_rets or not other_name_day_rets
                    else round(
                        statistics.mean(window_name_day_rets)
                        - statistics.mean(other_name_day_rets),
                        4,
                    )
                ),
            },
            "in_sample_before_2024_10": {
                "n_events": sum(1 for r in event_rows if r["sample"] == "IS"),
                "car_m7_p7": pack("car_m7_p7_is", event_cars("IS", "car_m7_p7_pct")),
                "car_m7_m1": pack("car_m7_m1_is", event_cars("IS", "car_m7_m1_pct")),
                "car_0_p7": pack("car_0_p7_is", event_cars("IS", "car_0_p7_pct")),
            },
            "oos_2024_10_onward": {
                "n_events": sum(1 for r in event_rows if r["sample"] == "OOS"),
                "car_m7_p7": pack("car_m7_p7_oos", event_cars("OOS", "car_m7_p7_pct")),
                "car_m7_m1": pack("car_m7_m1_oos", event_cars("OOS", "car_m7_m1_pct")),
                "car_0_p7": pack("car_0_p7_oos", event_cars("OOS", "car_0_p7_pct")),
            },
        },
        "overlay": {
            "in_sample_before_2024_10": {
                "baseline_ew": is_base_pack,
                "unlock_avoid_gross": is_over_g_pack,
                "unlock_avoid_net_10bps_rt": is_over_n_pack,
                "mean_lift_gross_pp": spread(is_over_g_pack, is_base_pack),
                "cum_lift_gross_pp": spread(is_over_g_pack, is_base_pack, "cum_pct"),
            },
            "oos_2024_10_onward": {
                "baseline_ew": oos_base_pack,
                "unlock_avoid_gross": oos_over_g_pack,
                "unlock_avoid_net_10bps_rt": oos_over_n_pack,
                "mean_lift_gross_pp": oos_mean_lift_g,
                "mean_lift_net_pp": oos_mean_lift_n,
                "cum_lift_gross_pp": oos_cum_lift_g,
                "cum_lift_net_pp": oos_cum_lift_n,
            },
        },
        "headline": {
            "oos_baseline_mean_pct": oos_base_pack["mean_pct"],
            "oos_overlay_gross_mean_pct": oos_over_g_pack["mean_pct"],
            "oos_overlay_net_mean_pct": oos_over_n_pack["mean_pct"],
            "oos_mean_lift_gross_pp": oos_mean_lift_g,
            "oos_mean_lift_net_pp": oos_mean_lift_n,
            "oos_baseline_cum_pct": oos_base_pack["cum_pct"],
            "oos_overlay_gross_cum_pct": oos_over_g_pack["cum_pct"],
            "oos_overlay_net_cum_pct": oos_over_n_pack["cum_pct"],
            "oos_cum_lift_gross_pp": oos_cum_lift_g,
            "oos_baseline_sharpe_sqrt365": oos_base_pack["sharpe_like_sqrt365"],
            "oos_overlay_gross_sharpe_sqrt365": oos_over_g_pack["sharpe_like_sqrt365"],
            "oos_overlay_net_sharpe_sqrt365": oos_over_n_pack["sharpe_like_sqrt365"],
            "oos_n_events": sum(1 for r in event_rows if r["sample"] == "OOS"),
            "oos_event_car_m7_p7_mean_pct": pack(
                "x", event_cars("OOS", "car_m7_p7_pct")
            )["mean_pct"],
            "n_panel_loaded": len(loaded),
            "n_panel_skipped": len(skips),
        },
        "verdict": (
            verdict_core
            + " Not counted in the memecoin tweak trial ledger. "
            + "Schedule look-ahead (current DefiLlama file) is a material bias."
        ),
        "not_a_memecoin_tweak": True,
        "events_file": "h12_events.csv",
    }

    # Clean pack() cum_pct weirdness — rewrite pack to be simpler was intended;
    # ensure pack outputs are sane (cum = sum of daily %).
    OUT.write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps({"wrote": str(OUT), "events": str(EVENTS), "headline": results["headline"], "status": status, "verdict": results["verdict"]}, indent=2))


if __name__ == "__main__":
    main()
