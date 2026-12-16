"""alphalab.markets.betfair on synthetic races with a known (planted) edge.

Needs the optional rabbitfish_quant package (private repo); skipped without it.
"""

from __future__ import annotations

import bz2
import json

import numpy as np
import pytest

pytest.importorskip("rabbitfish_quant")
pytest.importorskip("pyarrow")

from rabbitfish_quant.sim.synthetic import generate_races  # noqa: E402

from alphalab.ledger import Ledger  # noqa: E402
from alphalab.markets.betfair import BASIC_FEATURES, STAGE  # noqa: E402
from alphalab.markets.betfair.__main__ import main as cli  # noqa: E402
from alphalab.markets.betfair.dataset import extract_rows  # noqa: E402
from alphalab.markets.betfair.experiment import (  # noqa: E402
    Preregistration,
    final_test,
    preregister,
    run_variant,
)
from alphalab.markets.betfair.timestamps import check  # noqa: E402


def csv_ledger(tmp_path):
    from types import SimpleNamespace

    return Ledger(tmp_path / "ledger.csv", cfg=SimpleNamespace(storage=SimpleNamespace(use_database=False)))


PR = Preregistration(universe_min_matched=0, decision_seconds=60, train_end="2025-12-18",
                     validate_end="2025-12-19", test_end="2025-12-20")


@pytest.fixture(scope="module")
def planted(tmp_path_factory):
    d = tmp_path_factory.mktemp("planted")
    files = generate_races(d / "r", 300, seed=11, planted_edge=1.5)
    return extract_rows(files, 60)


@pytest.fixture(scope="module")
def fair(tmp_path_factory):
    d = tmp_path_factory.mktemp("fair")
    files = generate_races(d / "r", 300, seed=11, planted_edge=0.0)
    return extract_rows(files, 60)


def test_rows_are_point_in_time_and_labelled(planted):
    assert planted["market_id"].nunique() == 300
    assert (planted.groupby("market_id")["won"].sum() == 1).all()
    assert planted["seconds_to_off"].between(0, 60).all()
    # probabilities from market prices sum to 1 per race
    s = np.exp(planted["log_p_market"]).groupby(planted["market_id"]).sum()
    assert np.allclose(s, 1.0)


def test_labels_cannot_leak_into_features(tmp_path):
    """Same race, different winner: features must be identical."""
    import random

    from rabbitfish_quant.sim.synthetic import generate_race

    a, b = tmp_path / "1.1", tmp_path / "1.2"
    generate_race(a, "1.1", 1_765_900_000_000, random.Random(1))
    text = a.read_text().splitlines()
    last = json.loads(text[-1])
    runners = last["mc"][0]["marketDefinition"]["runners"]
    winner = next(i for i, r in enumerate(runners) if r["status"] == "WINNER")
    for i, r in enumerate(runners):
        r["status"] = "WINNER" if i == (winner + 1) % len(runners) else "LOSER"
    b.write_text("\n".join(text[:-1] + [json.dumps(last)]) + "\n")
    ra, rb = extract_rows([a], 60), extract_rows([b], 60)
    feats = [c for c in ra.columns if c not in ("won",)]
    assert ra[feats].equals(rb[feats])
    assert not ra["won"].equals(rb["won"])


def test_reads_bz2_and_directories(tmp_path):
    files = generate_races(tmp_path / "r", 3, seed=2)
    for f in files:
        (tmp_path / "bz").mkdir(exist_ok=True)
        (tmp_path / "bz" / (f.name + ".bz2")).write_bytes(bz2.compress(f.read_bytes()))
    assert extract_rows([tmp_path / "bz"], 60)["market_id"].nunique() == 3


def test_planted_edge_is_found_on_validate(planted, tmp_path):
    ledger = csv_ledger(tmp_path)
    res = run_variant(planted, PR, ledger, "drift", ("drift_5m",))
    assert res.weights["drift_5m"] < 0  # drifters less likely to win than price says
    assert res.logloss_market - res.logloss_model > 0.01
    assert ledger.n_trials(STAGE) == 1


def test_fair_market_shows_no_meaningful_gain(fair, tmp_path):
    # With ~130 training races the fit DOES find a noise weight; the out-of-sample
    # log-loss gain must stay at noise level - that is what validation is for.
    res = run_variant(fair, PR, csv_ledger(tmp_path), "drift", ("drift_5m",))
    assert res.logloss_market - res.logloss_model < 0.005


def test_every_variant_logged_and_counted(fair, tmp_path):
    ledger = csv_ledger(tmp_path)
    for i, feats in enumerate([("drift_5m",), ("drift_1m",), BASIC_FEATURES]):
        run_variant(fair, PR, ledger, f"v{i}", feats)
    run_variant(fair, PR, ledger, "v0-again", ("drift_5m",))  # same spec: same fingerprint
    assert ledger.n_trials(STAGE) == 3
    statuses = {r["status"] for r in ledger.rows()}
    assert statuses <= {"validated", "rejected"}


def test_prereg_cannot_change(tmp_path):
    p = tmp_path / "prereg.json"
    sha = preregister(p, PR)
    assert preregister(p, PR) == sha
    with pytest.raises(ValueError, match="not allowed"):
        preregister(p, Preregistration(500, 60, "2025-12-18", "2025-12-19", "2025-12-20"))


