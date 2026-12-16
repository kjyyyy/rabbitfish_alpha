"""Catalogue of *151 Trading Strategies* (Kakushadze & Serur 2018, SSRN 3247865).

Every strategy in the paper gets one verdict for the Rabbitfish universes (UK greyhound
WIN markets on Betfair via rabbitfish_quant; equities via this lab). One contract runs
through all of them: a strategy that survives translation becomes a **signal** that
scores instruments within a cross-section (a race; a trading day). Signals never decide
trades on their own: a single combiner per universe mixes them (the paper's 3.20
"alpha combos": the conditional logit for Betfair, the dynamic-IC combiner and
LightGBM strategies here). Weights are learned on train, judged on validation, and every
variant counts towards Deflated Sharpe.

Verdicts:
  betfair-signal     implemented in rabbitfish_quant.features.signals (target = signal name)
  betfair-detector   implemented as a detector, not a ranking signal
  betfair-model      a combiner/estimator in alphalab.markets.betfair
  betfair-later      translatable, needs live-key data or execution work first
  equity-hypothesis  pre-registered in factors.hypotheses (target = hypothesis name)
  equity-existing    already in this lab (target = what covers it)
  equity-later       translatable, needs data this lab does not have yet
  futures-later      fits alphalab.futures, not built
  concept            hedging/definitions, not a return strategy
  not-applicable     needs instruments or data outside both universes
  excluded           illegal; never implemented
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

VERDICTS = (
    "betfair-signal", "betfair-detector", "betfair-model", "betfair-later",
    "equity-hypothesis", "equity-existing", "equity-later", "futures-later",
    "concept", "not-applicable", "excluded",
)


@dataclass(frozen=True)
class Entry:
    section: str
    name: str
    asset_class: str
    verdict: str
    target: str = ""
    note: str = ""


_OPT_NOTE = ("no options in either universe; the Betfair analogue of option payoffs is "
             "greening/hedging a position, which is execution, not alpha")
_OPTIONS = [
    ("2.2", "Covered call"), ("2.3", "Covered put"), ("2.4", "Protective put"),
    ("2.5", "Protective call"), ("2.6", "Bull call spread"), ("2.7", "Bull put spread"),
    ("2.8", "Bear call spread"), ("2.9", "Bear put spread"), ("2.10", "Long synthetic forward"),
    ("2.11", "Short synthetic forward"), ("2.12", "Long combo"), ("2.13", "Short combo"),
    ("2.14", "Bull call ladder"), ("2.15", "Bull put ladder"), ("2.16", "Bear call ladder"),
    ("2.17", "Bear put ladder"), ("2.18", "Calendar call spread"), ("2.19", "Calendar put spread"),
    ("2.20", "Diagonal call spread"), ("2.21", "Diagonal put spread"), ("2.22", "Long straddle"),
    ("2.23", "Long strangle"), ("2.24", "Long guts"), ("2.25", "Short straddle"),
    ("2.26", "Short strangle"), ("2.27", "Short guts"), ("2.28", "Long call synthetic straddle"),
    ("2.29", "Long put synthetic straddle"), ("2.30", "Short call synthetic straddle"),
    ("2.31", "Short put synthetic straddle"), ("2.32", "Covered short straddle"),
    ("2.33", "Covered short strangle"), ("2.34", "Strap"), ("2.35", "Strip"),
    ("2.36", "Call ratio backspread"), ("2.37", "Put ratio backspread"),
    ("2.38", "Ratio call spread"), ("2.39", "Ratio put spread"), ("2.40", "Long call butterfly"),
    ("2.40.1", "Modified call butterfly"), ("2.41", "Long put butterfly"),
    ("2.41.1", "Modified put butterfly"), ("2.42", "Short call butterfly"),
    ("2.43", "Short put butterfly"), ("2.44", "'Long' iron butterfly"),
    ("2.45", "'Short' iron butterfly"), ("2.46", "Long call condor"), ("2.47", "Long put condor"),
    ("2.48", "Short call condor"), ("2.49", "Short put condor"), ("2.50", "Long iron condor"),
    ("2.51", "Short iron condor"), ("2.53", "Collar"), ("2.54", "Bullish short seagull spread"),
    ("2.55", "Bearish long seagull spread"), ("2.56", "Bearish short seagull spread"),
    ("2.57", "Bullish long seagull spread"),
]

CATALOGUE: tuple[Entry, ...] = (
    *(Entry(s, n, "options", "not-applicable", note=_OPT_NOTE) for s, n in _OPTIONS),
    Entry("2.52", "Long box", "options", "betfair-detector", "dutch_arbitrage",
          "a box locks a riskless payoff; the Betfair equivalent is backing every runner "
          "when the back book is under 100% after commission"),
    # ---- stocks ----
    Entry("3.1", "Price-momentum", "stocks", "equity-existing", "mom_12_1",
          "Betfair: drift_5m (v1) and ma_cross"),
    Entry("3.2", "Earnings-momentum", "stocks", "equity-later", note="needs SUE from PIT fundamentals"),
    Entry("3.3", "Value", "stocks", "equity-existing", "earnings_yield, book_to_market"),
    Entry("3.4", "Low-volatility anomaly", "stocks", "betfair-signal", "vol_5m, fav_rank",
          "equity: low_vol_20d already exists"),
    Entry("3.5", "Implied volatility", "stocks", "not-applicable", note="no options data"),
    Entry("3.6", "Multifactor portfolio", "stocks", "equity-existing", "strategy A composite"),
    Entry("3.7", "Residual momentum", "stocks", "equity-later",
          note="needs factor-model residuals; not expressible with whitelisted operators"),
    Entry("3.8", "Pairs trading", "stocks", "betfair-signal", "sp_gap",
          "exchange price vs projected SP is the natural pair; equity pairs need a pair search"),
    Entry("3.9", "Mean-reversion - single cluster", "stocks", "betfair-signal", "reversal_15s",
          "equity: rev_5d already exists"),
    Entry("3.9.1", "Mean-reversion - multiple clusters", "stocks", "equity-later",
          note="needs industry classification"),
    Entry("3.10", "Mean-reversion - weighted regression", "stocks", "equity-later",
          note="needs industry classification"),
    Entry("3.11", "Single moving average", "stocks", "equity-hypothesis", "ma_single_50",
          "Betfair: ma_cross"),
    Entry("3.12", "Two moving averages", "stocks", "equity-hypothesis", "ma_cross_10_50",
          "Betfair: ma_cross"),
    Entry("3.13", "Three moving averages", "stocks", "equity-hypothesis", "ma_three_5_20_60",
          "Betfair: ma_three"),
    Entry("3.14", "Support and resistance", "stocks", "equity-hypothesis", "pivot_gap",
          "Betfair: pivot_gap"),
    Entry("3.15", "Channel", "stocks", "equity-hypothesis", "channel_pos_20", "Betfair: channel_pos"),
    Entry("3.16", "Event-driven - M&A", "stocks", "betfair-later",
          note="no deal data; Betfair analogue is non-runner/reserve events (n_removed), a "
               "market-level filter rather than a ranking signal"),
    Entry("3.17", "Machine learning - single-stock KNN", "stocks", "betfair-model", "knn",
          "alphalab.markets.betfair --estimator knn"),
    Entry("3.18", "Statistical arbitrage - optimization", "stocks", "betfair-signal", "sp_gap",
          "equity version needs a risk model; see portfolio.py"),
    Entry("3.18.1", "Dollar-neutrality", "stocks", "equity-existing", "long-short evaluation"),
    Entry("3.19", "Market-making", "stocks", "betfair-later",
          note="best published Betfair evidence (Whelan 2025) but needs live-key ladder data; "
               "flumine simulation overstates passive fills"),
    Entry("3.20", "Alpha combos", "stocks", "betfair-model", "conditional logit",
          "equity: dynamic-IC combiner and LightGBM strategies"),
    # ---- ETFs ----
    Entry("4.1", "Sector momentum rotation", "ETFs", "not-applicable", note="universes are single stocks"),
    Entry("4.1.1", "Sector momentum rotation with MA filter", "ETFs", "not-applicable"),
    Entry("4.1.2", "Dual-momentum sector rotation", "ETFs", "not-applicable"),
    Entry("4.2", "Alpha rotation", "ETFs", "not-applicable"),
    Entry("4.3", "R-squared", "ETFs", "equity-hypothesis", "rsq_trend_60",
          "applied to single stocks: trend slope weighted by trend fit"),
    Entry("4.4", "Mean-reversion", "ETFs", "equity-hypothesis", "ibs",
          "internal bar strength, applied to single stocks"),
    Entry("4.5", "Leveraged ETFs", "ETFs", "not-applicable"),
    Entry("4.6", "Multi-asset trend following", "ETFs", "futures-later"),
    # ---- fixed income ----
    *(Entry(s, n, "fixed income", "not-applicable", note="no bond data or broker")
      for s, n in [("5.2", "Bullets"), ("5.3", "Barbells"), ("5.4", "Ladders"),
                   ("5.5", "Bond immunization"), ("5.6", "Dollar-duration-neutral butterfly"),
                   ("5.7", "Fifty-fifty butterfly"), ("5.8", "Regression-weighted butterfly"),
                   ("5.8.1", "Maturity-weighted butterfly"), ("5.9", "Low-risk factor"),
                   ("5.10", "Value factor"), ("5.11", "Carry factor"),
                   ("5.12", "Rolling down the yield curve"),
                   ("5.13", "Yield curve spread (flatteners & steepeners)"),
                   ("5.14", "CDS basis arbitrage"), ("5.15", "Swap-spread arbitrage")]),
    # ---- indexes ----
    Entry("6.2", "Cash-and-carry arbitrage", "indexes", "not-applicable"),
    Entry("6.3", "Dispersion trading in equity indexes", "indexes", "not-applicable", note="needs options"),
    Entry("6.3.1", "Dispersion trading - subset portfolio", "indexes", "not-applicable"),
    Entry("6.4", "Intraday arbitrage between index ETFs", "indexes", "not-applicable"),
    Entry("6.5", "Index volatility targeting with risk-free asset", "indexes", "betfair-later",
          note="as staking: scale stake by inverse price volatility; staking stays in quant's risk code"),
    # ---- volatility ----
    *(Entry(s, n, "volatility", "not-applicable", note="no VIX/variance products")
      for s, n in [("7.2", "VIX futures basis trading"), ("7.3", "Volatility carry with two ETNs"),
                   ("7.3.1", "Hedging short VXX with VIX futures"), ("7.4", "Volatility risk premium"),
                   ("7.4.1", "Volatility risk premium with Gamma hedging"),
                   ("7.5", "Volatility skew - long risk reversal"),
                   ("7.6", "Volatility trading with variance swaps")]),
    # ---- FX ----
    Entry("8.1", "Moving averages with HP filter", "FX", "not-applicable"),
    Entry("8.2", "Carry trade", "FX", "not-applicable"),
    Entry("8.2.1", "High-minus-low carry", "FX", "not-applicable"),
    Entry("8.3", "Dollar carry trade", "FX", "not-applicable"),
    Entry("8.4", "Momentum & carry combo", "FX", "not-applicable"),
    Entry("8.5", "FX triangular arbitrage", "FX", "betfair-detector", "dutch_arbitrage",
          "a closed loop of prices that does not multiply to 1 = a back book under 100%"),
    # ---- commodities ----
    Entry("9.1", "Roll yields", "commodities", "futures-later", note="alphalab.futures.roll"),
    Entry("9.2", "Trading based on hedging pressure", "commodities", "futures-later"),
    Entry("9.3", "Portfolio diversification with commodities", "commodities", "not-applicable"),
    Entry("9.4", "Value", "commodities", "futures-later"),
    Entry("9.5", "Skewness premium", "commodities", "futures-later"),
    Entry("9.6", "Trading with pricing models", "commodities", "not-applicable"),
    # ---- futures ----
    Entry("10.1", "Hedging risk with futures", "futures", "concept"),
    Entry("10.1.1", "Cross-hedging", "futures", "concept"),
    Entry("10.1.2", "Interest rate risk hedging", "futures", "concept"),
    Entry("10.2", "Calendar spread", "futures", "betfair-signal", "drift_10m",
          "early vs late price of the same runner"),
    Entry("10.3", "Contrarian trading (mean-reversion)", "futures", "betfair-signal", "reversal_15s"),
    Entry("10.3.1", "Contrarian trading - market activity", "futures", "betfair-signal", "volume_surge"),
    Entry("10.4", "Trend following (momentum)", "futures", "betfair-signal", "ma_cross"),
    # ---- structured, convertibles, tax, misc, distressed, real estate ----
    *(Entry(s, n, c, "not-applicable") for s, n, c in [
        ("11.2", "Carry, equity tranche - index hedging", "structured"),
        ("11.3", "Carry, senior/mezzanine - index hedging", "structured"),
        ("11.4", "Carry - tranche hedging", "structured"), ("11.5", "Carry - CDS hedging", "structured"),
        ("11.6", "CDOs - curve trades", "structured"),
        ("11.7", "Mortgage-backed security (MBS) trading", "structured"),
        ("12.1", "Convertible arbitrage", "convertibles"),
        ("12.2", "Convertible option-adjusted spread", "convertibles"),
        ("13.1", "Municipal bond tax arbitrage", "tax arbitrage"),
        ("13.2", "Cross-border tax arbitrage", "tax arbitrage"),
        ("13.2.1", "Cross-border tax arbitrage with options", "tax arbitrage"),
        ("14.1", "Inflation hedging - inflation swaps", "miscellaneous"),
        ("14.2", "TIPS-Treasury arbitrage", "miscellaneous"),
        ("14.3", "Weather risk - demand hedging", "miscellaneous"),
        ("14.4", "Energy - spark spread", "miscellaneous"),
        ("15.1", "Buying and holding distressed debt", "distressed"),
        ("15.2", "Active distressed investing", "distressed"),
        ("15.2.1", "Planning a reorganization", "distressed"),
        ("15.2.2", "Buying outstanding debt", "distressed"), ("15.2.3", "Loan-to-own", "distressed"),
        ("15.3", "Distress risk puzzle", "distressed"),
        ("15.3.1", "Distress risk puzzle - risk management", "distressed"),
        ("16.2", "Mixed-asset diversification with real estate", "real estate"),
        ("16.3", "Intra-asset diversification within real estate", "real estate"),
        ("16.3.1", "Property type diversification", "real estate"),
        ("16.3.2", "Economic diversification", "real estate"),
        ("16.3.3", "Property type and geographic diversification", "real estate"),
        ("16.4", "Real estate momentum - regional approach", "real estate"),
        ("16.5", "Inflation hedging with real estate", "real estate"),
        ("16.6", "Fix-and-flip", "real estate"),
    ]),
    # ---- cash ----
    Entry("17.2", "Money laundering - the dark side of cash", "cash", "excluded", note="illegal"),
    Entry("17.3", "Liquidity management", "cash", "concept",
          note="covered by quant's bankroll, exposure and kill-switch limits"),
    Entry("17.4", "Repurchase agreement (REPO)", "cash", "not-applicable"),
    Entry("17.5", "Pawnbroking", "cash", "not-applicable"),
    Entry("17.6", "Loan sharking", "cash", "excluded", note="illegal"),
    # ---- crypto, macro ----
    Entry("18.2", "Artificial neural network (ANN)", "crypto", "betfair-later",
          note="as an estimator in markets.betfair once there is enough real data; KNN first"),
    Entry("18.3", "Sentiment analysis - naive Bayes Bernoulli", "crypto", "not-applicable",
          note="no text data for greyhound markets"),
    Entry("19.2", "Fundamental macro momentum", "global macro", "not-applicable"),
    Entry("19.3", "Global macro inflation hedge", "global macro", "not-applicable"),
    Entry("19.4", "Global fixed-income strategy", "global macro", "not-applicable"),
    Entry("19.5", "Trading on economic announcements", "global macro", "not-applicable"),
)


EQUITY_HYPOTHESES = [
    dict(name="ma_single_50", sign=+1, expr="$close/Mean($close,50)-1", paper="3.11",
         rationale="151TS 3.11 single moving average: price above its 50-day MA marks an "
                   "uptrend that persists (slow information diffusion)."),
    dict(name="ma_cross_10_50", sign=+1, expr="Mean($close,10)/Mean($close,50)-1", paper="3.12",
         rationale="151TS 3.12 two moving averages: fast MA above slow MA = trend continuation."),
    dict(name="ma_three_5_20_60", sign=+1, paper="3.13",
         expr="Sign(Mean($close,5)-Mean($close,20))+Sign(Mean($close,20)-Mean($close,60))",
         rationale="151TS 3.13 three moving averages: aligned MAs confirm a trend more "
                   "reliably than one crossover."),
    dict(name="pivot_gap", sign=-1, paper="3.14",
         expr="$close/((Ref($high,1)+Ref($low,1)+Ref($close,1))/3)-1",
         rationale="151TS 3.14 support and resistance: price stretched above yesterday's pivot "
                   "tends to fall back towards it."),
    dict(name="channel_pos_20", sign=-1, paper="3.15",
         expr="($close-Min($low,20))/(Max($high,20)-Min($low,20)+0.0001)",
         rationale="151TS 3.15 channel: buy near the bottom of the 20-day range, sell near the "
                   "top (range-bound mean reversion)."),
    dict(name="rsq_trend_60", sign=+1, paper="4.3", expr="Slope($close,60)/$close*Rsquare($close,60)",
         rationale="151TS 4.3 R-squared: a trend that fits a straight line well (high R²) is "
                   "more persistent than a noisy one of the same slope."),
    dict(name="ibs", sign=-1, paper="4.4", expr="($close-$low)/($high-$low+0.0001)",
         rationale="151TS 4.4 mean reversion (internal bar strength): closing near the day's "
                   "high is followed by weaker next-day returns."),
]


def counts() -> Counter[str]:
    return Counter(e.verdict for e in CATALOGUE)


def catalogue_markdown() -> str:
    c = counts()
    lines = [
        "# 151 Trading Strategies: fit for Rabbitfish",
        "",
        "Source: Kakushadze & Serur (2018), *151 Trading Strategies*, SSRN 3247865. "
        "Generated from `alphalab.paper151.CATALOGUE`. Do not edit by hand.",
        "",
        "| Verdict | Count |",
        "|---|---|",
        *[f"| {v} | {c.get(v, 0)} |" for v in VERDICTS],
        f"| **total** | **{len(CATALOGUE)}** |",
        "",
        "| § | Strategy | Asset class | Verdict | Target | Note |",
        "|---|---|---|---|---|---|",
    ]

    def key(e: Entry):
        return [int(x) for x in e.section.split(".")]

    for e in sorted(CATALOGUE, key=key):
        lines.append(f"| {e.section} | {e.name} | {e.asset_class} | {e.verdict} | "
                     f"{e.target} | {e.note} |")
    return "\n".join(lines) + "\n"
