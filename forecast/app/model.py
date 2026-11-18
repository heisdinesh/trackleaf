"""Feature engineering, baselines and LightGBM quantile models.

The model predicts the log-change of the modal price from the origin date t to t+h.
One global model is pooled over every usable market of the crop in the state; it is
evaluated per market. Every prediction for a date uses a model trained only on rows
whose target date is before the start of that date's month, so no future data leaks
into backtests.
"""
from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import lightgbm as lgb
import numpy as np
import pandas as pd

from . import data

HORIZONS = (7, 30)
QUANTILES = (0.1, 0.5, 0.9)
HOLDOUT_MONTHS = 4
# Conformal widening of p10..p90 is implemented but OFF: on the validation months (Mar-Aug 2024, 16
# crop x state pairs) the raw ranges already covered 80% at 7d and 71% at 30d, while calibration gave
# 84% and 85% and moved the average pair further from 80%. Re-check with evaluate_features.py
# whenever the data changes.
CALIBRATED_RANGES = False

# Blend with the baselines, per crop x horizon (scripts/evaluate_blend.py, chosen on Mar-Aug 2024):
#   log f = log today + a * (log model - log today) + b * (log same-week-last-year - log today)
# p10/p90 move with p50. Missing file or crop -> plain model (a=1, b=0).
_BLEND_FILE = Path(__file__).with_name("blend_weights.json")
BLEND_WEIGHTS: Dict[str, dict] = (json.loads(_BLEND_FILE.read_text())["weights"]
                                  if _BLEND_FILE.exists() else {})


def blend_weights(commodity: str, h: int) -> Tuple[float, float]:
    w = BLEND_WEIGHTS.get(f"{commodity}|{h}", {"a": 1.0, "b": 0.0})
    return w["a"], w["b"]


def apply_blend(p: pd.DataFrame, a: float, b: float) -> pd.DataFrame:
    if a == 1.0 and b == 0.0:
        return p
    p = p.copy()
    ln = np.log(p["naive"].astype(float))
    gap_sn = (np.log(p["seasonal_naive"].astype(float)) - ln).fillna(0.0)
    shift = ln + a * (np.log(p["p50"]) - ln) + b * gap_sn - np.log(p["p50"])
    for c in ("p10", "p50", "p90"):
        p[c] = p[c] * np.exp(shift)
    p["pred"] = p["p50"]
    return p
CALIB_MONTHS = 6       # conformal calibration window for the p10-p90 range
CALIB_COVERAGE = 0.8   # p10..p90 should contain this share of actual prices
CALIB_MIN_ROWS = 50  # the most recent 4 whole months of data are held out for testing
FIRST_CUTOFF = pd.Timestamp("2023-04-01")
FFILL_LIMIT = 7

# Computed but deliberately NOT fed to the model. Chosen on a validation window
# (Mar-Aug 2024, before the holdout): with only ~1.5 years of history, seasonal,
# price-level and weather features memorise the July-2023 tomato crisis and make
# forecasts worse than "tomorrow equals today". See README for the comparison.
EXCLUDED_FEATURES = {"lp", "doy_sin", "doy_cos", "month", "yoy", "ly_change"}

# Optional input groups. A group is fed to the model only if listed in the model's `groups`;
# ACTIVE_GROUPS is what the API uses, chosen on the validation window by scripts/evaluate_features.py.
ARRIVAL_SIGNALS = ("dev7", "chg7", "yoy")
FEATURE_GROUPS = {
    "weather": ["rain_7", "rain_30", "tmax_7", "tmin_7"],
    "arrivals": [f"st_arr_{k}" for k in ARRIVAL_SIGNALS] + [f"mk_arr_{k}" for k in ARRIVAL_SIGNALS],
    "national": ["nat_r7", "nat_r14", "nat_r28", "nat_gap7"],
}
ACTIVE_GROUPS: Tuple[str, ...] = ()

LGB_PARAMS = dict(
    n_estimators=150, learning_rate=0.03, num_leaves=7, min_child_samples=150,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0, verbose=-1, n_jobs=4,
)


def wape(actual, pred) -> float:
    actual, pred = np.asarray(actual, float), np.asarray(pred, float)
    return float(np.abs(actual - pred).sum() / np.abs(actual).sum())