def test_final_test_is_one_shot_and_card_is_honest(fair, tmp_path):
    ledger = csv_ledger(tmp_path)
    run_variant(fair, PR, ledger, "drift", ("drift_5m",))
    card = final_test(fair, PR, ledger, tmp_path / "burn.txt", "drift", ("drift_5m",))
    assert card["tier"] == "research-aid"  # fair market: no claim supported
    assert card["checks"]["fill_realism"]["ok"] is False
    with pytest.raises(RuntimeError, match="already used"):
        final_test(fair, PR, ledger, tmp_path / "burn.txt", "drift", ("drift_5m",))


def test_cli_end_to_end_exports_non_tradeable_artifact(tmp_path):
    generate_races(tmp_path / "r", 300, seed=11, planted_edge=1.5)
    rows, pre, led = tmp_path / "rows.parquet", tmp_path / "prereg.json", tmp_path / "l.csv"
    assert cli(["dataset", str(tmp_path / "r"), "--out", str(rows)]) == 0
    assert cli(["prereg", "--min-matched", "0", "--train-end", "2025-12-18",
                "--validate-end", "2025-12-19", "--test-end", "2025-12-20", "--out", str(pre)]) == 0
    common = ["--rows", str(rows), "--prereg", str(pre), "--ledger", str(led), "--name", "drift",
              "--features", "basic"]
    assert cli(["variant", *common]) == 0
    art = tmp_path / "a.json"
    assert cli(["test", *common, "--burn", str(tmp_path / "b.txt"), "--artifact", str(art)]) == 0
    from rabbitfish_quant.model.scorer import ModelArtifact

    a = ModelArtifact.load(art)
    assert a.tradeable is False and "drift_5m" in a.weights


def test_timestamp_check(tmp_path):
    files = generate_races(tmp_path / "r", 3, seed=1)
    rec = tmp_path / "x.recv.csv"
    rec.write_text("\n".join(f"{1_000_000 + 3000 + i},{1_000_000 + i}" for i in range(50)))
    rep = check([rec], files)
    assert rep.verdict == "usable"
    assert rep.lag_median_s == pytest.approx(3.0)


# ---- 151 Trading Strategies: combined signals + KNN ----------------------------------

def test_paper151_signals_are_in_rows(planted):
    from alphalab.markets.betfair import paper151_features

    for name in paper151_features("ladder"):
        assert name in planted.columns, name


def test_paper151_combo_finds_planted_edge_better_than_fair(planted, fair, tmp_path):
    from alphalab.markets.betfair import paper151_features

    feats = paper151_features("basic")
    p = run_variant(planted, PR, csv_ledger(tmp_path / "p"), "p151", feats)
    f = run_variant(fair, PR, csv_ledger(tmp_path / "f"), "p151", feats)
    gain_p = p.logloss_market - p.logloss_model
    gain_f = f.logloss_market - f.logloss_model
    assert gain_p > 0.02 and gain_p > 3 * max(gain_f, 0.0)


def test_knn_estimator_runs_and_is_logged(planted, tmp_path):
    from alphalab.markets.betfair import paper151_features

    ledger = csv_ledger(tmp_path)
    r = run_variant(planted, PR, ledger, "p151", paper151_features("basic"), estimator="knn")
    assert r.estimator == "knn" and r.model_features == ("log_p_knn",)
    assert r.weights["log_p_knn"] > 0
    assert ledger.n_trials(STAGE) == 1
    # same features, different estimator = a different trial
    run_variant(planted, PR, ledger, "p151", paper151_features("basic"))
    assert ledger.n_trials(STAGE) == 2


def test_fair_market_combo_never_earns_a_performance_claim(fair, tmp_path):
    """Noise variants can look good on validation; the one-shot test + DSR must not."""
    from alphalab.markets.betfair import paper151_features

    ledger = csv_ledger(tmp_path)
    for fs in ("basic", "ladder"):
        for est in ("logit", "knn"):
            run_variant(fair, PR, ledger, f"p151_{fs}", paper151_features(fs), estimator=est)
    card = final_test(fair, PR, ledger, tmp_path / "burn.txt", "p151_basic",
                      paper151_features("basic"), estimator="knn")
    assert card["tier"] == "research-aid"


def test_catalogue_covers_every_entry_and_targets_exist():
    from rabbitfish_quant.features.signals import SIGNAL_NAMES

    from alphalab.factors.hypotheses import HYPOTHESES
    from alphalab.paper151 import CATALOGUE, VERDICTS

    assert len(CATALOGUE) == 175  # 151 strategies + numbered variants
    assert len({e.section for e in CATALOGUE}) == 175
    hyp = {h["name"] for h in HYPOTHESES}
    for e in CATALOGUE:
        assert e.verdict in VERDICTS
        if e.verdict == "betfair-signal":
            for t in e.target.split(", "):
                assert t in SIGNAL_NAMES, (e.section, t)
        if e.verdict == "equity-hypothesis":
            assert e.target in hyp, e.section
    excluded = {e.section for e in CATALOGUE if e.verdict == "excluded"}
    assert excluded == {"17.2", "17.6"}
