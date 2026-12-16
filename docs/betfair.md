# Betfair greyhounds (`alphalab.markets.betfair`)

Research half of the Rabbitfish Betfair system. Production (recorder, strategy, risk,
paper/live) lives in the private repo `rabbitfish_quant`; this module trains and judges models
and exports them as artifacts. **It never places an order.**

Install: `pip install -e ".[betfair]"` (needs access to `rabbitfish_quant`). Tests skip without it.

## Protocol

| Step | Command | Rule it enforces |
|---|---|---|
| 1. Data → rows | `python -m alphalab.markets.betfair dataset <dirs/.tar/.bz2>` | point-in-time features from `rabbitfish_quant.features`; labels read after the row is frozen |
| 2. Pre-register | `... prereg --min-matched X --train-end D1 --validate-end D2 --test-end D3` | universe and splits fixed before results; hash-stamped; changes refused |
| 3. Variants | `... variant --name N --features basic --l2 1` | fit on TRAIN, score on VALIDATE; **every** call logged to `runs/betfair/ledger.csv` |
| 4. One-shot test | `... test --name N --features basic` | TEST evaluated once (burn marker); Deflated Sharpe over all variants; validity card; artifact exported `tradeable: false` |
| 5. Promote | PR into `rabbitfish_quant/models/` with the card | only a reviewed PR sets `tradeable: true` |
| D10 check | `... timestamps --receipts *.recv.csv.bz2 --streams <market files>` | are Delayed-key recordings a faithful timeline? |

## 151 Trading Strategies signals

`--features paper151_basic` (works on free Basic data) or `paper151_ladder` (needs
recordings) adds the ten signals translated from *151 Trading Strategies*
(`rabbitfish_quant.features.signals`; verdicts for all 175 entries in
`docs/research/08-151-trading-strategies-fit.md`). They are mixed in **one** conditional logit
(the paper's 3.20 alpha combos), never run as separate bets. `--estimator knn` (3.17) adds
`log_p_knn`, the smoothed win rate of the 50 nearest training runners from other races, which
the logit then weighs against the market. KNN models cannot be exported to quant yet.

The same contract runs through every universe: a signal scores instruments within a
cross-section (a race here; a trading day in the equity lab), and one combiner per universe
mixes them.

## Data

- **Training (D23):** free Betfair *Basic* historical data: GB greyhound WIN, 12 months
  (1-minute last-traded price, BSP, results). Ladder features are constants here, so use
  `--features basic`.
- **Fill-realistic test:** your own recordings (full ladder) from rabbitfish_quant's recorder,
  backtested with `python -m rabbitfish_quant.backtest`.
- Never commit data. Raw files live in R2.

## Validity card tiers

- `research-aid`: default. No performance claim.
- `historical-backtest`: beats market log-loss, positive ROI after commission, CLV > 0,
  Deflated Sharpe >= 0.95 over all variants, clean one-shot test. Next step is the flumine
  backtest on recordings, then paper trading (quant gate D28).

`fill_realism` is always `NO` here, because the simulation assumes fills at the best back
price. The card says so rather than hiding it.

## What the synthetic tests show

On synthetic races with a planted "market under-reacts to late drift" edge, the model finds a
negative `drift_5m` weight and a validation log-loss gain of ~0.026 per race (ROI about +28%).
On a fair market the fit still finds a *noise* weight, but the out-of-sample gain is ~0.002
(ROI about −4%). That is why every variant is validated and counted. None of this is evidence
about real markets.
