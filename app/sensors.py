"""Storage sensor readings (ESP32 over USB, via scripts/sensor_bridge.py) and how they change advice.

Readings are appended by the bridge to data/sensors/readings_<YYYY-MM-DD>.csv with columns
    ts (UTC ISO), device, temp, hum, gas, simulated

What the sensors are used for: the HOLD decision assumes a spoilage rate per crop (advice.CROP_COSTS).
Here that rate is adjusted from measured storage conditions. These are simple, documented
heuristics, not a fitted model:
  - temperature: Q10 rule, spoilage roughly doubles per +10 °C above the crop's reference temperature
  - humidity: outside the crop's safe band, add a penalty (shrivelling when dry, rot when very wet)
  - gas (MQ-135): relative rise vs the device's own clean baseline. MQ-135 is not calibrated for
    ethylene, so only the *change* is used, never ppm. A sustained rise flags ripening/rotting.
Sensors do not change the price forecast. They change the cost of holding.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

import pandas as pd

from .data import DATA_DIR

SENSOR_DIR = DATA_DIR / "sensors"
COLUMNS = ["ts", "device", "temp", "hum", "gas", "simulated"]
FRESH_SECONDS = 300          # readings older than this are not used for advice
SMOOTH_MINUTES = 15          # average over the last 15 min to damp DHT11/MQ-135 noise
BASELINE_HOURS = 24          # gas baseline = 10th percentile over the last 24 h
GAS_ALERT_RISE = 0.30        # +30% over baseline, sustained over the smoothing window


@dataclass(frozen=True)
class StorageProfile:
    ref_temp: float          # °C at which the default loss_per_day applies
    hum_low: float           # % RH below which produce dries out
    hum_high: float          # % RH above which rot risk rises


PROFILES = {
    "tomato": StorageProfile(ref_temp=25, hum_low=60, hum_high=95),
    "banana": StorageProfile(ref_temp=25, hum_low=60, hum_high=95),
    "mango": StorageProfile(ref_temp=25, hum_low=60, hum_high=95),
    "onion": StorageProfile(ref_temp=25, hum_low=50, hum_high=75),
    "potato": StorageProfile(ref_temp=20, hum_low=60, hum_high=95),
}


def load(hours: float = 24, device: Optional[str] = None) -> pd.DataFrame:
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    days = pd.date_range(since.date(), datetime.now(timezone.utc).date(), freq="D")
    files = [SENSOR_DIR / f"readings_{d:%Y-%m-%d}.csv" for d in days]
    frames = [pd.read_csv(f) for f in files if f.exists()]
    if not frames:
        return pd.DataFrame(columns=COLUMNS)
    df = pd.concat(frames, ignore_index=True)
    df["ts"] = pd.to_datetime(df["ts"], utc=True, errors="coerce")
    df = df[df["ts"] >= pd.Timestamp(since)]
    if device:
        df = df[df["device"] == device]
    return df.sort_values("ts").reset_index(drop=True)


def summary(device: Optional[str] = None) -> dict:
    """Latest and smoothed readings, gas baseline and freshness."""
    df = load(BASELINE_HOURS, device)
    if df.empty:
        return {"available": False, "reason": "no sensor readings yet (is scripts/sensor_bridge.py running?)"}
    last = df.iloc[-1]
    age = (pd.Timestamp.now(tz="UTC") - last["ts"]).total_seconds()
    recent = df[df["ts"] >= last["ts"] - pd.Timedelta(minutes=SMOOTH_MINUTES)]
    baseline = float(df["gas"].quantile(0.10)) if len(df) >= 12 else None
    gas_avg = float(recent["gas"].mean())
    rise = None if not baseline else gas_avg / baseline - 1
    return {
        "available": True,
        "device": last["device"],
        "simulated": bool(last.get("simulated", False)),
        "last_reading_at": last["ts"].isoformat(),
        "age_seconds": round(age),
        "fresh": age <= FRESH_SECONDS,
        "latest": {k: (None if pd.isna(last[k]) else float(last[k])) for k in ("temp", "hum", "gas")},
        "avg_15min": {"temp": _mean(recent["temp"]), "hum": _mean(recent["hum"]), "gas": round(gas_avg, 1)},
        "gas_baseline_24h": baseline,
        "gas_rise_pct": None if rise is None else round(rise * 100, 1),
        "readings_24h": int(len(df)),
    }


def _mean(s: pd.Series) -> Optional[float]:
    s = s.dropna()
    return None if s.empty else round(float(s.mean()), 1)


def adjusted_loss(commodity: str, base_loss: float, s: dict) -> dict:
    """Spoilage rate per day from measured storage conditions. Returns the new rate and why."""
    p = PROFILES[commodity.lower()]
    avg = s["avg_15min"]
    t, h = avg["temp"], avg["hum"]
    factor, reasons = 1.0, []
    if t is not None:
        tf = 2 ** ((t - p.ref_temp) / 10)
        factor *= tf
        reasons.append(f"{t:.1f} °C vs {p.ref_temp} °C reference → ×{tf:.2f}")
    if h is not None:
        if h < p.hum_low:
            hf = 1 + 0.5 * (p.hum_low - h) / p.hum_low
            reasons.append(f"humidity {h:.0f}% below {p.hum_low:.0f}% (drying) → ×{hf:.2f}")
            factor *= hf
        elif h > p.hum_high:
            hf = 1 + (h - p.hum_high) / 10
            reasons.append(f"humidity {h:.0f}% above {p.hum_high:.0f}% (rot risk) → ×{hf:.2f}")
            factor *= hf
    alert = s["gas_rise_pct"] is not None and s["gas_rise_pct"] >= GAS_ALERT_RISE * 100
    if alert:
        factor *= 1.5
        reasons.append(f"gas {s['gas_rise_pct']:+.0f}% over baseline (ripening/rotting) → ×1.50")
    return {
        "base_loss_per_day": base_loss,
        "loss_per_day": round(base_loss * factor, 4),
        "factor": round(factor, 3),
        "reasons": reasons,
        "spoilage_alert": alert,
    }
