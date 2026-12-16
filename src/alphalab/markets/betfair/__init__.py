"""Betfair Exchange greyhounds: model-vs-market research for rabbitfish_quant.

Like EU ETS, this market needs more than a config, so it lives here. It reuses the lab's
machinery rather than rebuilding it: every variant goes in the Ledger, Deflated Sharpe
is computed over all of them, and evaluation produces a validity card with claim tiers.
Nothing here places an order: models are exported as artifacts and promoted into
rabbitfish_quant by pull request.

**Mechanism under test.** Exchange prices for UK greyhound WIN markets are an
efficient-but-imperfect forecast. A Benter-style conditional logit combines the market's
implied probability with market-microstructure features (late price drift, weight of
money, traded share). The hypothesis: the market under- or over-reacts to late moves in
thin markets. The published evidence (see docs/research/07-betfair-exchange-alpha.md) does
not show a durable edge after commission, so the default expectation is **no edge**.

**Point-in-time discipline.** Feature code is imported from rabbitfish_quant (single
source of truth, identical in research and live). Rows are built with
``MarketHistory.view(decision_ms)``, which physically excludes later snapshots; the
winner and BSP are read only after the decision row is frozen.

**Data.** Free Betfair *Basic* historical data (1-minute last-traded price, BSP, results;
no ladder) trains models (D23). Your own full-ladder recordings are the untouched test set.
With Basic data, ladder features (``wom``, ``spread_ticks_rel``) are uninformative constants;
``BASIC_FEATURES`` excludes them.

**Costs.** Commission (default 5% of net winnings) is always applied (repo rule 4).

Requires the optional ``rabbitfish_quant`` package (private repo); tests skip without it.
"""

from __future__ import annotations

BASIC_FEATURES: tuple[str, ...] = (
    "drift_5m",
    "drift_1m",
    "log_traded_share",
    "field_size",
    "trap",
)
LADDER_FEATURES: tuple[str, ...] = BASIC_FEATURES + ("wom", "spread_ticks_rel")
STAGE = "betfair_model"


def paper151_features(data: str = "basic") -> tuple[str, ...]:
    """Signals from *151 Trading Strategies* registered in rabbitfish_quant.

    ``data="basic"`` keeps only signals that work on free 1-minute Basic data;
    ``"ladder"`` adds the ones that need full-ladder recordings.
    """
    from rabbitfish_quant.features.signals import SIGNALS

    keep = ("basic",) if data == "basic" else ("basic", "ladder")
    base = BASIC_FEATURES if data == "basic" else LADDER_FEATURES
    return base + tuple(s.name for s in SIGNALS if s.data in keep)
