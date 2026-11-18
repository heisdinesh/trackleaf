"""Hourly temperature and humidity at a location from Open-Meteo (free, no key, open-meteo.com).

The location is rounded to 2 decimals (~1 km) before it is sent. Storage type adjusts outdoor
weather to what the produce feels (assumed offsets, not measured):
    shed      : ambient, humidity +5 points (shade)            <- default
    open      : +3 °C (sun on heaps), humidity -5 points
    cold_room : fixed 12 °C and 90 % RH
"""
from __future__ import annotations

from datetime import date

import pandas as pd
import requests

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
STORAGE = {"shed": (0.0, 5.0), "open": (3.0, -5.0)}


def _frame(js: dict) -> pd.DataFrame:
    h = js["hourly"]
    return pd.DataFrame({"ts": pd.to_datetime(h["time"]), "temp": h["temperature_2m"],
                         "hum": h["relative_humidity_2m"]}).dropna()


def hourly(lat: float, lon: float, past_days: int, forecast_days: int = 16) -> pd.DataFrame:
    """Past `past_days` (max 92) and next `forecast_days` (max 16), local time (Asia/Kolkata)."""
    r = requests.get(FORECAST_URL, params={
        "latitude": round(lat, 2), "longitude": round(lon, 2),
        "hourly": "temperature_2m,relative_humidity_2m",
        "past_days": min(max(past_days, 0), 92), "forecast_days": min(forecast_days, 16),
        "timezone": "Asia/Kolkata"}, timeout=30)
    r.raise_for_status()
    return _frame(r.json())


def archive(lat: float, lon: float, start: date, end: date) -> pd.DataFrame:
    r = requests.get(ARCHIVE_URL, params={
        "latitude": round(lat, 2), "longitude": round(lon, 2),
        "start_date": str(start), "end_date": str(end),
        "hourly": "temperature_2m,relative_humidity_2m", "timezone": "Asia/Kolkata"}, timeout=120)
    r.raise_for_status()
    return _frame(r.json())


def as_storage(w: pd.DataFrame, storage: str = "shed") -> pd.DataFrame:
    w = w.copy()
    if storage == "cold_room":
        w["temp"], w["hum"] = 12.0, 90.0
        return w
    dt, dh = STORAGE[storage]
    w["temp"] = w["temp"] + dt
    w["hum"] = (w["hum"] + dh).clip(0, 100)
    return w
