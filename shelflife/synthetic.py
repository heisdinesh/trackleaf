"""Synthetic storage batches for training and testing (no public dataset links produce, gas sensor,
temperature, humidity and shelf life).

Each batch: a crop, a start time in real 2023-24 hourly weather (Open-Meteo archive) at Kolar, Nashik or
Delhi, a storage type, and HIDDEN differences a farmer cannot see:
    maturity   shelf life x lognormal(0, 0.2)   (riper or greener at harvest)
    q10        crop q10 x U(0.85, 1.15)
    ripening   climacteric crops speed up as they ripen (rate x (1 + 0.6 * progress))
Sensors see it imperfectly: DHT11 temp bias U(-1.5, 1.5) + N(0, 0.8) °C, humidity bias U(-5, 5) + N(0, 3);
MQ-135 own baseline U(250, 450), slow drift, noise N(0, 6), and a rise that follows ripening progress
(climacteric) or late rot (onion, potato). The weather forecast ahead is the true future + N(0, 1.5) °C.

At up to 3 random moments per batch, record what an app could know then (features) and the true
remaining days (label).
"""
from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd

from . import kinetics, weather
from .crops import CROPS, Crop
from .store import ROOT

LOCATIONS = {"kolar": (13.14, 78.13), "nashik": (20.0, 73.79), "delhi": (28.7, 77.17)}
STORAGE_MIX = (("shed", 0.6), ("open", 0.3), ("cold_room", 0.1))
FORECAST_H = 16 * 24
FEATURES = ["crop_id", "hours_since_harvest", "temp_mean", "temp_max", "hum_mean", "chill_hours",
            "quality_used_physics", "fc_temp_7d", "fc_hum_7d", "physics_days",
            "gas_rise_now", "gas_slope_24h", "physics_gas_days"]
NO_GAS = [f for f in FEATURES if not f.startswith("gas") and f != "physics_gas_days"]
CROP_IDS = {name: i for i, name in enumerate(sorted(CROPS))}


def weather_traces() -> dict:
    """Hourly 2023-24 weather per location, downloaded once and cached as CSV."""
    out = {}
    for name, (lat, lon) in LOCATIONS.items():
        f = ROOT / f"weather_hourly_{name}_2023_2024.csv"
        if not f.exists():
            ROOT.mkdir(parents=True, exist_ok=True)
            weather.archive(lat, lon, date(2023, 1, 1), date(2024, 12, 31)).to_csv(f, index=False)
        out[name] = pd.read_csv(f, parse_dates=["ts"])
    return out


def _features(c: Crop, t: int, temp_o, hum_o, gas_o, fc_temp, fc_hum) -> dict:
    """What the app can compute at hour t from observed history [0, t) and the forecast ahead."""
    ht, hh = temp_o[:t], hum_o[:t]
    used = float(np.sum(kinetics.rate_per_hour(c, ht, hh)))
    fut = {"temp": fc_temp, "hum": fc_hum}
    phys = kinetics._project(c, used, fut, 0.0, 1.0, None)
    base = np.quantile(gas_o[:min(t, 24)], 0.1)
    sm = pd.Series(gas_o[:t]).rolling(6, min_periods=1).median().to_numpy()
    rise = sm / base - 1
    rise_now = float(rise[-1])
    slope = float(rise[-1] - rise[max(t - 25, 0)])
    used_g = float(np.sum(kinetics.rate_per_hour(c, ht, hh, np.clip(rise, 0, None))))
    phys_g = kinetics._project(c, used_g, fut, rise_now, 1.0, None)
    return {
        "crop_id": CROP_IDS[c.name], "hours_since_harvest": t,
        "temp_mean": float(ht.mean()), "temp_max": float(ht.max()), "hum_mean": float(hh.mean()),
        "chill_hours": int(np.sum(ht < c.chill_t)), "quality_used_physics": used,
        "fc_temp_7d": float(fc_temp[:168].mean()), "fc_hum_7d": float(fc_hum[:168].mean()),
        "physics_days": phys, "gas_rise_now": rise_now, "gas_slope_24h": slope, "physics_gas_days": phys_g,
    }


def batch(rng: np.random.Generator, traces: dict, bid: int) -> list:
    c = CROPS[rng.choice(sorted(CROPS))]
    loc = rng.choice(sorted(traces))
    w = traces[loc]
    storage = rng.choice([s for s, _ in STORAGE_MIX], p=[p for _, p in STORAGE_MIX])
    w = weather.as_storage(w, storage)
    max_h = min(int(c.shelf_ref_days * 24 * 6), len(w) - FORECAST_H - 48)
    start = int(rng.integers(0, len(w) - max_h - FORECAST_H - 1))
    temp = w["temp"].to_numpy()[start:start + max_h + FORECAST_H]
    hum = w["hum"].to_numpy()[start:start + max_h + FORECAST_H]

    # hidden truth
    scale = float(np.exp(rng.normal(0, 0.2)))
    q10 = c.q10 * rng.uniform(0.85, 1.15)
    base_r = kinetics.rate_per_hour(c, temp, hum, 0.0, scale, q10).tolist()
    q, spoil = 0.0, None
    progress = np.ones(len(temp))
    for i, r in enumerate(base_r):
        q += r * (1 + 0.6 * q) if c.climacteric else r
        if q >= 1:
            spoil = i
            break
        progress[i] = q
    if spoil is None or spoil <= 25:
        return []

    # what sensors see
    n = len(temp)
    temp_o = temp + rng.uniform(-1.5, 1.5) + rng.normal(0, 0.8, n)
    hum_o = np.clip(hum + rng.uniform(-5, 5) + rng.normal(0, 3, n), 0, 100)
    base = rng.uniform(250, 450)
    drift = np.cumsum(rng.normal(0, 0.002, n))
    sig = 1.5 * progress ** 2 if c.climacteric else 1.0 * np.clip(progress - 0.5, 0, None) / 0.5
    gas_o = base * (1 + sig) * (1 + drift) + rng.normal(0, 6, n)

    rows = []
    for t in sorted(set(rng.integers(24, spoil, size=3).tolist())):
        fc_t = temp[t:t + FORECAST_H] + rng.normal(0, 1.5, FORECAST_H)
        fc_h = np.clip(hum[t:t + FORECAST_H] + rng.normal(0, 5, FORECAST_H), 0, 100)
        f = _features(c, t, temp_o, hum_o, gas_o, fc_t, fc_h)
        rows.append({"batch": bid, "crop": c.name, "location": loc, "storage": storage,
                     "maturity_scale": round(scale, 3), **f, "remaining_days": (spoil - t) / 24})
    return rows


def generate(n_batches: int = 2000, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    traces = weather_traces()
    rows = []
    for b in range(n_batches):
        rows += batch(rng, traces, b)
    df = pd.DataFrame(rows)
    df.to_csv(ROOT / "synthetic_batches.csv", index=False)
    return df
