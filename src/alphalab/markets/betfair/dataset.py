"""Stream files -> one point-in-time row per runner per race.

Accepts directories, plain stream files, ``.bz2`` files (own recordings, historical data)
and ``.tar`` archives (Betfair historical downloads). Labels (winner, BSP) are read from
the market's final definition, after the decision row has been frozen.
"""

from __future__ import annotations

import bz2
import tarfile
import tempfile
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


def _iter_texts(path: Path) -> Iterator[tuple[str, bytes]]:
    path = Path(path)
    if path.is_dir():
        for p in sorted(path.rglob("*")):
            if p.is_file() and not p.name.endswith((".json", ".csv", ".csv.bz2")):
                yield from _iter_texts(p)
    elif path.suffix == ".tar":
        with tarfile.open(path) as tar:
            for m in tar.getmembers():
                if m.isfile():
                    f = tar.extractfile(m)
                    if f is not None:
                        data = f.read()
                        yield m.name, bz2.decompress(data) if m.name.endswith(".bz2") else data
    elif path.suffix == ".bz2":
        yield path.name, bz2.decompress(path.read_bytes())
    else:
        yield path.name, path.read_bytes()


def _market_books(raw: bytes) -> Iterator[object]:
    import betfairlightweight
    from betfairlightweight import StreamListener

    with tempfile.NamedTemporaryFile("wb", suffix=".stream", delete=False) as tmp:
        tmp.write(raw)
        name = tmp.name
    try:
        trading = betfairlightweight.APIClient("u", "p", app_key="k", certs=tempfile.gettempdir())
        stream = trading.streaming.create_historical_generator_stream(
            file_path=name, listener=StreamListener(max_latency=None)
        )
        for batch in stream.get_generator()():
            yield from batch
    finally:
        Path(name).unlink(missing_ok=True)


def extract_rows(paths: list[Path], decision_seconds: int = 60) -> pd.DataFrame:
    """One row per active runner at the first pre-off update with T-off <= decision_seconds."""
    from rabbitfish_quant.features import (
        FEATURE_NAMES,
        MarketHistory,
        build_features,
        snapshot_from_market_book,
    )
    from rabbitfish_quant.features.builder import back_book

    rows: list[dict] = []
    for path in paths:
        for _name, raw in _iter_texts(Path(path)):
            hist: MarketHistory | None = None
            frozen: list[dict] | None = None
            last_book = None
            for mb in _market_books(raw):
                last_book = mb
                if mb.status != "OPEN" or mb.inplay:
                    continue
                snap = snapshot_from_market_book(mb)
                if hist is None:
                    hist = MarketHistory(snap.market_id)
                hist.append(snap)
                if frozen is None and 0 < snap.seconds_to_off <= decision_seconds:
                    feats = build_features(hist.view(snap.pt_ms))
                    book = back_book(snap)
                    frozen = []
                    for r in snap.active_runners:
                        if r.selection_id not in feats:
                            continue
                        frozen.append(
                            dict(
                                market_id=snap.market_id,
                                decision_ms=snap.pt_ms,
                                date=datetime.fromtimestamp(snap.pt_ms / 1000, tz=timezone.utc).date(),
                                venue=snap.venue,
                                selection_id=r.selection_id,
                                best_back=r.best_back or r.ltp,
                                back_book=book,
                                matched=snap.total_matched,
                                **{f: feats[r.selection_id][f] for f in FEATURE_NAMES},
                            )
                        )
            if not frozen or last_book is None:
                continue
            # labels: read ONLY from the final market definition, after the row is frozen
            md = last_book.market_definition
            status = {rd.selection_id: rd.status for rd in md.runners}
            bsp = {rd.selection_id: rd.bsp for rd in md.runners}
            if "WINNER" not in status.values():
                continue  # abandoned / void race
            for row in frozen:
                row["won"] = int(status.get(row["selection_id"]) == "WINNER")
                row["bsp"] = bsp.get(row["selection_id"])
                rows.append(row)
    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.sort_values(["decision_ms", "market_id", "selection_id"]).reset_index(drop=True)
    return df

