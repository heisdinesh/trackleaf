"""Train and test remaining-shelf-life models on synthetic batches.

Compared on batches never used for training (split by batch):
    physics          kinetics.py with the default crop parameters, temperature + humidity only
    physics + gas    same, with the gas-rise factor
    ML (no gas)      LightGBM on what a farmer without a sensor has (weather history + forecast)
    ML (with gas)    LightGBM that also sees the MQ-135 rise and its 24 h slope
Target: log(1 + remaining days), so a 2-day error on a 5-day tomato counts more than on a 90-day onion.
Writes data/shelflife/model_{gas,nogas}.txt and reports/shelflife_evaluation.md.
"""
from __future__ import annotations

import json
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

from .store import ROOT
from .synthetic import FEATURES, NO_GAS

REPORTS = Path(__file__).resolve().parents[1] / "reports"
PARAMS = dict(n_estimators=400, learning_rate=0.05, num_leaves=31, min_child_samples=20,
              subsample=0.8, subsample_freq=1, colsample_bytree=0.9, verbose=-1, random_state=0)


def _fit(train: pd.DataFrame, cols: list) -> lgb.LGBMRegressor:
    m = lgb.LGBMRegressor(**PARAMS)
    m.fit(train[cols], np.log1p(train["remaining_days"]), categorical_feature=["crop_id"])
    return m


def predict(model: lgb.LGBMRegressor, X: pd.DataFrame) -> np.ndarray:
    return np.expm1(model.predict(X)).clip(0, None)


def train(df: pd.DataFrame, test_share: float = 0.2, seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    batches = df["batch"].unique()
    test_b = set(rng.choice(batches, int(len(batches) * test_share), replace=False))
    is_test = df["batch"].isin(test_b)
    tr, te = df[~is_test], df[is_test].copy()

    m_gas, m_nogas = _fit(tr, FEATURES), _fit(tr, NO_GAS)
    te["ml_gas"] = predict(m_gas, te[FEATURES])
    te["ml_nogas"] = predict(m_nogas, te[NO_GAS])
    te["physics"] = te["physics_days"]
    te["physics_gas"] = te["physics_gas_days"]

    methods = {"physics": "Physics (temp + humidity)", "physics_gas": "Physics + gas",
               "ml_nogas": "ML, no sensor", "ml_gas": "ML, with gas sensor"}

    def scores(g: pd.DataFrame) -> dict:
        y = g["remaining_days"]
        out = {}
        for k in methods:
            err = g[k] - y
            out[k] = {"mae_days": float(err.abs().mean()),
                      "mape": float((err.abs() / y.clip(lower=0.5)).median()),
                      # the decision that matters: "can I hold 7 more days?"
                      "hold7_right": float(((g[k] >= 7) == (y >= 7)).mean()),
                      "hold7_unsafe": float(((g[k] >= 7) & (y < 7)).mean())}
        return out

    overall = scores(te)
    by_crop = {c: scores(g) for c, g in te.groupby("crop")}

    ROOT.mkdir(parents=True, exist_ok=True)
    m_gas.booster_.save_model(str(ROOT / "model_gas.txt"))
    m_nogas.booster_.save_model(str(ROOT / "model_nogas.txt"))
    (ROOT / "model_meta.json").write_text(json.dumps(
        {"features_gas": FEATURES, "features_nogas": NO_GAS, "train_rows": len(tr), "test_rows": len(te),
         "test_batches": len(test_b)}, indent=1))

    def table(s: dict) -> str:
        lines = ["| Method | Avg error (days) | Median % error | 'Hold 7 days?' right | Said hold but it spoiled |",
                 "|---|---|---|---|---|"]
        for k, name in methods.items():
            v = s[k]
            lines.append(f"| {name} | {v['mae_days']:.2f} | {v['mape']:.0%} | {v['hold7_right']:.0%} | {v['hold7_unsafe']:.1%} |")
        return "\n".join(lines)

    crop_lines = ["| Crop | Test cases | Physics | Physics + gas | ML, no sensor | ML, with gas |", "|---|---|---|---|---|---|"]
    for c, s in by_crop.items():
        n = int((te["crop"] == c).sum())
        crop_lines.append(f"| {c} | {n} | " + " | ".join(f"{s[k]['mae_days']:.2f}" for k in methods) + " |")

    md = f"""# Shelf-life model: synthetic test

{len(df)} synthetic observations from {df['batch'].nunique()} storage batches (5 crops, real 2023-24 hourly
weather at Kolar / Nashik / Delhi, shed / open / cold room). Tested on {len(test_b)} batches never used for
training. **Synthetic data:** this checks that the method works and how much a gas sensor can add; real
accuracy needs storage trials with real produce.

## All crops
{table(overall)}

## Average error in days, by crop
{chr(10).join(crop_lines)}

Why ML with gas wins here: each batch has a hidden ripeness at harvest. Temperature and humidity cannot
reveal it; the gas sensor's rise over its own baseline can.
"""
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "shelflife_evaluation.md").write_text(md)
    return {"overall": overall, "by_crop": by_crop, "markdown": md}


def load(kind: str):
    f = ROOT / f"model_{kind}.txt"
    return lgb.Booster(model_file=str(f)) if f.exists() else None
