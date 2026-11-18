"""Bridge to the standalone shelf-life model (../../shelflife) for /district_plan?shelf_life=true.

For a district and an advice date: storage conditions since harvest and for the 16 days after come from
Open-Meteo at the district centre (archive for past dates, live forecast near today), adjusted to the
storage type. Returns the remaining shelf life and the spoilage rate to charge while holding:

    loss_per_day = crop default loss_per_day x (expected spoilage rate over the next 7 days /
                                                 rate at the crop's reference conditions)
"""
from __future__ import annotations

import sys
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

_SHELF = Path(__file__).resolve().parents[2] / "shelflife"
if str(_SHELF) not in sys.path:
    sys.path.insert(0, str(_SHELF))

from shelflife import crops as sl_crops  # noqa: E402
from shelflife import kinetics, weather  # noqa: E402

ARCHIVE_LAG_DAYS = 6   # the archive trails today by a few days; nearer dates use the forecast API
STORAGE_TYPES = ("shed", "open", "cold_room")


@lru_cache(maxsize=256)
def _weather(lat: float, lon: float, start: date, end: date) -> pd.DataFrame:
    today = date.today()
    if end < today - timedelta(days=ARCHIVE_LAG_DAYS):
        return weather.archive(lat, lon, start, end)
    w = weather.hourly(lat, lon, past_days=(today - start).days + 1)
    return w[(w["ts"].dt.date >= start) & (w["ts"].dt.date <= end)]


def estimate(commodity: str, lat: float, lon: float, harvested: pd.Timestamp, as_of: pd.Timestamp,
             storage: str, base_loss_per_day: float) -> dict:
    c = sl_crops.get(commodity)
    now = as_of + pd.Timedelta(hours=12)              # advice given around noon of the advice date
    harvested = min(harvested, as_of) + pd.Timedelta(hours=8)
    w = _weather(round(lat, 2), round(lon, 2), harvested.date(), (as_of + pd.Timedelta(days=16)).date())
    w = weather.as_storage(w, storage)
    hist = w[(w["ts"] >= harvested) & (w["ts"] <= now)].assign(gas=np.nan, source="weather")
    fut = w[w["ts"] > now][["ts", "temp", "hum"]].reset_index(drop=True)
    if fut.empty:
        raise KeyError("no weather after the advice date")
    est = kinetics.estimate(c, hist, fut, harvested, now)
    week = fut.iloc[:168]
    ref_rate = 1.0 / (c.shelf_ref_days * 24)
    factor = float(np.mean(kinetics.rate_per_hour(c, week["temp"], week["hum"])) / ref_rate)
    d = est.as_dict()
    d.update({
        "storage": storage, "location": {"lat": round(lat, 2), "lon": round(lon, 2)},
        "spoilage_factor": round(factor, 2),
        "loss_per_day": round(base_loss_per_day * factor, 4),
        "base_loss_per_day": base_loss_per_day,
        "weather_source": "archive" if as_of.date() < date.today() - timedelta(days=ARCHIVE_LAG_DAYS) else "forecast",
    })
    return d
