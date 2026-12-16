"""Screen the pre-registered 151 Trading Strategies equity hypotheses through the lab's
own discovery gates and evaluation (same code path as `alphalab discover`), on the
DISCOVERY window only. Every candidate is logged to the run's Ledger.

    python scripts/screen_paper151.py -c configs/cn_csi300.yaml
"""
from __future__ import annotations

import argparse
import json

from alphalab import data
from alphalab import expr as E
from alphalab.config import load as load_config
from alphalab.factors.zoo import alpha158_exprs
from alphalab.ledger import Ledger
from alphalab.library import Library
from alphalab.paper151 import EQUITY_HYPOTHESES
from alphalab.pipeline.discover import _evaluate, _screen

ap = argparse.ArgumentParser()
ap.add_argument("-c", "--config", default="configs/cn_csi300.yaml")
ap.add_argument("--out", default=None)
a = ap.parse_args()
cfg = load_config(a.config)
data.init(cfg)
ledger = Ledger(cfg.run_dir / "ledger.csv", cfg=cfg)
lib = Library(cfg.run_dir / "library.json")
zoo = E.Zoo(alpha158_exprs() + [v["expr"] for v in lib.items.values()])
end_valid = f"{cfg.splits.valid_years[-1]}-12-31"
y = data.label(cfg, cfg.splits.discover_start, end_valid)
cands = [dict(h, source="hypothesis") for h in EQUITY_HYPOTHESES]
screened = _screen(cfg, cands, zoo, ledger, set())
rows, _, rejects = _evaluate(cfg, screened, y, end_valid)
t_min = cfg.gates.t_stat_min
out = []
for r in rows:
    status = "pass" if (r["ic_t"] >= t_min and not r["wrong_sign"]) else "reject"
    reason = "wrong sign" if r["wrong_sign"] else (f"t {r['ic_t']:.2f} < {t_min}" if status == "reject" else "t >= threshold, right sign")
    ledger.log(stage="paper151-hypothesis", name=r["name"], source="hypothesis", expr=r["expr"],
               fingerprint=r["fingerprint"], nodes=r["nodes"], zoo_overlap=r["zoo_overlap"],
               family=r["family"], rationale=r["rationale"], ic_mean=r["ic_mean"], ic_t=r["ic_t"],
               ls_sharpe_ann=r["ls_sharpe_ann"], status=status, reason=reason)
    out.append(dict(name=r["name"], paper=r.get("paper"), sign=r["sign"], ic_mean=round(r["ic_mean"], 4),
                    ic_t=round(r["ic_t"], 2), ls_sharpe_ann=round(r["ls_sharpe_ann"], 2),
                    later_ic=round(r["later_ic_mean"], 4), inner_oos_t=round(r["inner_oos_t"], 2),
                    zoo_overlap=r["zoo_overlap"], wrong_sign=bool(r["wrong_sign"]), status=status))
for c, why in rejects:
    out.append(dict(name=c["name"], status="reject", reason=f"numerical: {why}"))
screened_names = {c["name"] for c in screened}
for c in cands:
    if c["name"] not in screened_names:
        out.append(dict(name=c["name"], status="reject", reason="failed screen (see ledger)"))
print(json.dumps(out, indent=2))
if a.out:
    open(a.out, "w").write(json.dumps(out, indent=2))
