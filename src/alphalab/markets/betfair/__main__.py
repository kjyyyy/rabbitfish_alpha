"""CLI: ``python -m alphalab.markets.betfair <command>``.

  dataset    stream files/dirs/.tar/.bz2 -> parquet of point-in-time rows
  prereg     write the hash-stamped pre-registration (once)
  variant    fit on TRAIN, score on VALIDATE, log to the Ledger
  test       one-shot TEST of a chosen variant -> validity card + artifact
  timestamps D10 check on recorder receipts
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

from alphalab.ledger import Ledger

from . import BASIC_FEATURES, LADDER_FEATURES, paper151_features
from .experiment import (
    Preregistration,
    card_markdown,
    export_artifact,
    final_test,
    load_prereg,
    preregister,
    run_variant,
)

FEATURE_SETS = {
    "basic": BASIC_FEATURES,
    "ladder": LADDER_FEATURES,
    "none": (),
    "paper151_basic": "paper151_basic",  # resolved lazily (needs rabbitfish_quant)
    "paper151_ladder": "paper151_ladder",
}


def _features(name: str) -> tuple[str, ...]:
    v = FEATURE_SETS[name]
    return paper151_features(v.split("_")[1]) if isinstance(v, str) else v
DEFAULT_DIR = Path("runs/betfair")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m alphalab.markets.betfair", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("dataset")
    d.add_argument("paths", nargs="+", type=Path)
    d.add_argument("--decision-seconds", type=int, default=60)
    d.add_argument("--out", type=Path, default=DEFAULT_DIR / "rows.parquet")

    p = sub.add_parser("prereg")
    p.add_argument("--min-matched", type=float, required=True)
    p.add_argument("--decision-seconds", type=int, default=60)
    p.add_argument("--train-end", required=True)
    p.add_argument("--validate-end", required=True)
    p.add_argument("--test-end", required=True)
    p.add_argument("--note", default="")
    p.add_argument("--out", type=Path, default=DEFAULT_DIR / "prereg.json")

    for name in ("variant", "test"):
        v = sub.add_parser(name)
        v.add_argument("--rows", type=Path, default=DEFAULT_DIR / "rows.parquet")
        v.add_argument("--prereg", type=Path, default=DEFAULT_DIR / "prereg.json")
        v.add_argument("--ledger", type=Path, default=DEFAULT_DIR / "ledger.csv")
        v.add_argument("--name", required=True)
        v.add_argument("--features", choices=sorted(FEATURE_SETS), default="basic")
        v.add_argument("--l2", type=float, default=1.0)
        v.add_argument("--estimator", choices=["logit", "knn"], default="logit")
    t = sub.choices["test"]
    t.add_argument("--burn", type=Path, default=DEFAULT_DIR / "test_burned.txt")
    t.add_argument("--artifact", type=Path, default=DEFAULT_DIR / "artifact.json")

    ts = sub.add_parser("timestamps")
    ts.add_argument("--receipts", nargs="+", type=Path, required=True)
    ts.add_argument("--streams", nargs="+", type=Path, required=True)

    a = ap.parse_args(argv)
    if a.cmd == "dataset":
        from .dataset import extract_rows

        df = extract_rows(a.paths, a.decision_seconds)
        a.out.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(a.out)
        print(f"{len(df)} rows, {df['market_id'].nunique() if len(df) else 0} races -> {a.out}")
    elif a.cmd == "prereg":
        sha = preregister(a.out, Preregistration(a.min_matched, a.decision_seconds, a.train_end,
                                                 a.validate_end, a.test_end, note=a.note))
        print(f"pre-registered {sha} -> {a.out}")
    elif a.cmd in ("variant", "test"):
        df = pd.read_parquet(a.rows)
        pr = load_prereg(a.prereg)
        # CSV ledger (git-diffable). Add --db support once the lab database is set up.
        ledger = Ledger(a.ledger, cfg=SimpleNamespace(storage=SimpleNamespace(use_database=False)))
        feats = _features(a.features)
        if a.cmd == "variant":
            r = run_variant(df, pr, ledger, a.name, feats, a.l2, a.estimator)
            print(json.dumps(dict(name=r.name, logloss_market=r.logloss_market,
                                  logloss_model=r.logloss_model, bets=r.sim.n_bets, roi=r.sim.roi,
                                  mean_clv=r.sim.mean_clv, weights=r.weights,
                                  market_weight=r.market_weight), indent=2))
        else:
            card = final_test(df, pr, ledger, a.burn, a.name, feats, a.l2, a.estimator)
            print(card_markdown(card))
            if a.estimator == "logit":
                export_artifact(card, a.artifact, trained_on=f"<{pr.validate_end}")
                print(f"artifact (tradeable=false) -> {a.artifact}")
    elif a.cmd == "timestamps":
        from .timestamps import check

        print(json.dumps(check(a.receipts, a.streams).__dict__, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
