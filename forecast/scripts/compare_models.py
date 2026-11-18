"""Compare five model types for the 7-day modal-price forecast of ONE mandi.

    .venv/bin/python -m scripts.compare_models                      # tomato, Karnataka, Kolar
    .venv/bin/python -m scripts.compare_models onion Maharashtra Lasalgaon
    .venv/bin/python -m scripts.compare_models --summary            # 9 mandis -> model_comparison_summary.md

Models (all get the same six inputs, built from that mandi's own history only):
    CatBoost, LightGBM, XGBoost, Ridge   -> today's modal price, change vs 7 and 14 days ago,
                                           gap to the 7-day average, today's max-min spread, month
    SARIMA(1,1,1)(1,0,1,7)               -> the price series itself (missing days left missing)
Every model predicts log(price in 7 days / price today) and is turned back into rupees.

Three checks, none of which lets a model see data from after its training cut-off:
    1. Validation  - train on targets before 2024-03-01, score origins Mar-Aug 2024 -> pick the winner
    2. Test        - train on targets before the app's holdout start (2024-09-01), score Sep-Dec 2024
    3. Walk-forward- refit every month from Apr 2023; turn each forecast into hold-vs-sell-now advice
                     and measure what it cost (Rs/quintal) during sharp price moves
The app's current pooled LightGBM (app/model.py) and the two baselines are scored on the same rows.
Writes reports/model_comparison_<crop>_<market>.md
"""
from __future__ import annotations

import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from app import advice, data, model

warnings.filterwarnings("ignore")

H = 7
VAL_START, VAL_END = pd.Timestamp("2024-03-01"), pd.Timestamp("2024-09-01")
WF_START = model.FIRST_CUTOFF  # 2023-04-01, same as the app's backtest
FEATURES = ["lp", "chg7", "chg14", "dev_ma7", "spread", "month"]
SPIKE = 0.30
REPORTS = Path(__file__).resolve().parents[1] / "reports"


# ---------------------------------------------------------------- data
def build_frame(m: model.CropStateModel, market: str) -> tuple[pd.DataFrame, pd.Series]:
    """Origin rows for one market with the six features, target and both baselines."""
    fr = m.frame(H)
    fr = fr[fr["market"] == market].set_index("date").sort_index()
    panel = data.state_panel(m.commodity, m.state)
    obs = panel[market]                                   # NaN on days the mandi didn't report
    filled = obs.ffill(limit=model.FFILL_LIMIT)
    lp = np.log(filled)

    raw = data.load_raw(m.commodity)
    raw = raw[(raw["state"] == m.state) & (raw["market"] == market)]
    mm = raw.groupby("date")[["min_price", "max_price"]].median().reindex(panel.index)
    spread = ((mm["max_price"] - mm["min_price"]) / obs).ffill(limit=model.FFILL_LIMIT)

    f = pd.DataFrame(index=panel.index)
    f["lp"] = lp
    f["chg7"] = lp - lp.shift(7)
    f["chg14"] = lp - lp.shift(14)
    f["dev_ma7"] = lp - np.log(obs.rolling(7, min_periods=1).mean())
    f["spread"] = spread
    f["month"] = panel.index.month

    out = fr[["price", "naive", "seasonal_naive", "target_date", "actual", "y"]].join(f)
    return out.reset_index(), np.log(obs).asfreq("D")


