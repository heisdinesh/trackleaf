"""Write reports/evaluation_<crop>_<market>.json and .md (holdout WAPE, advice backtest, examples).

Usage (from forecast/):  .venv/bin/python -m scripts.evaluate [commodity] [market] [state]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from app import advice, data, report

OUT = Path(__file__).resolve().parents[1] / "reports"


def pct(x):
    return f"{x * 100:.1f}%"


def main(commodity="tomato", market="Kolar", state=None):
    info = data.resolve_market(commodity, market, state)
    st, mk = info["state"], info["market"]
    costs = advice.costs_for(commodity)
    ev = report.evaluation(commodity, st, mk)
    bt = report.advice_backtest(commodity, st, mk, costs)
    ex = report.examples(commodity, st, mk, costs)
    OUT.mkdir(exist_ok=True)
    stem = f"evaluation_{commodity}_{mk.lower().replace(' ', '_')}"
    (OUT / f"{stem}.json").write_text(json.dumps({"evaluation": ev, "backtest": bt, "examples": ex}, indent=2, default=str))

    L = [f"# {commodity.title()} @ {mk} ({st}): forecast evaluation", "",
         f"Held-out period: {ev['holdout_period']}. Metric: {ev['metric']}.", "",
         "| Horizon | Scope | n | Model | Tomorrow = today | Same week last year | Beats both? | p10-p90 coverage |",
         "|---|---|---|---|---|---|---|---|"]
    for h, scopes in ev["horizons"].items():
        for name, s in scopes.items():
            if not s.get("n"):
                continue
            both = "yes" if s["beats_naive"] and s["beats_same_week_last_year"] else "**no**"
            L.append(f"| {h}d | {name} | {s['n']} | {pct(s['wape_model'])} | {pct(s['wape_naive_today'])} | "
                     f"{pct(s['wape_same_week_last_year'])} | {both} | {pct(s['p10_p90_coverage'])} |")
    L += ["", "## Advice backtest (7-day hold vs sell now vs sell nearby)", "", bt["note"], "",
          f"Assumptions: {bt['assumptions']}", ""]
    for k in ("whole_backtest", "holdout"):
        s = bt[k]
        L.append(f"- **{k}**: {s['days']} days, advice best {pct(s['advice_was_best_pct'])} of the time, "
                 f"avg regret Rs {s['avg_regret_rs_per_q']}/q (always-sell-now: Rs {s['avg_regret_if_always_sell_now']}/q), "
                 f"worst Rs {s['worst_regret_rs_per_q']}/q on {s['worst_regret_date']}. Actions: {s['action_counts']}")
        hs = s["hold_vs_sell_now"]
        L.append(f"  - forecast-only *hold 7d vs sell now*: said hold on {hs['forecast_said_hold_days']} days, hold was actually "
                 f"better on {hs['hold_actually_better_days']}; decision correct {pct(hs['decision_correct_pct'])}, "
                 f"avg regret Rs {hs['avg_regret_rs_per_q']}/q vs Rs {hs['avg_regret_if_never_hold']}/q for never holding")
    L += ["", "## Price spikes (actual 7-day move > 30%)", "",
          "| Window | Dir | Max move | Price range | Days | Actions | Advice best | Avg regret | Always-sell-now regret | Worst | Hold/sell call correct |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in bt["spikes"]:
        L.append(f"| {s['start']} to {s['end']} | {s['direction']} | {s['max_move_pct']:.0f}% | "
                 f"{s['price_range'][0]:.0f}-{s['price_range'][1]:.0f} | {s['days']} | "
                 + ", ".join(f"{k} {v}" for k, v in s["action_counts"].items())
                 + f" | {pct(s['advice_was_best_pct'])} | Rs {s['avg_regret_rs_per_q']} | Rs {s['avg_regret_if_always_sell_now']} | "
                 f"Rs {s['worst_regret_rs_per_q']} | {pct(s['hold_vs_sell_now']['decision_correct_pct'])} |")
    L += ["", "## Example recommendations on real past dates", ""]
    for e in ex:
        if "error" in e:
            L.append(f"- **{e['as_of']}**: {e['error']}")
            continue
        o = e["outcome"]
        verdict = "" if not o else (f" → actual after 7d: {o['actual_price_after_7d']:.0f}; best was {o['best_action_in_hindsight']}"
                                    f" ({'right' if o['advice_was_right'] else 'wrong'}, regret Rs {o['regret_rs_per_q']}/q)")
        L.append(f"- **{e['as_of']}** — {e['advice']}{verdict}")
    (OUT / f"{stem}.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:])
