"""Pre-registration, variants, the one-shot test, and the validity card.

Protocol (repo rules 2 and 5; quant decisions D11, D16, D18):

1. ``preregister`` fixes the universe threshold, decision time and the three date
   splits BEFORE any results exist. The file is hash-stamped; changing it later is refused.
2. ``run_variant`` fits on TRAIN and scores on VALIDATE. Every call is a Ledger row
   (stage ``betfair_model``), so the trial count feeding Deflated Sharpe includes every
   feature set, penalty and decision time ever tried, rejects included.
3. ``final_test`` evaluates ONE chosen variant on TEST, once. It writes a burn marker;
   a second call is refused, and any later card says the holdout was seen.
4. The validity card maps evidence to claim tiers. A model is exported with
   ``tradeable: false``; only a promotion PR in rabbitfish_quant flips that.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from alphalab import stats
from alphalab.ledger import Ledger

from . import STAGE
from .model import BetSim, fit, knn_log_prob, log_loss_per_race, predict, simulate_bets

DSR_MIN = 0.95


@dataclass(frozen=True)
class Preregistration:
    universe_min_matched: float
    decision_seconds: int
    train_end: str  # ISO dates; TRAIN < train_end <= VALIDATE < validate_end <= TEST <= test_end
    validate_end: str
    test_end: str
    commission: float = 0.05
    min_ev: float = 0.03
    note: str = ""

    def sha(self) -> str:
        return hashlib.sha256(json.dumps(asdict(self), sort_keys=True).encode()).hexdigest()[:16]


def preregister(path: Path, prereg: Preregistration) -> str:
    """Write the pre-registration once. Re-writing identical content is a no-op; any
    change is refused (nothing chosen after seeing the answer)."""
    path = Path(path)
    payload = {**asdict(prereg), "sha": prereg.sha(),
               "registered_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    if path.exists():
        old = json.loads(path.read_text())
        if old["sha"] != prereg.sha():
            raise ValueError(
                f"pre-registration {path} already exists with sha {old['sha']}; changing it after "
                "results exist is not allowed. Log an exception (`alphalab exception`) and use a new file."
            )
        return old["sha"]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return prereg.sha()


def load_prereg(path: Path) -> Preregistration:
    d = json.loads(Path(path).read_text())
    d.pop("sha"), d.pop("registered_at")
    return Preregistration(**d)


def split(df: pd.DataFrame, pr: Preregistration) -> dict[str, pd.DataFrame]:
    df = df[df["matched"] >= pr.universe_min_matched]
    d = pd.to_datetime(df["date"])
    te, ve, xe = (pd.Timestamp(x) for x in (pr.train_end, pr.validate_end, pr.test_end))
    return {
        "train": df[d < te],
        "validate": df[(d >= te) & (d < ve)],
        "test": df[(d >= ve) & (d <= xe)],
    }


@dataclass(frozen=True)
class VariantResult:
    name: str
    features: tuple[str, ...]
    l2: float
    market_weight: float
    weights: dict[str, float]
    n_train_races: int
    logloss_market: float
    logloss_model: float
    sim: BetSim
    estimator: str = "logit"
    model_features: tuple[str, ...] = ()

    @property
    def per_bet_sharpe(self) -> float:
        r = self.sim.returns
        return float(r.mean() / r.std(ddof=1)) if len(r) > 2 and r.std(ddof=1) > 0 else 0.0


def _replace_feats(res: VariantResult, model_feats, estimator: str) -> VariantResult:
    from dataclasses import replace

    return replace(res, estimator=estimator, model_features=tuple(model_feats))


def _evaluate(name, features, l2, f, df, pr) -> VariantResult:
    p_model = predict(df, f.market_weight, f.weights)
    p_market = predict(df, 1.0, {})
    return VariantResult(
        name=name, features=features, l2=l2, market_weight=f.market_weight, weights=f.weights,
        n_train_races=f.n_races,
        logloss_market=log_loss_per_race(df, p_market),
        logloss_model=log_loss_per_race(df, p_model),
        sim=simulate_bets(df, p_model, pr.commission, pr.min_ev),
    )


def _log(ledger: Ledger, res: VariantResult, stage: str, pr: Preregistration, status: str, reason: str):
    expr = json.dumps({"features": list(res.features), "l2": res.l2, "estimator": res.estimator,
                       "decision_seconds": pr.decision_seconds, "prereg": pr.sha()}, sort_keys=True)
    ledger.log(
        stage=stage, name=res.name, source="betfair", family="betfair_greyhound_win",
        fingerprint=hashlib.sha256(expr.encode()).hexdigest()[:16], expr=expr,
        rationale="Benter conditional logit: market prob + microstructure features",
        ic_mean=round(res.logloss_market - res.logloss_model, 6),  # log-loss gain per race
        ls_sharpe_ann=round(res.per_bet_sharpe, 6),                 # per-bet Sharpe
        n_trials_at_eval=ledger.n_trials(STAGE), status=status, reason=reason,
    )


def _with_knn(train: pd.DataFrame, evals: pd.DataFrame, features: tuple[str, ...]):
    """Add log_p_knn to train (leave-race-out) and to the evaluation rows."""
    knn_feats = ("log_p_market",) + features
    train = train.assign(log_p_knn=knn_log_prob(train, train, knn_feats))
    evals = evals.assign(log_p_knn=knn_log_prob(train, evals, knn_feats))
    return train, evals, ("log_p_knn",)


def run_variant(df: pd.DataFrame, pr: Preregistration, ledger: Ledger, name: str,
                features: tuple[str, ...], l2: float = 1.0, estimator: str = "logit") -> VariantResult:
    s = split(df, pr)
    if s["train"]["market_id"].nunique() < 30 or s["validate"].empty:
        raise ValueError("not enough races in train/validate for this pre-registration")
    train, val, model_feats = s["train"], s["validate"], features
    if estimator == "knn":
        train, val, model_feats = _with_knn(train, val, features)
    f = fit(train, model_feats, l2)
    res = _evaluate(f"{name}" if estimator == "logit" else f"{name}[knn]", features, l2, f, val, pr)
    res = _replace_feats(res, model_feats, estimator)
    better = res.logloss_model < res.logloss_market
    _log(ledger, res, STAGE, pr, "validated" if better else "rejected",
         "beats market log-loss on validate" if better else "no log-loss gain over market")
    return res


def _sr_var(ledger: Ledger) -> float:
    vals = []
    for r in ledger.rows():
        if r["stage"].startswith(STAGE) and r["ls_sharpe_ann"] not in ("", None):
            vals.append(float(r["ls_sharpe_ann"]))
    return float(np.var(vals, ddof=1)) if len(vals) > 1 else 0.01


def final_test(df: pd.DataFrame, pr: Preregistration, ledger: Ledger, burn_path: Path,
               name: str, features: tuple[str, ...], l2: float = 1.0,
               estimator: str = "logit") -> dict:
    """Fit on TRAIN+VALIDATE, evaluate once on TEST, return the validity card."""
    burn_path = Path(burn_path)
    if burn_path.exists():
        raise RuntimeError(f"test period already used ({burn_path.read_text().strip()}); "
                           "results on it are descriptive only. Pre-register a new test period.")
    s = split(df, pr)
    trainval, test, model_feats = pd.concat([s["train"], s["validate"]]), s["test"], features
    if estimator == "knn":
        trainval, test, model_feats = _with_knn(trainval, test, features)
    f = fit(trainval, model_feats, l2)
    res = _replace_feats(_evaluate(name, features, l2, f, test, pr), model_feats, estimator)
    burn_path.parent.mkdir(parents=True, exist_ok=True)
    burn_path.write_text(f"{dt.datetime.now(dt.timezone.utc).isoformat()} {name} prereg={pr.sha()}\n")
    n_trials = max(ledger.n_trials(STAGE), 1)
    dsr, sr, sr0 = stats.deflated_sharpe(res.sim.returns, max(n_trials, 2), _sr_var(ledger))
    card = build_card(res, pr, n_trials, dsr, holdout_clean=True)
    _log(ledger, res, STAGE + "_test", pr, card["tier"], f"final test; dsr={dsr:.3f}")
    return card


def build_card(res: VariantResult, pr: Preregistration, n_trials: int, dsr: float,
               holdout_clean: bool) -> dict:
    sim = res.sim
    se = (sim.returns.std(ddof=1) / math.sqrt(len(sim.returns))) if len(sim.returns) > 2 else float("nan")
    checks = {
        "P1_temporal_integrity": dict(ok=True, detail="rows built by rabbitfish_quant "
                                      "MarketHistory.view(decision); labels read after freezing"),
        "P2_point_in_time_universe": dict(ok=True, detail=f"universe pre-registered: matched >= "
                                          f"{pr.universe_min_matched} at decision (prereg {pr.sha()})"),
        "P5_costs_modelled": dict(ok=True, detail=f"{pr.commission:.0%} commission on net winnings"),
        "beats_market_logloss": dict(ok=res.logloss_model < res.logloss_market,
                                     value=round(res.logloss_market - res.logloss_model, 5),
                                     detail="log-loss gain per race vs market-implied"),
        "positive_after_costs": dict(ok=sim.roi > 0, value=round(sim.roi, 4),
                                     detail=f"{sim.n_bets} bets, ROI/£1 (SE {se:.3f})"),
        "clv_positive": dict(ok=(sim.mean_clv or 0) > 0, value=sim.mean_clv,
                             detail="mean log(price taken / BSP)"),
        "multiple_testing_DSR": dict(ok=dsr >= DSR_MIN, value=round(dsr, 3),
                                     detail=f"{n_trials} variants tried (Ledger stage {STAGE})"),
        "holdout_clean": dict(ok=holdout_clean, detail="test period evaluated once"),
        "fill_realism": dict(ok=False, detail="assumes fills at best back; confirm with "
                             "rabbitfish_quant flumine backtest on full-ladder recordings"),
    }
    core = ("beats_market_logloss", "positive_after_costs", "clv_positive",
            "multiple_testing_DSR", "holdout_clean")
    tier = "historical-backtest" if all(checks[k]["ok"] for k in core) else "research-aid"
    return dict(
        strategy=res.name, tier=tier, checks=checks,
        allowed_claim={
            "research-aid": "An idea worth further research. No performance claim is supported.",
            "historical-backtest": "Survived pre-registered, cost-aware, multiple-testing-adjusted "
                                   "evaluation on an unseen test period. Next: flumine backtest on "
                                   "recordings, then paper trading (quant gate D28). Not evidence "
                                   "of live performance.",
        }[tier],
        model=dict(market_weight=res.market_weight, weights=res.weights, features=list(res.features),
                   l2=res.l2, estimator=res.estimator),
    )


def card_markdown(card: dict) -> str:
    lines = [f"### {card['strategy']}  -  tier: **{card['tier']}**", "", f"> {card['allowed_claim']}",
             "", "| Check | OK | Value | Detail |", "|---|---|---|---|"]
    for k, v in card["checks"].items():
        lines.append(f"| {k} | {'yes' if v['ok'] else 'NO'} | {v.get('value', '')} | {v['detail']} |")
    return "\n".join(lines) + "\n"


def export_artifact(card: dict, path: Path, trained_on: str) -> Path:
    """Write a rabbitfish_quant model artifact. Always tradeable=false: promotion is a PR."""
    from rabbitfish_quant.features.builder import FEATURE_VERSION
    from rabbitfish_quant.model.scorer import ModelArtifact

    m = card["model"]
    if m.get("estimator", "logit") != "logit":
        raise ValueError("only logit models export to rabbitfish_quant today; KNN needs its "
                         "reference set shipped with the artifact (not built yet)")
    art = ModelArtifact(
        name=card["strategy"], feature_version=FEATURE_VERSION, market_weight=m["market_weight"],
        weights=m["weights"], trained_on=trained_on,
        notes=f"tier={card['tier']}; exported by alphalab.markets.betfair; promote by PR",
        tradeable=False,
    )
    art.save(Path(path))
    return Path(path)
