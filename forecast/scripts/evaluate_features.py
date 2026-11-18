"""Do weather, arrivals and all-India price signals help? Ablation of the app model's input groups, 7d and 30d, all mandis.

    .venv/bin/python -m scripts.evaluate_features                  # every crop x state with >= 2 mandis
    .venv/bin/python -m scripts.evaluate_features tomato onion     # some crops only

For each crop x state, the pooled LightGBM quantile model (app/model.py) is trained with
    base | +weather | +arrivals | +national | +arrivals+national | +weather+arrivals
and scored on
    validation  origins Mar-Aug 2024, each month predicted by a model trained on targets before it
    test        origins from the holdout start (Sep 2024), one model trained on targets before it
Metrics (pooled over all mandis of the crop x state):
    WAPE and WAPE relative to "today's price" (rel < 1 means the model beats it), p10-p90 coverage,
    pinball loss of the three quantiles (scaled by mean price), and the Rs/quintal lost by the 7-day
    hold-vs-sell-now advice (all days and spike days, |7-day move| > 30%).
The input set with the lowest mean relative WAPE on VALIDATION is chosen per horizon; the test
numbers are reported for every set but not used for the choice.
Writes reports/feature_evaluation.md and .json.
"""
from __future__ import annotations

import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from app import advice, data, model

warnings.filterwarnings("ignore")

STATES = ["Karnataka", "Maharashtra", "Rajasthan", "Uttar Pradesh"]
SETS = {"base": (), "+weather": ("weather",), "+arrivals": ("arrivals",),
        "+national": ("national",), "+arrivals+national": ("arrivals", "national"),
        "+weather+arrivals": ("weather", "arrivals")}
VAL_START, VAL_END = pd.Timestamp("2024-03-01"), pd.Timestamp("2024-09-01")
SPIKE = 0.30
MIN_GAIN = 0.005  # extra inputs must cut mean relative WAPE by >= 0.5% to be adopted
REPORTS = Path(__file__).resolve().parents[1] / "reports"


def pinball(p: pd.DataFrame) -> float:
    y = p["actual"].values
    loss = 0.0
    for q in model.QUANTILES:
        d = y - p[f"p{int(q * 100)}"].values
        loss += np.mean(np.maximum(q * d, (q - 1) * d))
    return float(loss / len(model.QUANTILES) / np.mean(y))


def advice_loss(p: pd.DataFrame, c: advice.Costs) -> tuple[float, float]:
    hold_real = advice.hold_value(p["actual"], 7, c)
    hold = advice.hold_value(p["pred"], 7, c) > p["price"] * (1 + c.min_gain)
    regret = np.maximum(p["price"], hold_real) - np.where(hold, hold_real, p["price"])
    spike = (p["actual"] / p["price"] - 1).abs() > SPIKE
    return float(regret.mean()), float(regret[spike].mean()) if spike.any() else float("nan")


def metrics(p: pd.DataFrame, crop: str, h: int) -> dict:
    p = p.dropna(subset=["actual", "pred", "naive"])
    out = {
        "n": int(len(p)), "mandis": int(p["market"].nunique()),
        "wape": model.wape(p["actual"], p["pred"]),
        "wape_naive": model.wape(p["actual"], p["naive"]),
        "coverage": float(((p["actual"] >= p["p10"]) & (p["actual"] <= p["p90"])).mean()),
        "pinball": pinball(p),
    }
    sn = p.dropna(subset=["seasonal_naive"])
    out["wape_same_week_ly"] = model.wape(sn["actual"], sn["seasonal_naive"]) if len(sn) else None
    out["rel"] = out["wape"] / out["wape_naive"]
    per = p.groupby("market").apply(lambda g: model.wape(g["actual"], g["pred"]) < model.wape(g["actual"], g["naive"]))
    out["mandis_beating_naive"] = int(per.sum())
    if h == 7:
        out["advice_loss"], out["advice_loss_spike"] = advice_loss(p, advice.costs_for(crop))
    return out


def evaluate(crop: str, state: str) -> list:
    rows = []
    for name, groups in SETS.items():
        m = model.CropStateModel(crop, state, groups, blend=False)
        for h in (7, 30):
            val = m.walk_forward(h, start=VAL_START)
            val = val[(val["date"] < VAL_END) & val["actual"].notna()]
            test = m.holdout_predictions(h)
            for split, p in (("validation", val), ("test", test)):
                if p.empty:
                    continue
                rows.append({"crop": crop, "state": state, "set": name, "h": h, "split": split,
                             **metrics(p, crop, h)})
    return rows


def has_arrivals(crop: str, state: str) -> str:
    st = data.state_arrivals(crop, state) is not None
    mk = data.market_arrivals(crop, state)
    return f"state {'yes' if st else 'no'}, mandis {0 if mk is None else mk.shape[1]}"


