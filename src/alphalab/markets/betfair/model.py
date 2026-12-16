"""Conditional logit (Benter two-stage) fit and evaluation.

    utility_ij = a * log(p_market_ij) + sum_k w_k * x_ijk
    p_ij       = softmax_j(utility_ij)    within race i

Fitted by maximum likelihood with a small L2 penalty on w (not on a). Features are used
raw (no scaling) so the exported weights apply directly in rabbitfish_quant's scorer.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import minimize


@dataclass(frozen=True)
class Fit:
    market_weight: float
    weights: dict[str, float]
    train_loglik: float
    n_races: int


def _groups(df: pd.DataFrame) -> np.ndarray:
    return pd.factorize(df["market_id"])[0]


def _softmax_by_group(u: np.ndarray, g: np.ndarray) -> np.ndarray:
    m = pd.Series(u).groupby(g).transform("max").to_numpy()
    e = np.exp(u - m)
    z = pd.Series(e).groupby(g).transform("sum").to_numpy()
    return e / z


def predict(df: pd.DataFrame, market_weight: float, weights: dict[str, float]) -> np.ndarray:
    u = market_weight * df["log_p_market"].to_numpy(dtype=float)
    for k, w in weights.items():
        u = u + w * df[k].to_numpy(dtype=float)
    return _softmax_by_group(u, _groups(df))


def fit(df: pd.DataFrame, features: tuple[str, ...], l2: float = 1.0) -> Fit:
    g = _groups(df)
    n_races = int(g.max()) + 1 if len(g) else 0
    y = df["won"].to_numpy(dtype=float)
    lp = df["log_p_market"].to_numpy(dtype=float)
    X = df[list(features)].to_numpy(dtype=float) if features else np.zeros((len(df), 0))

    def nll(theta: np.ndarray) -> float:
        u = theta[0] * lp + X @ theta[1:]
        p = _softmax_by_group(u, g)
        ll = float(np.sum(y * np.log(np.clip(p, 1e-12, 1.0))))
        return -ll + l2 * float(np.sum(theta[1:] ** 2))

    theta0 = np.zeros(1 + X.shape[1])
    theta0[0] = 1.0
    res = minimize(nll, theta0, method="L-BFGS-B")
    th = res.x
    return Fit(
        market_weight=float(th[0]),
        weights={f: float(w) for f, w in zip(features, th[1:], strict=True)},
        train_loglik=float(-res.fun),
        n_races=n_races,
    )


def log_loss_per_race(df: pd.DataFrame, p: np.ndarray) -> float:
    won = df["won"].to_numpy(dtype=float) == 1
    races = df.loc[won, "market_id"].nunique()
    return float(-np.sum(np.log(np.clip(p[won], 1e-12, 1.0))) / max(races, 1))


@dataclass(frozen=True)
class BetSim:
    n_bets: int
    returns: pd.Series  # per-bet return per £1 staked, after commission, in time order
    roi: float
    mean_clv: float | None


def simulate_bets(
    df: pd.DataFrame,
    p: np.ndarray,
    commission: float = 0.05,
    min_ev: float = 0.03,
    min_price: float = 1.5,
    max_price: float = 15.0,
    book_range: tuple[float, float] = (0.98, 1.10),
) -> BetSim:
    """Mirror of rabbitfish_quant's decision rule: best-EV runner per race, if EV >= min_ev.

    Assumes a fill at the best back price at decision time. The fill-realistic check is
    rabbitfish_quant's flumine backtest on full-ladder recordings.
    """
    d = df.assign(p=p)
    price = d["best_back"].astype(float)
    d["ev"] = d["p"] * (price - 1) * (1 - commission) - (1 - d["p"])
    ok = (
        price.between(min_price, max_price)
        & d["back_book"].between(*book_range)
    )
    cand = d[ok].sort_values("ev", ascending=False).groupby("market_id", sort=False).head(1)
    bets = cand[cand["ev"] >= min_ev].sort_values("decision_ms")
    r = np.where(bets["won"] == 1, (bets["best_back"] - 1) * (1 - commission), -1.0)
    returns = pd.Series(r, index=bets["decision_ms"].to_numpy(), dtype=float)
    bsp = bets["bsp"].astype(float)
    clv = np.log(bets["best_back"] / bsp)[bsp > 1]
    return BetSim(
        n_bets=len(bets),
        returns=returns,
        roi=float(returns.mean()) if len(returns) else 0.0,
        mean_clv=float(clv.mean()) if len(clv) else None,
    )