def _base_features(commodity: str, state: str) -> pd.DataFrame:
    """Horizon-independent features for every (date, market) in the state panel."""
    panel = data.state_panel(commodity, state)
    filled = panel.ffill(limit=FFILL_LIMIT)
    lp_all = np.log(filled)
    dist = data.district_of(commodity, state)
    state_r7 = lp_all.diff(7).median(axis=1)
    state_level = lp_all.median(axis=1)
    w = data.weather(state)
    st_arr = data.state_arrivals(commodity, state)
    st_sig = data.arrival_signals(st_arr, "st_arr") if st_arr is not None else None
    mk_arr = data.market_arrivals(commodity, state)
    nat = data.national_signals(commodity)

    frames = []
    for m in panel.columns:
        obs = panel[m]
        lp = lp_all[m]
        f = pd.DataFrame(index=panel.index)
        f["market"] = m
        f["obs"] = obs
        f["price"] = filled[m]
        f["lp"] = lp
        for k in (1, 3, 7, 14, 28):
            f[f"r{k}"] = lp - lp.shift(k)
        for k in (7, 30):
            f[f"dev_ma{k}"] = lp - lp.rolling(k, min_periods=3).mean()
        f["vol7"] = lp.diff().rolling(7, min_periods=3).std()
        f["vol30"] = lp.diff().rolling(30, min_periods=7).std()
        f["range30"] = lp.rolling(30, min_periods=7).max() - lp.rolling(30, min_periods=7).min()
        last_seen = obs.notna().cumsum()
        f["stale_days"] = last_seen.groupby(last_seen).cumcount()
        f["yoy"] = lp - lp.shift(364)
        peers = [p for p in panel.columns if p != m and dist.get(p) == dist.get(m)]
        f["district_spread"] = (lp_all[peers].sub(lp, axis=0).median(axis=1) if peers else np.nan)
        f["state_spread"] = state_level - lp
        f["state_r7"] = state_r7
        doy = panel.index.dayofyear
        f["doy_sin"] = np.sin(2 * np.pi * doy / 365.25)
        f["doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
        f["month"] = panel.index.month
        if w is not None:
            f = f.join(w, how="left")
        if st_sig is not None:
            f = f.join(st_sig, how="left")
        f = f.join(nat, how="left")
        f["nat_gap7"] = f["nat_r7"] - f["r7"]  # this mandi lagging/leading the all-India move
        if mk_arr is not None and m in mk_arr.columns:
            f = f.join(data.arrival_signals(mk_arr[m], "mk_arr"), how="left")
        for col in sum(FEATURE_GROUPS.values(), []):
            if col not in f.columns:
                f[col] = np.nan
        frames.append(f)
    out = pd.concat(frames)
    out.index.name = "date"
    return out.reset_index()


class CropStateModel:
    """All markets of one crop in one state."""

    def __init__(self, commodity: str, state: str, groups: Tuple[str, ...] = ACTIVE_GROUPS,
                 blend: bool = True):
        self.commodity = commodity.lower()
        self.state = state
        self.groups = tuple(groups)
        self.blend = blend  # False = raw model output (used when evaluating models themselves)
        self.base = _base_features(self.commodity, state)
        self.data_end = self.base["date"].max()
        # Start of the month HOLDOUT_MONTHS-1 months before the last data month:
        # data ending 2024-12-31 -> holdout starts 2024-09-01.
        self.holdout_start = (self.data_end.to_period("M") - (HOLDOUT_MONTHS - 1)).to_timestamp()
        self._frames: Dict[int, pd.DataFrame] = {}
        self._models: Dict[Tuple[int, pd.Timestamp], List[lgb.LGBMRegressor]] = {}
        self._calib: Dict[Tuple[int, pd.Timestamp], float] = {}
        self._lock = threading.Lock()

    # ---------- per-horizon frame ----------
    def frame(self, h: int) -> pd.DataFrame:
        if h in self._frames:
            return self._frames[h]
        parts = []
        for m, g in self.base.groupby("market", sort=False):
            g = g.set_index("date").copy()
            obs = g["obs"]
            # "Same week last year": mean of observed prices in the 7 days around t+h-364.
            sw = obs.rolling(7, center=True, min_periods=1).mean()
            g["seasonal_naive"] = sw.shift(364 - h)
            g["ly_change"] = np.log(sw.shift(364 - h)) - np.log(sw.shift(364))
            g["naive"] = g["price"]  # "tomorrow equals today" -> last known price
            g["target_date"] = g.index + pd.Timedelta(days=h)
            g["actual"] = obs.shift(-h)
            g["y"] = np.log(g["actual"]) - g["lp"]
            parts.append(g.reset_index())
        fr = pd.concat(parts, ignore_index=True)
        fr = fr[fr["price"].notna()]
        self._frames[h] = fr
        return fr

    @property
    def feature_cols(self) -> List[str]:
        drop = {"date", "market", "obs", "price", "naive", "seasonal_naive", "target_date", "actual", "y"}
        drop |= EXCLUDED_FEATURES
        for g, cols in FEATURE_GROUPS.items():
            if g not in self.groups:
                drop |= set(cols)
        return [c for c in self.frame(HORIZONS[0]).columns if c not in drop]

    # ---------- training ----------
    def cutoff_for(self, as_of: pd.Timestamp) -> pd.Timestamp:
        """Model used for an origin date: trained on targets before the start of that month."""
        c = pd.Timestamp(as_of.year, as_of.month, 1)
        return max(c, FIRST_CUTOFF)

    def fit(self, h: int, cutoff: pd.Timestamp) -> List[lgb.LGBMRegressor]:
        key = (h, cutoff)
        with self._lock:
            if key in self._models:
                return self._models[key]
            fr = self.frame(h)
            tr = fr[(fr["target_date"] < cutoff) & fr["y"].notna()]
            X, y = tr[self.feature_cols], tr["y"]
            models = []
            for q in QUANTILES:
                mdl = lgb.LGBMRegressor(objective="quantile", alpha=q, **LGB_PARAMS)
                mdl.fit(X, y)
                models.append(mdl)
            self._models[key] = models
            return models

    def _predict_rows(self, rows: pd.DataFrame, models, widen: float = 0.0) -> pd.DataFrame:
        """`widen` (log units, from calibration()) moves p10 down and p90 up; p50 is unchanged."""
        X = rows[self.feature_cols]
        logq = np.sort(np.column_stack([m.predict(X) for m in models]), axis=1)
        logq[:, 0] -= widen
        logq[:, -1] += widen
        logq = np.sort(logq, axis=1)
        out = rows[["date", "market", "price", "naive", "seasonal_naive", "target_date", "actual"]].copy()
        for i, q in enumerate(QUANTILES):
            out[f"p{int(q * 100)}"] = rows["price"].values * np.exp(logq[:, i])
        out["pred"] = out["p50"]
        return out

    def calibration(self, h: int, cutoff: pd.Timestamp) -> float:
        """Split-conformal widening for models trained at `cutoff`. Uses out-of-sample forecasts
        from the CALIB_MONTHS before the cutoff whose outcome was known by the cutoff (each made by
        the model of its own month), and returns the log-margin that makes p10..p90 cover
        CALIB_COVERAGE of them. Negative means the raw range was too wide. 0 if too little data."""
        key = (h, cutoff)
        if key in self._calib:
            return self._calib[key]
        fr = self.frame(h)
        start = max(cutoff - pd.DateOffset(months=CALIB_MONTHS), FIRST_CUTOFF)
        rows = fr[(fr["date"] >= start) & (fr["target_date"] < cutoff) & fr["actual"].notna()]
        parts = [self._predict_rows(g, self.fit(h, max(p.to_timestamp(), FIRST_CUTOFF)))
                 for p, g in rows.groupby(rows["date"].dt.to_period("M"))]
        q = 0.0
        if parts:
            p = pd.concat(parts)
            if len(p) >= CALIB_MIN_ROWS:
                la = np.log(p["actual"])
                score = np.maximum(np.log(p["p10"]) - la, la - np.log(p["p90"]))
                level = min(1.0, np.ceil(CALIB_COVERAGE * (len(p) + 1)) / len(p))
                q = float(np.quantile(score, level))
        self._calib[key] = q
        return q

    # ---------- inference ----------
    def predict(self, market: str, as_of: pd.Timestamp, h: int) -> dict:
        fr = self.frame(h)
        rows = fr[(fr["market"] == market) & (fr["date"] <= as_of)]
        if rows.empty:
            raise KeyError(f"No price history for {market} on or before {as_of.date()}")
        row = rows.iloc[[-1]]
        if (as_of - row["date"].iloc[0]).days > FFILL_LIMIT:
            raise KeyError(f"{market} has not reported a price in the {FFILL_LIMIT} days before {as_of.date()}")
        cutoff = self.cutoff_for(as_of)
        widen = self.calibration(h, cutoff) if CALIBRATED_RANGES else 0.0
        pr = self._predict_rows(row, self.fit(h, cutoff), widen)
        if self.blend:
            pr = apply_blend(pr, *blend_weights(self.commodity, h))
        pr = pr.iloc[0]
        return {
            "horizon_days": h,
            "target_date": str((as_of + pd.Timedelta(days=h)).date()),
            "forecast": round(float(pr["p50"]), 1),
            "range_p10_p90": [round(float(pr["p10"]), 1), round(float(pr["p90"]), 1)],
            "baseline_naive": round(float(pr["naive"]), 1),
            "baseline_same_week_last_year": (None if pd.isna(pr["seasonal_naive"])
                                             else round(float(pr["seasonal_naive"]), 1)),
            "actual": None if pd.isna(pr["actual"]) else round(float(pr["actual"]), 1),
            "model_trained_on_targets_before": str(cutoff.date()),
        }

    # ---------- evaluation ----------
    def holdout_predictions(self, h: int, market: Optional[str] = None,
                            calibrated: bool = CALIBRATED_RANGES) -> pd.DataFrame:
        """Single frozen model trained on targets before holdout_start, scored on origins
        from holdout_start whose target date is still inside the data."""
        fr = self.frame(h)
        te = fr[(fr["date"] >= self.holdout_start) & fr["actual"].notna()]
        if market:
            te = te[te["market"] == market]
        widen = self.calibration(h, self.holdout_start) if calibrated else 0.0
        out = self._predict_rows(te, self.fit(h, self.holdout_start), widen)
        return apply_blend(out, *blend_weights(self.commodity, h)) if self.blend else out

    def walk_forward(self, h: int, market: Optional[str] = None,
                     start: pd.Timestamp = FIRST_CUTOFF,
                     calibrated: bool = CALIBRATED_RANGES) -> pd.DataFrame:
        """Monthly re-fit backtest: origins in month M use a model trained on targets before M."""
        fr = self.frame(h)
        fr = fr[fr["date"] >= start]
        if market:
            fr = fr[fr["market"] == market]
        outs = []
        for cutoff, rows in fr.groupby(fr["date"].dt.to_period("M")):
            c = max(cutoff.to_timestamp(), FIRST_CUTOFF)
            widen = self.calibration(h, c) if calibrated else 0.0
            outs.append(self._predict_rows(rows, self.fit(h, c), widen))
        out = pd.concat(outs, ignore_index=True)
        return apply_blend(out, *blend_weights(self.commodity, h)) if self.blend else out


def score(pred: pd.DataFrame) -> dict:
    """WAPE for model and both baselines on rows where all three are available."""
    p = pred.dropna(subset=["actual", "pred", "naive", "seasonal_naive"])
    if p.empty:
        return {"n": 0}
    inside = ((p["actual"] >= p["p10"]) & (p["actual"] <= p["p90"])).mean()
    res = {
        "n": int(len(p)),
        "wape_model": round(wape(p["actual"], p["pred"]), 4),
        "wape_naive_today": round(wape(p["actual"], p["naive"]), 4),
        "wape_same_week_last_year": round(wape(p["actual"], p["seasonal_naive"]), 4),
        "p10_p90_coverage": round(float(inside), 3),
    }
    res["beats_naive"] = res["wape_model"] < res["wape_naive_today"]
    res["beats_same_week_last_year"] = res["wape_model"] < res["wape_same_week_last_year"]
    return res


_REGISTRY: Dict[Tuple[str, str], CropStateModel] = {}
_REG_LOCK = threading.Lock()


def get_model(commodity: str, state: str) -> CropStateModel:
    key = (commodity.lower(), state)
    with _REG_LOCK:
        if key not in _REGISTRY:
            _REGISTRY[key] = CropStateModel(*key)
        return _REGISTRY[key]