def main(crops=None):
    t0 = time.time()
    crops = crops or data.COMMODITIES
    rows, coverage = [], {}
    for crop in crops:
        for state in STATES:
            try:
                n = data.state_panel(crop, state).shape[1]
            except ValueError:  # no mandi with enough reporting days
                continue
            if n < 2:
                continue
            coverage[f"{crop} / {state}"] = f"{n} mandis; arrivals: {has_arrivals(crop, state)}"
            print(f"{crop:7s} {state:14s} {n:3d} mandis ...", flush=True)
            rows += evaluate(crop, state)
    df = pd.DataFrame(rows)

    # Choose per horizon on validation: mean relative WAPE over crop x state pairs. Extra inputs are
    # only adopted if they beat `base` by at least MIN_GAIN; ties go to the simpler set.
    val = df[df["split"] == "validation"]
    choice = {}
    for h in (7, 30):
        means = val[val["h"] == h].groupby("set")["rel"].mean()
        best = min(SETS, key=lambda s: (round(means[s], 4), list(SETS).index(s)))
        choice[h] = best if means[best] < means["base"] * (1 - MIN_GAIN) else "base"

    def summary(split: str, h: int) -> pd.DataFrame:
        d = df[(df["split"] == split) & (df["h"] == h)]
        g = d.groupby("set").agg(
            mean_rel_wape=("rel", "mean"), mean_wape=("wape", "mean"), mean_wape_naive=("wape_naive", "mean"),
            pairs_beating_naive=("rel", lambda r: int((r < 1).sum())), pairs=("rel", "size"),
            coverage=("coverage", "mean"), pinball=("pinball", "mean"),
            **({"advice_loss": ("advice_loss", "mean"), "advice_loss_spike": ("advice_loss_spike", "mean")}
               if h == 7 else {}),
        )
        return g.reindex(list(SETS)).reset_index()

    def md(t: pd.DataFrame, h: int) -> str:
        cols = ["Inputs", "WAPE ÷ today's price", "Model WAPE", "Today's price WAPE",
                "Pairs beating today's price", "p10–p90 coverage", "Pinball (÷ mean price)"]
        if h == 7:
            cols += ["Advice loss Rs/q (all days)", "(spike days)"]
        lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
        for r in t.itertuples():
            name = f"**{r.set}** ✓" if r.set == choice[h] else r.set
            vals = [name, f"{r.mean_rel_wape:.3f}", f"{r.mean_wape:.1%}", f"{r.mean_wape_naive:.1%}",
                    f"{r.pairs_beating_naive}/{r.pairs}", f"{r.coverage:.0%}", f"{r.pinball:.4f}"]
            if h == 7:
                vals += [f"{r.advice_loss:.0f}", f"{r.advice_loss_spike:.0f}"]
            lines.append("| " + " | ".join(vals) + " |")
        return "\n".join(lines)

    per_pair = df[(df["split"] == "test")].pivot_table(index=["crop", "state"], columns=["h", "set"], values="rel")
    pair_lines = ["| Crop / state | " + " | ".join(f"{h}d {s}" for h, s in per_pair.columns) + " |",
                  "|---" * (len(per_pair.columns) + 1) + "|"]
    for idx, r in per_pair.iterrows():
        pair_lines.append(f"| {idx[0]} / {idx[1]} | " + " | ".join(f"{v:.2f}" for v in r.values) + " |")

    out = f"""# Do weather and arrivals help? (pooled app model, all mandis)

Generated by `scripts/evaluate_features.py` in {time.time() - t0:.0f} s. Averages are over crop x state
pairs (each pair pooled over its mandis). "WAPE ÷ today's price" below 1 means the model beats the
"price stays the same" baseline. Input sets are chosen on **validation** (Mar-Aug 2024, monthly
refits); **test** (from Sep 2024) is reported for all sets but not used to choose. ✓ = chosen
(extra inputs must improve the validation ratio by at least {MIN_GAIN:.1%} over base).

Data used per pair: {"; ".join(f"{k}: {v}" for k, v in coverage.items())}.

## 7 days ahead

### Validation (choose)
{md(summary("validation", 7), 7)}

### Test
{md(summary("test", 7), 7)}

## 30 days ahead

### Validation (choose)
{md(summary("validation", 30), 30)}

### Test
{md(summary("test", 30), 30)}

## Test, WAPE ÷ today's price per crop x state

{chr(10).join(pair_lines)}

**Chosen on validation:** 7d `{choice[7]}`, 30d `{choice[30]}`.
"""
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "feature_evaluation.md").write_text(out)
    (REPORTS / "feature_evaluation.json").write_text(json.dumps(
        {"choice": {str(k): v for k, v in choice.items()}, "rows": df.to_dict("records")}, indent=1, default=float))
    print(out)
    return choice, df


if __name__ == "__main__":
    main(sys.argv[1:] or None)
