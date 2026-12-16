"""151 Trading Strategies equity hypotheses: pre-registered and gate-clean (no data needed)."""

from alphalab import expr as E
from alphalab.factors.hypotheses import HYPOTHESES
from alphalab.leakage import future_noise_test
from alphalab.paper151 import EQUITY_HYPOTHESES


def test_registered_in_main_hypothesis_list():
    names = [h["name"] for h in HYPOTHESES]
    for h in EQUITY_HYPOTHESES:
        assert names.count(h["name"]) == 1


def test_each_parses_has_sign_rationale_and_no_lookahead():
    for h in EQUITY_HYPOTHESES:
        E.parse(h["expr"])
        assert h["sign"] in (1, -1) and h["rationale"].startswith("151TS")
        ok, why = future_noise_test(h["expr"])
        assert ok, (h["name"], why)
