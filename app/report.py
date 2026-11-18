"""Evaluation report: holdout WAPE vs baselines, advice backtest, spikes, examples."""
from __future__ import annotations

from typing import List, Optional

import pandas as pd

from . import advice, model

DEFAULT_EXAMPLE_DATES = [
    "2023-06-26",  # start of the 2023 tomato crisis
    "2023-07-31",  # peak of the crisis
    "2023-08-21",  # crash after the crisis
    "2024-06-17",  # 2024 monsoon spike starting
    "2024-09-23",  # holdout: Oct-2024 run-up
    "2024-10-21",  # holdout: after the Oct peak
    "2024-12-09",  # holdout: recent
]


def evaluation(commodity: str, state: str, market: str, h_list=model.HORIZONS) -> dict:
    m = model.get_model(commodity, state)
    out = {
        "commodity": commodity, "state": state, "market": market,
        "holdout_period": f"origins from {m.holdout_start.date()} to {m.data_end.date()} (target dates inside data)",
        "metric": "WAPE = sum|actual - forecast| / sum|actual| (lower is better)",
        "horizons": {},
    }
    for h in h_list:
        hold = m.holdout_predictions(h)
        wf = m.walk_forward(h)
        out["horizons"][str(h)] = {
            "holdout_this_market": model.score(hold[hold["market"] == market]),
            "holdout_all_markets_in_state": model.score(hold),
            "walk_forward_this_market_2023_04_to_2024_12": model.score(wf[wf["market"] == market]),
        }
    return out


def advice_backtest(commodity: str, state: str, market: str, costs: advice.Costs, h: int = 7) -> dict:
    m = model.get_model(commodity, state)
    wf = m.walk_forward(h, market=market)
    bt = advice.backtest(m, market, wf, costs, h)
    hold = bt[bt["date"] >= m.holdout_start]
    return {
        "assumptions": costs.__dict__,
        "note": ("Every decision uses a model trained only on data before that month. "
                 "Regret = Rs/quintal lost versus the best of {sell now, sell nearby, hold 7d} in hindsight."),
        "whole_backtest": advice.summarize(bt),
        "holdout": advice.summarize(hold),
        "spikes": advice.spike_windows(bt),
    }


def examples(commodity: str, state: str, market: str, costs: advice.Costs,
             dates: Optional[List[str]] = None, h: int = 7) -> List[dict]:
    m = model.get_model(commodity, state)
    res = []
    for d in dates or DEFAULT_EXAMPLE_DATES:
        ts = pd.Timestamp(d)
        try:
            r = advice.recommend(m, market, ts, costs, h=h)
        except KeyError as e:
            res.append({"as_of": d, "error": str(e)})
            continue
        actual = r["forecast"]["actual"]
        outcome = None
        if actual is not None:
            hv = advice.hold_value(actual, h, costs)
            options = {"SELL_NOW": r["price_today"], "HOLD": hv}
            if r["nearby_net_best"] is not None:
                options["SELL_NEARBY"] = r["nearby_net_best"]
            best = max(options, key=options.get)
            outcome = {
                "actual_price_after_7d": actual,
                "best_action_in_hindsight": best,
                "advice_was_right": best == r["action"],
                "regret_rs_per_q": round(options[best] - options[r["action"]], 1),
            }
        res.append({"as_of": d, "action": r["action"], "price_today": r["price_today"],
                    "forecast_7d": r["forecast"]["forecast"], "range": r["forecast"]["range_p10_p90"],
                    "advice": r["advice"], "outcome": outcome})
    return res
