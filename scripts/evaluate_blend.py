"""Blend the model with the two baselines, weights chosen per crop x horizon on validation.

    .venv/bin/python -m scripts.evaluate_blend                 # uses the API's input groups
    .venv/bin/python -m scripts.evaluate_blend national        # or another set of groups

    log(forecast) = log(today) + a * (log(model) - log(today)) + b * (log(same week last yr) - log(today))

a = 1, b = 0 is the plain model; a = b = 0 is "tomorrow = today". (a, b) are picked on the validation
window (Mar-Aug 2024, monthly refits) by the lowest mean WAPE-relative-to-today over the crop's
states, then applied unchanged to the test window (from Sep 2024). p10/p90 move with p50.
Writes app/blend_weights.json (read by app/model.py) and reports/blend_evaluation.md.
"""
from __future__ import annotations

import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from app import data, model

warnings.filterwarnings("ignore")

STATES = ["Karnataka", "Maharashtra", "Rajasthan", "Uttar Pradesh"]
VAL_START, VAL_END = pd.Timestamp("2024-03-01"), pd.Timestamp("2024-09-01")
A_GRID = np.round(np.arange(0, 1.51, 0.1), 2)
B_GRID = np.round(np.arange(0, 0.61, 0.1), 2)
ROOT = Path(__file__).resolve().parents[1]


blend = model.apply_blend


def rel(p: pd.DataFrame) -> float:
    return model.wape(p["actual"], p["pred"]) / model.wape(p["actual"], p["naive"])


def main(groups=None):
    t0 = time.time()
    groups = tuple(groups) if groups else model.ACTIVE_GROUPS
    preds = {}
    for crop in data.COMMODITIES:
        for state in STATES:
            try:
                if data.state_panel(crop, state).shape[1] < 2:
                    continue
            except ValueError:
                continue
            m = model.CropStateModel(crop, state, groups, blend=False)
            for h in model.HORIZONS:
                val = m.walk_forward(h, start=VAL_START)
                val = val[(val["date"] < VAL_END) & val["actual"].notna()].dropna(subset=["naive"])
                test = m.holdout_predictions(h).dropna(subset=["actual", "naive"])
                preds[(crop, state, h)] = (val, test)
            print(f"{crop:7s} {state}", flush=True)

    weights, rows = {}, []
    for crop in data.COMMODITIES:
        for h in model.HORIZONS:
            keys = [k for k in preds if k[0] == crop and k[2] == h]
            if not keys:
                continue
            grid = [(np.mean([rel(blend(preds[k][0], a, b)) for k in keys]), a, b)
                    for a in A_GRID for b in B_GRID]
            _, a, b = min(grid)
            weights[f"{crop}|{h}"] = {"a": float(a), "b": float(b)}
            for k in keys:
                val, test = preds[k]
                for split, p in (("validation", val), ("test", test)):
                    bl = blend(p, a, b)
                    sn = p.dropna(subset=["seasonal_naive"])
                    rows.append({
                        "crop": crop, "state": k[1], "h": h, "split": split, "a": a, "b": b,
                        "wape_model": model.wape(p["actual"], p["pred"]),
                        "wape_blend": model.wape(bl["actual"], bl["pred"]),
                        "wape_today": model.wape(p["actual"], p["naive"]),
                        "wape_same_week_ly": model.wape(sn["actual"], sn["seasonal_naive"]) if len(sn) else np.nan,
                        "cov_model": float(((p["actual"] >= p["p10"]) & (p["actual"] <= p["p90"])).mean()),
                        "cov_blend": float(((bl["actual"] >= bl["p10"]) & (bl["actual"] <= bl["p90"])).mean()),
                    })
    df = pd.DataFrame(rows)

    def table(split: str) -> str:
        d = df[df["split"] == split]
        g = d.groupby("h").agg(model=("wape_model", "mean"), blend=("wape_blend", "mean"),
                               today=("wape_today", "mean"), lastyr=("wape_same_week_ly", "mean"),
                               cov_model=("cov_model", "mean"), cov_blend=("cov_blend", "mean"))
        beat_m = d.assign(x=d.wape_model < d.wape_today).groupby("h")["x"].agg(["sum", "size"])
        beat_b = d.assign(x=d.wape_blend < d.wape_today).groupby("h")["x"].agg(["sum", "size"])
        best = d.assign(x=d.wape_blend <= d[["wape_today", "wape_same_week_ly"]].min(axis=1)).groupby("h")["x"].sum()
        lines = ["| Horizon | Model | **Blend** | Tomorrow = today | Same week last yr | Pairs model beats today | "
                 "Pairs blend beats today | Pairs blend ≤ both baselines | Range coverage model → blend |",
                 "|---|---|---|---|---|---|---|---|---|"]
        for h, r in g.iterrows():
            lines.append(f"| {h}d | {r.model:.1%} | **{r.blend:.1%}** | {r.today:.1%} | {r.lastyr:.1%} | "
                         f"{beat_m.loc[h, 'sum']}/{beat_m.loc[h, 'size']} | {beat_b.loc[h, 'sum']}/{beat_b.loc[h, 'size']} | "
                         f"{best.loc[h]}/{beat_b.loc[h, 'size']} | {r.cov_model:.0%} → {r.cov_blend:.0%} |")
        return "\n".join(lines)

    crop_t = df[df["split"] == "test"].groupby(["crop", "h"]).agg(
        a=("a", "first"), b=("b", "first"), model=("wape_model", "mean"), blend=("wape_blend", "mean"),
        today=("wape_today", "mean"), lastyr=("wape_same_week_ly", "mean"))
    crop_lines = ["| Crop | Horizon | a (model) | b (last yr) | Model | Blend | Today | Last yr |",
                  "|---|---|---|---|---|---|---|---|"]
    for (crop, h), r in crop_t.iterrows():
        crop_lines.append(f"| {crop} | {h}d | {r.a:.1f} | {r.b:.1f} | {r.model:.1%} | **{r.blend:.1%}** | "
                          f"{r.today:.1%} | {r.lastyr:.1%} |")

    md = f"""# Blending the model with the baselines

Generated by `scripts/evaluate_blend.py` in {time.time() - t0:.0f} s, input groups: {list(groups) or ['base']}.
Weights per crop x horizon chosen on **validation** (Mar-Aug 2024), then applied unchanged to **test**
(from Sep 2024). WAPE averaged over crop x state pairs (each pooled over its mandis).

## Validation (weights chosen here)
{table("validation")}

## Test
{table("test")}

## Test by crop, with the chosen weights
{chr(10).join(crop_lines)}
"""
    (ROOT / "reports" / "blend_evaluation.md").write_text(md)
    (ROOT / "app" / "blend_weights.json").write_text(json.dumps(
        {"groups": list(groups), "chosen_on": f"{VAL_START.date()}..{VAL_END.date()}", "weights": weights}, indent=1))
    print(md)


if __name__ == "__main__":
    main(sys.argv[1:])