# ---------------------------------------------------------------- models
def make_models():
    from catboost import CatBoostRegressor
    from lightgbm import LGBMRegressor
    from sklearn.base import clone
    from sklearn.compose import ColumnTransformer
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import RidgeCV
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler
    from xgboost import XGBRegressor

    num = [c for c in FEATURES if c != "month"]
    ridge = make_pipeline(
        ColumnTransformer([
            ("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), num),
            ("month", OneHotEncoder(handle_unknown="ignore"), ["month"]),
        ]),
        RidgeCV(alphas=np.logspace(-2, 3, 20)),
    )
    return {
        "CatBoost": lambda: CatBoostRegressor(iterations=300, learning_rate=0.03, depth=4,
                                              random_seed=0, verbose=0, thread_count=4),
        "LightGBM": lambda: LGBMRegressor(n_estimators=300, learning_rate=0.03, num_leaves=7,
                                          min_child_samples=20, subsample=0.8, subsample_freq=1,
                                          colsample_bytree=0.8, random_state=0, verbose=-1, n_jobs=4),
        "XGBoost": lambda: XGBRegressor(n_estimators=300, learning_rate=0.03, max_depth=3,
                                        min_child_weight=5, subsample=0.8, colsample_bytree=0.8,
                                        random_state=0, n_jobs=4),
        "Ridge": lambda: clone(ridge),
    }


def fit_predict_tabular(make, fr: pd.DataFrame, cutoff: pd.Timestamp, rows: pd.DataFrame) -> np.ndarray:
    tr = fr[(fr["target_date"] < cutoff) & fr["y"].notna()].dropna(subset=FEATURES)
    if len(tr) < 30:
        return np.full(len(rows), np.nan)
    mdl = make()
    mdl.fit(tr[FEATURES], tr["y"])
    return rows["price"].values * np.exp(mdl.predict(rows[FEATURES]))


def fit_predict_sarima(log_obs: pd.Series, cutoff: pd.Timestamp, rows: pd.DataFrame) -> np.ndarray:
    from statsmodels.tsa.statespace.sarimax import SARIMAX

    train = log_obs[log_obs.index < cutoff]
    train = train.loc[train.first_valid_index():]
    if train.notna().sum() < 60:
        return np.full(len(rows), np.nan)
    res = SARIMAX(train, order=(1, 1, 1), seasonal_order=(1, 0, 1, 7),
                  enforce_stationarity=False, enforce_invertibility=False).fit(disp=False, maxiter=200)
    preds = []
    for t in rows["date"]:
        hist = log_obs.loc[train.index[0]:t]          # only data up to the origin date
        fc = res.apply(hist).forecast(H)
        preds.append(float(np.exp(fc.iloc[-1])))
    return np.array(preds)


_POOLED: dict = {}


def pooled_catboost(m: model.CropStateModel, cutoff: pd.Timestamp):
    """CatBoost on the app's pooled frame: every usable mandi of the state, the app's feature set,
    median (MAE) objective like the app's p50. Settings fixed up front, not tuned on any window."""
    from catboost import CatBoostRegressor

    key = (m.commodity, m.state, cutoff)
    if key not in _POOLED:
        fr = m.frame(H)
        tr = fr[(fr["target_date"] < cutoff) & fr["y"].notna()]
        mdl = CatBoostRegressor(iterations=300, learning_rate=0.03, depth=4, l2_leaf_reg=10,
                                min_data_in_leaf=150, loss_function="MAE", random_seed=0,
                                verbose=0, thread_count=4)
        mdl.fit(tr[m.feature_cols], tr["y"])
        _POOLED[key] = mdl
    return _POOLED[key]


def predict_all(fr, log_obs, m, market, cutoff, rows) -> pd.DataFrame:
    out = rows[["date", "price", "naive", "seasonal_naive", "actual"]].copy()
    for name, make in make_models().items():
        out[name] = fit_predict_tabular(make, fr, cutoff, rows)
    out["SARIMA"] = fit_predict_sarima(log_obs, cutoff, rows)
    app_rows = m.frame(H)
    app_rows = app_rows[(app_rows["market"] == market) & app_rows["date"].isin(rows["date"])]
    app = m._predict_rows(app_rows, m.fit(H, max(cutoff, model.FIRST_CUTOFF)))
    out["App model (pooled LightGBM)"] = out["date"].map(app.set_index("date")["pred"])
    cb = pooled_catboost(m, max(cutoff, model.FIRST_CUTOFF))
    cb_pred = app_rows["price"].values * np.exp(cb.predict(app_rows[m.feature_cols]))
    out["CatBoost (pooled)"] = out["date"].map(pd.Series(cb_pred, index=app_rows["date"].values))
    return out


MODEL_COLS = ["CatBoost", "LightGBM", "XGBoost", "Ridge", "SARIMA", "App model (pooled LightGBM)",
              "CatBoost (pooled)"]
BASE_COLS = {"naive": "Baseline: today's price", "seasonal_naive": "Baseline: same week last year"}


def wape_table(p: pd.DataFrame) -> pd.DataFrame:
    p = p.dropna(subset=["actual", "naive", "seasonal_naive", *MODEL_COLS])
    rows = [(c, model.wape(p["actual"], p[c])) for c in MODEL_COLS]
    rows += [(BASE_COLS[c], model.wape(p["actual"], p[c])) for c in BASE_COLS]
    t = pd.DataFrame(rows, columns=["model", "wape"]).sort_values("wape").reset_index(drop=True)
    t.attrs["n"] = len(p)
    return t


# ---------------------------------------------------------------- advice cost
def advice_cost(p: pd.DataFrame, c: advice.Costs) -> pd.DataFrame:
    """Hold 7 days vs sell now, decided from each forecast. Regret = Rs/q lost vs the better choice."""
    p = p.dropna(subset=["actual", *MODEL_COLS]).copy()  # same days for every model
    hold_real = advice.hold_value(p["actual"], H, c)
    best = np.maximum(p["price"], hold_real)
    p["move"] = p["actual"] / p["price"] - 1
    flag = p["move"].abs() > SPIKE
    p["spike"] = flag
    res = []
    for col in MODEL_COLS + ["never_hold"]:
        if col == "never_hold":
            hold = pd.Series(False, index=p.index)
            name = "Never hold (always sell today)"
        else:
            hold = advice.hold_value(p[col], H, c) > p["price"] * (1 + c.min_gain)
            name = col
        got = np.where(hold, hold_real, p["price"])
        regret = best - got
        right = hold == (hold_real > p["price"])
        res.append({
            "model": name,
            "avg_regret_all": regret.mean(),
            "right_pct_all": right.mean(),
            "avg_regret_spike": regret[flag].mean() if flag.any() else np.nan,
            "right_pct_spike": right[flag].mean() if flag.any() else np.nan,
            "held_days_spike": int(hold[flag].sum()),
        })
    t = pd.DataFrame(res).sort_values("avg_regret_spike").reset_index(drop=True)
    t.attrs.update(days=len(p), spike_days=int(flag.sum()),
                   up_days=int((p["move"] > SPIKE).sum()), down_days=int((p["move"] < -SPIKE).sum()))
    return t


# ---------------------------------------------------------------- main
def main(crop="tomato", state="Karnataka", market="Kolar"):
    t0 = time.time()
    m = model.CropStateModel(crop, state, blend=False)
    market = data.resolve_market(crop, market, state)["market"]
    fr, log_obs = build_frame(m, market)
    scored = fr[fr["actual"].notna()]
    test_start = m.holdout_start

    print(f"{crop} / {market}, {state}: {fr['date'].min().date()} .. {fr['date'].max().date()}")
    val = predict_all(fr, log_obs, m, market, VAL_START,
                      scored[(scored["date"] >= VAL_START) & (scored["date"] < VAL_END)])
    test = predict_all(fr, log_obs, m, market, test_start, scored[scored["date"] >= test_start])

    wf_parts = []
    for month, rows in scored[scored["date"] >= WF_START].groupby(scored["date"].dt.to_period("M")):
        wf_parts.append(predict_all(fr, log_obs, m, market, month.to_timestamp(), rows))
        print(f"  walk-forward {month} done", end="\r")
    wf = pd.concat(wf_parts, ignore_index=True)

    vt, tt, wt = wape_table(val), wape_table(test), wape_table(wf)
    cost = advice_cost(wf, advice.costs_for(crop))
    winner = vt[vt["model"].isin(MODEL_COLS)].iloc[0]["model"]

    def fmt(t, n):
        lines = [f"| Rank | Model | WAPE |", "|---|---|---|"]
        lines += [f"| {i + 1} | {'**' + r.model + '**' if r.model == winner else r.model} | {r.wape:.1%} |"
                  for i, r in t.iterrows()]
        return f"{n} forecasts\n\n" + "\n".join(lines)

    ct = ["| Model | Avg loss on spike days (Rs/q) | Right on spike days | Avg loss all days (Rs/q) | Right all days |",
          "|---|---|---|---|---|"]
    ct += [f"| {r.model} | {r.avg_regret_spike:.0f} | {r.right_pct_spike:.0%} | {r.avg_regret_all:.0f} | {r.right_pct_all:.0%} |"
           for r in cost.itertuples()]
    md = f"""# 7-day price model comparison: {crop}, {market} ({state})

Lower WAPE is better (average miss as a share of the actual price). All rows in a table are scored on the
same dates. Five candidate models use only this mandi's history and the same six inputs
({", ".join(FEATURES)}). The app model (LightGBM, what the API uses today) and "CatBoost (pooled)" are
trained on every usable mandi of the state with the app's feature set.

## 1. Validation (choose the model): origins {VAL_START.date()} .. {(VAL_END - pd.Timedelta(days=1)).date()}, trained on targets before {VAL_START.date()}

{fmt(vt, vt.attrs['n'])}

**Winner on validation: {winner}.**

## 2. Held-out test: origins from {test_start.date()}, trained on targets before {test_start.date()}

{fmt(tt, tt.attrs['n'])}

## 3. Walk-forward (refit monthly) from {WF_START.date()}

{fmt(wt, wt.attrs['n'])}

## 4. What the hold-or-sell advice would have cost

Each forecast becomes "hold 7 days" if, after {advice.costs_for(crop).loss_per_day:.1%}/day spoilage, it beats today's price by
>{advice.costs_for(crop).min_gain:.0%}; otherwise "sell now". Loss = Rs/quintal given up versus the better of the two in hindsight.
Spike days = the price moved more than {SPIKE:.0%} in the following 7 days
({cost.attrs['spike_days']} of {cost.attrs['days']} days: {cost.attrs['up_days']} up, {cost.attrs['down_days']} down).

{chr(10).join(ct)}
"""
    REPORTS.mkdir(exist_ok=True)
    path = REPORTS / f"model_comparison_{crop}_{market.lower().replace(' ', '_')}.md"
    path.write_text(md)
    print(" " * 40)
    print(md)
    print(f"Wrote {path}  ({time.time() - t0:.0f} s)")
    return {"val": vt, "test": tt, "wf": wt, "cost": cost, "winner": winner}


SUMMARY_RUNS = [
    ("tomato", "Karnataka", "Kolar"), ("tomato", "Karnataka", "Ramanagara"), ("tomato", "Karnataka", "Chintamani"),
    ("tomato", "Maharashtra", "Pune(Pimpri)"), ("tomato", "Maharashtra", "Kamthi"),
    ("onion", "Maharashtra", "Pune(Manjri)"), ("onion", "Maharashtra", "Pune(Pimpri)"),
    ("potato", "Uttar Pradesh", "Puwaha"), ("potato", "Uttar Pradesh", "Sambhal"),
]
SHORT = {"App model (pooled LightGBM)": "App", "CatBoost (pooled)": "CatBoost pooled", "Baseline: today's price": "Today's price",
         "Baseline: same week last year": "Same week last yr", "Never hold (always sell today)": "Never hold"}


def md_table(rows: dict, cols: list, fmt) -> str:
    head = "| Mandi | " + " | ".join(SHORT.get(c, c) for c in cols) + " |"
    sep = "|---" * (len(cols) + 1) + "|"
    body = ["| " + name + " | " + " | ".join(fmt(vals.get(c)) for c in cols) + " |" for name, vals in rows.items()]
    mean = {c: np.nanmean([v.get(c, np.nan) for v in rows.values()]) for c in cols}
    body.append("| **Average** | " + " | ".join(f"**{fmt(mean[c])}**" for c in cols) + " |")
    return "\n".join([head, sep, *body])


def summary():
    import contextlib
    import io

    test, wf, spike, winners = {}, {}, {}, {}
    for crop, state, market in SUMMARY_RUNS:
        with contextlib.redirect_stdout(io.StringIO()):
            r = main(crop, state, market)
        name = f"{crop} / {market}"
        test[name] = r["test"].set_index("model")["wape"].to_dict()
        wf[name] = r["wf"].set_index("model")["wape"].to_dict()
        spike[name] = r["cost"].set_index("model")["avg_regret_spike"].to_dict()
        winners[name] = r["winner"]
        print(f"done {name}: validation winner {r['winner']}")

    names = MODEL_COLS + list(BASE_COLS.values())
    pct = lambda v: "-" if v is None or pd.isna(v) else f"{v:.1%}"
    rs = lambda v: "-" if v is None or pd.isna(v) else f"{v:.0f}"
    beats = {c: sum(test[k][c] < test[k][BASE_COLS["naive"]] for k in test) for c in MODEL_COLS}
    wf_beats = {c: sum(wf[k][c] < wf[k][BASE_COLS["naive"]] for k in wf) for c in MODEL_COLS}
    md = f"""# Model comparison summary: 7-day modal price, {len(SUMMARY_RUNS)} mandis

Produced by `scripts/compare_models.py --summary` (one detailed report per mandi in this folder).
The first five models use only the mandi's own history and the same six inputs. "App" (LightGBM, what the
API uses today) and "CatBoost pooled" are trained on every usable mandi of the state with the app's features.

Validation winners (Mar-Aug 2024): {", ".join(f"{k}: {v}" for k, v in winners.items())}.

## Held-out test WAPE, Sep-Dec 2024 (lower is better)

{md_table(test, names, pct)}

Mandis where the model beats "today's price": {", ".join(f"{SHORT.get(c, c)} {n}/{len(test)}" for c, n in beats.items())}

## Walk-forward WAPE, monthly refits, 2024 origins

{md_table(wf, names, pct)}

Mandis where the model beats "today's price": {", ".join(f"{SHORT.get(c, c)} {n}/{len(wf)}" for c, n in wf_beats.items())}

## Average loss on spike days, Rs/quintal (hold-vs-sell advice, walk-forward from Apr 2023)

{md_table(spike, MODEL_COLS + ["Never hold (always sell today)"], rs)}
"""
    path = REPORTS / "model_comparison_summary.md"
    path.write_text(md)
    print(md)
    print(f"Wrote {path}")


if __name__ == "__main__":
    if sys.argv[1:] == ["--summary"]:
        summary()
    else:
        main(*sys.argv[1:])
