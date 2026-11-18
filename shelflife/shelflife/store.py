"""CSV history per batch of stored produce.

    data/shelflife/batches.csv            id, crop, harvested_at, lat, lon, storage, created_at
    data/shelflife/readings/<id>.csv      ts, temp, hum, gas, source   (source: manual | esp32 | weather)

ESP32 readings are picked up automatically from the bridge log (data/sensors/readings_<date>.csv,
written by forecast/scripts/sensor_bridge.py; ts in UTC) for the time since harvest. Sensor and
manual readings win; weather only fills the hours with no reading.
"""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import Optional

import pandas as pd

DATA = Path(__file__).resolve().parents[2] / "data"
ROOT = DATA / "shelflife"
BATCHES = ROOT / "batches.csv"
READINGS = ROOT / "readings"
ESP32_DIR = DATA / "sensors"
LOCAL_TZ = "Asia/Kolkata"
COLS = ["ts", "temp", "hum", "gas", "source"]


def batches() -> pd.DataFrame:
    if not BATCHES.exists():
        return pd.DataFrame(columns=["id", "crop", "harvested_at", "lat", "lon", "storage", "created_at"])
    return pd.read_csv(BATCHES, parse_dates=["harvested_at", "created_at"])


def new_batch(crop: str, harvested_at: str, lat: Optional[float], lon: Optional[float],
              storage: str = "shed") -> str:
    ROOT.mkdir(parents=True, exist_ok=True)
    bid = uuid.uuid4().hex[:8]
    row = pd.DataFrame([{"id": bid, "crop": crop.lower(), "harvested_at": pd.Timestamp(harvested_at),
                         "lat": lat, "lon": lon, "storage": storage,
                         "created_at": pd.Timestamp.now(tz=LOCAL_TZ).tz_localize(None).floor("s")}])
    row.to_csv(BATCHES, mode="a", header=not BATCHES.exists(), index=False)
    return bid


def batch(bid: str) -> dict:
    b = batches()
    hit = b[b["id"] == bid]
    if hit.empty:
        raise KeyError(f"No batch {bid}")
    return hit.iloc[0].to_dict()


def add_reading(bid: str, temp: float, hum: float, gas: Optional[float] = None,
                ts: Optional[str] = None, source: str = "manual") -> None:
    batch(bid)  # must exist
    READINGS.mkdir(parents=True, exist_ok=True)
    f = READINGS / f"{bid}.csv"
    t = pd.Timestamp(ts) if ts else pd.Timestamp.now(tz=LOCAL_TZ).tz_localize(None).floor("s")
    pd.DataFrame([{"ts": t, "temp": temp, "hum": hum, "gas": gas, "source": source}])[COLS] \
        .to_csv(f, mode="a", header=not f.exists(), index=False)


def readings(bid: str) -> pd.DataFrame:
    f = READINGS / f"{bid}.csv"
    if not f.exists():
        return pd.DataFrame(columns=COLS)
    return pd.read_csv(f, parse_dates=["ts"])


def esp32_readings(since: pd.Timestamp) -> pd.DataFrame:
    """ESP32 bridge log since a local time (simulated readings are skipped)."""
    if not ESP32_DIR.exists():
        return pd.DataFrame(columns=COLS)
    parts = [pd.read_csv(f) for f in sorted(ESP32_DIR.glob("readings_*.csv"))]
    if not parts:
        return pd.DataFrame(columns=COLS)
    d = pd.concat(parts, ignore_index=True)
    if "simulated" in d:
        d = d[~d["simulated"].astype(str).str.lower().isin(["true", "1"])]
    d["ts"] = pd.to_datetime(d["ts"], utc=True).dt.tz_convert(LOCAL_TZ).dt.tz_localize(None)
    d["source"] = "esp32"
    return d[d["ts"] >= since][COLS]


def history(own: pd.DataFrame, weather: Optional[pd.DataFrame], since: pd.Timestamp,
            until: pd.Timestamp) -> pd.DataFrame:
    """Merge readings: sensor/manual first, weather only for hours with no reading."""
    own = own.copy()
    own["ts"] = pd.to_datetime(own["ts"])
    for c in ("temp", "hum", "gas"):
        own[c] = pd.to_numeric(own[c], errors="coerce")
    obs = own[(own["ts"] >= since) & (own["ts"] <= until)]
    if weather is None or weather.empty:
        return obs.sort_values("ts").reset_index(drop=True)
    w = weather[(weather["ts"] >= since) & (weather["ts"] <= until)].copy()
    covered = set(obs["ts"].dt.floor("h"))
    w = w[~w["ts"].dt.floor("h").isin(covered)]
    w["gas"], w["source"] = float("nan"), "weather"
    return pd.concat([obs, w[COLS]], ignore_index=True).sort_values("ts").reset_index(drop=True)
