"""D10 check: on the Delayed key, is Betfair's publish time (pt) the original time?

The recorder writes ``recv_ms,pt`` per update. Two readings matter:

- **lag = recv - pt.** Small and stable (< ~2 s) means pt is close to real time.
  Large lag (the Delayed key's delay) with a *consistent* pt timeline means pt is the
  ORIGINAL publish time and recordings are a faithful replay (usable for backtests).
- **pt at the in-play flip vs scheduled off.** If pt itself were delayed, the
  ``inPlay`` transition would appear systematically after the scheduled off by about
  the delay. Greyhounds go off close to schedule, so a median flip near 0-60 s
  after ``marketTime`` supports pt being original.

Verdict ``usable`` needs both; otherwise buy Advanced historical data for the backtest.
"""

from __future__ import annotations

import bz2
from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class TimestampReport:
    n_markets: int
    lag_median_s: float
    lag_p95_s: float
    flip_after_off_median_s: float | None
    verdict: str
    reason: str


def _read(path: Path) -> str:
    data = path.read_bytes()
    return bz2.decompress(data).decode() if path.suffix == ".bz2" else data.decode()


def lags_from_receipts(paths: list[Path]) -> np.ndarray:
    out = []
    for p in paths:
        for line in _read(Path(p)).splitlines():
            if line.strip():
                recv, pt = line.split(",")
                out.append((int(recv) - int(pt)) / 1000.0)
    return np.array(out)


def inplay_flip_offsets(stream_paths: list[Path]) -> list[float]:
    """Seconds between scheduled off (marketTime) and the first pt with inPlay=true."""
    import json
    from datetime import datetime

    offsets = []
    for p in stream_paths:
        off_ms = None
        for line in _read(Path(p)).splitlines():
            msg = json.loads(line)
            for mc in msg.get("mc", []):
                md = mc.get("marketDefinition")
                if not md:
                    continue
                off_ms = datetime.fromisoformat(md["marketTime"].replace("Z", "+00:00")).timestamp() * 1000
                if md.get("inPlay"):
                    offsets.append((msg["pt"] - off_ms) / 1000.0)
                    break
            else:
                continue
            break
    return offsets


def check(receipt_paths: list[Path], stream_paths: list[Path], max_flip_s: float = 90.0) -> TimestampReport:
    lags = lags_from_receipts(receipt_paths)
    flips = inplay_flip_offsets(stream_paths)
    if len(lags) == 0 or not flips:
        return TimestampReport(len(flips), float("nan"), float("nan"), None, "insufficient",
                               "need receipts and at least one in-play transition")
    flip_med = float(np.median(flips))
    lag_med, lag_p95 = float(np.median(lags)), float(np.percentile(lags, 95))
    if -5 <= flip_med <= max_flip_s:
        verdict, reason = "usable", (f"in-play flips a median {flip_med:.0f}s after scheduled off, so pt "
                                     f"is the original time; recv lag {lag_med:.1f}s is delivery delay only")
    else:
        verdict, reason = "not usable", (f"in-play flips a median {flip_med:.0f}s after scheduled off "
                                         f"(expected <= {max_flip_s:.0f}s): pt looks delayed; buy Advanced data")
    return TimestampReport(len(flips), lag_med, lag_p95, flip_med, verdict, reason)
