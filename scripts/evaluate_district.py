"""Backtest the whole-district plan ("where and when to sell") against simpler policies.

    .venv/bin/python -m scripts.evaluate_district

Policies, all judged in realistic rupees per quintal (habitual mandi premiums removed, spoilage
included), on every district with >= 2 modelled mandis, every 3rd day:
    sell_hub    sell today at the district's busiest mandi (baseline)
    hold_hub    sell today wherever the realistic price is best, or hold 7 days at the busiest mandi
    hold_fresh  ... or hold 7 days at any mandi that reported today
    hold_all    ... or hold 7 days at any mandi with a forecast
The hold_at rule is chosen on validation (Mar-Aug 2024) and confirmed on test (from Sep 2024).
Writes reports/district_evaluation.md
"""
from __future__ import annotations

import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from app import advice, data, model

warnings.filterwarnings("ignore")

STATES = ["Karnataka", "Maharashtra", "Rajasthan", "Uttar Pradesh"]
VAL = (pd.Timestamp("2024-03-01"), pd.Timestamp("2024-08-31"))
TEST_END = pd.Timestamp("2024-12-24")  # 7-day outcomes must be inside the data
POLICIES = ["hold_hub", "hold_fresh", "hold_all"]
STEP_DAYS = 3
MIN_GAIN = 0.01
REPORTS = Path(__file__).resolve().parents[1] / "reports"


def main():
    t0 = time.time()
    rows = []
    for crop in data.COMMODITIES:
        c = advice.costs_for(crop)
        for state in STATES:
            try:
                m = model.get_model(crop, state)
                dist = data.district_of(crop, state)
                panel = data.state_panel(crop, state)
            except ValueError:
                continue
            districts = sorted({dist[mk] for mk in panel.columns if mk in dist})
            districts = [d for d in districts if len(advice.district_markets(crop, state, d)) >= 2]
            for d in districts:
                for day in pd.date_range(VAL[0], TEST_END, freq=f"{STEP_DAYS}D"):
                    res = {}
                    for pol in POLICIES:
                        try:
                            plan = advice.district_plan(m, d, day, c, 1.0, hold_at=pol.split("_")[1], horizons=(7,))
                        except KeyError:
                            break
                        res[pol] = plan
                    if len(res) < len(POLICIES):
                        continue
                    out = res["hold_all"]["outcome"]
                    if out is None:
                        continue
                    opts = out["options_realized"]
                    hub = res["hold_all"]["hub"]
                    if f"SELL_NOW|{hub}" not in opts:
                        continue
                    row = {"crop": crop, "state": state, "district": d, "date": day,
                           "split": "validation" if day <= VAL[1] else "test",
                           "best": max(opts.values()), "sell_hub": opts[f"SELL_NOW|{hub}"]}
                    ok = True
                    for pol in POLICIES:
                        key = f"{res[pol]['action']}|{res[pol]['market']}"
                        if key not in opts:
                            ok = False
                            break
                        row[pol] = opts[key]
                        row[pol + "_held"] = res[pol]["action"] == "HOLD"
                    if ok:
                        rows.append(row)
            print(f"{crop:7s} {state:14s} {len(districts)} districts, {len(rows)} rows so far", flush=True)

    df = pd.DataFrame(rows)
    pols = ["sell_hub"] + POLICIES

    def table(split):
        d = df[df["split"] == split]
        lines = ["| Policy | Avg Rs/q got | Gain vs sell at hub (Rs/q) | Gain % | Lost vs best choice (Rs/q) | Best choice % | Held % |",
                 "|---|---|---|---|---|---|---|"]
        for p in pols:
            gain = d[p] - d["sell_hub"]
            regret = d["best"] - d[p]
            held = d[p + "_held"].mean() if p + "_held" in d else 0.0
            lines.append(f"| {p} | {d[p].mean():.0f} | {gain.mean():+.0f} | {gain.sum() / d['sell_hub'].sum():+.1%} | "
                         f"{regret.mean():.0f} | {(regret <= 1e-6).mean():.0%} | {held:.0%} |")
        return f"{len(d)} decisions, {d['district'].nunique()} districts\n\n" + "\n".join(lines)

    val = df[df["split"] == "validation"]
    # hold_hub is the safe default (never recommends holding at a mandi with a stale or odd quote);
    # a wider rule is adopted only if it gains more than MIN_GAIN of the average price on validation.
    gain = {p: (val[p] - val["sell_hub"]).mean() for p in POLICIES}
    best = max(POLICIES, key=gain.get)
    choice = best if gain[best] - gain["hold_hub"] > MIN_GAIN * val["sell_hub"].mean() else "hold_hub"
    by_crop = df[df["split"] == "test"].groupby("crop").apply(
        lambda g: pd.Series({p: (g[p] - g["sell_hub"]).mean() for p in POLICIES} | {"decisions": len(g)}))
    crop_lines = ["| Crop | Decisions | " + " | ".join(POLICIES) + " |", "|---" * (len(POLICIES) + 2) + "|"]
    for crop, r in by_crop.iterrows():
        crop_lines.append(f"| {crop} | {int(r.decisions)} | " + " | ".join(f"{r[p]:+.0f}" for p in POLICIES) + " |")

    md = f"""# District plan backtest: where and when to sell

Generated by `scripts/evaluate_district.py` in {time.time() - t0:.0f} s. Every {STEP_DAYS}rd day, every district
with >= 2 modelled mandis, 5 crops x 4 states. Values are realistic Rs/quintal actually obtained (a mandi's
habitual premium over the district's busiest mandi removed; holding includes spoilage and storage).
Policy chosen on validation: **{choice}**.

## Validation (Mar-Aug 2024)
{table("validation")}

## Test (Sep-Dec 2024)
{table("test")}

## Test: average gain vs selling at the hub, Rs/quintal, by crop
{chr(10).join(crop_lines)}
"""
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "district_evaluation.md").write_text(md)
    print(md)


if __name__ == "__main__":
    main()
