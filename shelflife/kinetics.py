"""Remaining shelf life from storage history since harvest + expected conditions ahead.

Quality starts at 1 at harvest and is used up hour by hour at a rate that depends on conditions:

    rate/hour = 1 / (shelf_ref_days * 24)
              * q10 ** ((T - t_ref) / 10)                          temperature
              * (1 + chill_rate * max(chill_t - T, 0))             chilling injury (tropical crops)
              * (1 + dry_rate * below_band/10 + wet_rate * above_band/10)   humidity outside the good band
              * (1 + gas_rate * gas_rise)                          ripening/rot gas, if a sensor is present

Produce is sellable while quality > 0. Remaining days = hours until the quality left is used up under
the expected future conditions (weather forecast or latest sensor readings), / 24.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd

from .crops import Crop

MAX_DAYS = 365
LOW_HIGH = (0.8, 1.2)  # range: shelf_ref and q10 uncertainty (shelf x0.8 / x1.2)


def rate_per_hour(c: Crop, temp, hum, gas_rise=0.0, shelf_scale: float = 1.0, q10: Optional[float] = None):
    temp = np.asarray(temp, float)
    hum = np.asarray(hum, float)
    gas_rise = np.clip(np.nan_to_num(np.asarray(gas_rise, float)), 0, None)
    q = c.q10 if q10 is None else q10
    base = 1.0 / (c.shelf_ref_days * shelf_scale * 24)
    f_t = q ** ((temp - c.t_ref) / 10)
    f_chill = 1 + c.chill_rate * np.clip(c.chill_t - temp, 0, None)
    f_rh = 1 + c.dry_rate * np.clip(c.rh_low - hum, 0, None) / 10 + c.wet_rate * np.clip(hum - c.rh_high, 0, None) / 10
    f_gas = 1 + c.gas_rate * gas_rise
    return base * f_t * f_chill * f_rh * f_gas


def gas_rise(gas: pd.Series) -> pd.Series:
    """Relative rise of the gas sensor over its own baseline: the 10th percentile of the first 24 h of
    readings after storage started (MQ-135 is not calibrated, so only the change is meaningful),
    smoothed over 6 h. NaN where there is no gas reading."""
    g = gas.dropna()
    if len(g) < 3:
        return pd.Series(np.nan, index=gas.index)
    base = g[g.index <= g.index[0] + pd.Timedelta(hours=24)].quantile(0.1)
    if base <= 0:
        return pd.Series(np.nan, index=gas.index)
    smooth = gas.rolling("6h", min_periods=1).median()
    return (smooth / base - 1).where(gas.notna())


def _hourly(df: pd.DataFrame) -> pd.DataFrame:
    """Hourly mean of readings; temp/hum gaps up to 12 h are interpolated."""
    h = df.set_index("ts")[["temp", "hum", "gas"]].sort_index().resample("1h").mean()
    h[["temp", "hum"]] = h[["temp", "hum"]].interpolate(limit=12, limit_area="inside")
    return h


@dataclass
class Estimate:
    crop: str
    hours_since_harvest: float
    quality_left: float           # 0..1
    remaining_days: float
    remaining_low: float
    remaining_high: float
    can_hold_7_days: bool
    past: dict                    # conditions since harvest
    ahead: dict                   # conditions assumed ahead
    gas_rise_now: Optional[float]

    def as_dict(self) -> dict:
        return {k: (round(v, 2) if isinstance(v, float) else v) for k, v in self.__dict__.items()}


def _project(c, used, future, rise_now, shelf_scale, q10) -> float:
    """Days until the quality left (1 - used) is consumed under `future` conditions."""
    left = 1 - used
    if left <= 0:
        return 0.0
    r = rate_per_hour(c, future["temp"], future["hum"], rise_now or 0.0, shelf_scale, q10)
    cum = np.cumsum(r)
    if cum[-1] >= left:
        return float(np.searchsorted(cum, left) + 1) / 24
    # Beyond the forecast: repeat the average rate of its last 72 hours.
    tail = float(np.mean(r[-72:])) if len(r) else float(rate_per_hour(c, c.t_ref, c.rh_low))
    return min(MAX_DAYS, (len(r) + (left - cum[-1]) / tail) / 24)


def estimate(c: Crop, history: pd.DataFrame, future: pd.DataFrame, harvested: pd.Timestamp,
             now: pd.Timestamp) -> Estimate:
    """history: readings since harvest (ts, temp, hum, gas[, source]); future: hourly ts, temp, hum ahead."""
    h = _hourly(history[(history["ts"] >= harvested) & (history["ts"] <= now)])
    h = h.dropna(subset=["temp", "hum"])
    rise = gas_rise(h["gas"]) if "gas" in h else pd.Series(dtype=float)
    rise_now = None if rise.dropna().empty else float(rise.dropna().iloc[-1])
    fut = future[future["ts"] > now].sort_values("ts")

    def run(shelf_scale, q10=None):
        used = float(np.sum(rate_per_hour(c, h["temp"], h["hum"], rise.reindex(h.index).fillna(0),
                                           shelf_scale, q10)))
        # hours since harvest with no data at all are charged at the reference rate
        hours = (now - harvested) / pd.Timedelta(hours=1)
        missing = max(hours - len(h), 0)
        used += missing / (c.shelf_ref_days * shelf_scale * 24)
        return used, _project(c, used, fut, rise_now, shelf_scale, q10)

    used, mid = run(1.0)
    _, low = run(LOW_HIGH[0], c.q10 * 1.2)
    _, high = run(LOW_HIGH[1], c.q10 * 0.85)
    nxt = fut[fut["ts"] <= now + pd.Timedelta(days=7)]
    return Estimate(
        crop=c.name,
        hours_since_harvest=float((now - harvested) / pd.Timedelta(hours=1)),
        quality_left=float(max(1 - used, 0)),
        remaining_days=float(mid), remaining_low=float(low), remaining_high=float(high),
        can_hold_7_days=bool(low >= 7),
        past={"hours_with_data": int(len(h)),
              "temp_mean": None if h.empty else round(float(h["temp"].mean()), 1),
              "temp_max": None if h.empty else round(float(h["temp"].max()), 1),
              "hum_mean": None if h.empty else round(float(h["hum"].mean()), 1),
              "sources": history["source"].value_counts().to_dict() if "source" in history else {}},
        ahead={"hours": int(len(fut)),
               "temp_mean_7d": None if nxt.empty else round(float(nxt["temp"].mean()), 1),
               "hum_mean_7d": None if nxt.empty else round(float(nxt["hum"].mean()), 1)},
        gas_rise_now=rise_now,
    )
