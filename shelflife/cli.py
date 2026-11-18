"""Command line.

    # one-off estimate from location weather (history since harvest + 16-day forecast)
    python -m shelflife estimate --crop tomato --harvested 2026-11-14 --lat 13.14 --lon 78.13

    # no internet / no location: constant conditions
    python -m shelflife estimate --crop tomato --harvested 2026-11-14T08:00 --temp 32 --hum 55

    # keep a batch, log readings (manual or ESP32 log picked up automatically), estimate any time
    python -m shelflife batch new --crop tomato --harvested 2026-11-14 --lat 13.14 --lon 78.13 [--storage open]
    python -m shelflife batch add --id <id> --temp 31 --hum 60 [--gas 360]
    python -m shelflife batch estimate --id <id>
    python -m shelflife batch list

    # synthetic data + train + test (writes reports/shelflife_evaluation.md)
    python -m shelflife train [--batches 2000]
"""
from __future__ import annotations

import argparse
import json
from typing import Optional

import numpy as np
import pandas as pd

from . import crops, kinetics, learn, store, synthetic, weather

LOCAL_TZ = store.LOCAL_TZ


def _now() -> pd.Timestamp:
    return pd.Timestamp.now(tz=LOCAL_TZ).tz_localize(None).floor("min")


def _ml(c: crops.Crop, h: pd.DataFrame, fut: pd.DataFrame) -> Optional[dict]:
    """ML estimate from the same inputs (gas model if the sensor has gas readings)."""
    hist = h.dropna(subset=["temp", "hum"])
    if len(hist) < 24 or len(fut) < 168:
        return None
    has_gas = "gas" in hist and hist["gas"].notna().sum() >= 24
    gas = hist["gas"].ffill().bfill().to_numpy() if has_gas else np.full(len(hist), 300.0)
    f = synthetic._features(c, len(hist), hist["temp"].to_numpy(), hist["hum"].to_numpy(), gas,
                            fut["temp"].to_numpy(), fut["hum"].to_numpy())
    kind = "gas" if has_gas else "nogas"
    booster = learn.load(kind)
    if booster is None:
        return None
    cols = synthetic.FEATURES if has_gas else synthetic.NO_GAS
    days = float(np.expm1(booster.predict(pd.DataFrame([f])[cols]))[0])
    return {"model": f"ML ({'with gas sensor' if has_gas else 'no sensor'})", "remaining_days": round(max(days, 0), 1)}


def run_estimate(crop: str, harvested: pd.Timestamp, now: pd.Timestamp, lat=None, lon=None,
                 storage="shed", own: Optional[pd.DataFrame] = None, temp=None, hum=None) -> dict:
    c = crops.get(crop)
    own = own if own is not None else pd.DataFrame(columns=store.COLS)
    own = pd.concat([own, store.esp32_readings(harvested)], ignore_index=True)
    w = None
    if lat is not None and lon is not None:
        days_back = int((now - harvested) / pd.Timedelta(days=1)) + 2
        w = weather.as_storage(weather.hourly(lat, lon, past_days=days_back), storage)
    elif temp is not None and hum is not None:
        idx = pd.date_range(harvested.floor("h"), now + pd.Timedelta(days=16), freq="1h")
        w = pd.DataFrame({"ts": idx, "temp": float(temp), "hum": float(hum)})
    history = store.history(own, w, harvested, now)
    if w is not None:
        future = w[w["ts"] > now][["ts", "temp", "hum"]]
    elif not own.empty:
        # no forecast: assume the last 24 h of readings repeat
        last = own[own["ts"] > now - pd.Timedelta(hours=24)]
        idx = pd.date_range(now.ceil("h"), periods=16 * 24, freq="1h")
        future = pd.DataFrame({"ts": idx, "temp": last["temp"].mean(), "hum": last["hum"].mean()})
    else:
        raise SystemExit("Give --lat/--lon (weather), --temp/--hum, or add readings to a batch.")
    if history.empty:
        raise SystemExit("No conditions known since harvest.")
    est = kinetics.estimate(c, history, future, harvested, now).as_dict()
    est["ml"] = _ml(c, kinetics._hourly(history), future.reset_index(drop=True))
    est["harvested"], est["now"] = str(harvested), str(now)
    return est


def show(e: dict) -> None:
    c = e["crop"]
    days_since = e["hours_since_harvest"] / 24
    print(f"\n{c.title()}: harvested {days_since:.1f} days ago ({e['harvested']}).")
    p, a = e["past"], e["ahead"]
    print(f"  Since harvest: {p['hours_with_data']} h of data {p['sources']}, avg {p['temp_mean']} °C "
          f"(max {p['temp_max']}), {p['hum_mean']} % RH")
    if e["gas_rise_now"] is not None:
        print(f"  Gas sensor: {e['gas_rise_now']:+.0%} over its baseline")
    print(f"  Next 7 days: avg {a['temp_mean_7d']} °C, {a['hum_mean_7d']} % RH")
    print(f"  Quality left: {e['quality_left']:.0%}")
    print(f"  Remaining shelf life (physics): {e['remaining_days']:.1f} days "
          f"(range {e['remaining_low']:.1f}-{e['remaining_high']:.1f})")
    if e["ml"]:
        print(f"  Remaining shelf life ({e['ml']['model']}): {e['ml']['remaining_days']:.1f} days")
    print(f"  Safe to hold 7 more days? {'yes' if e['can_hold_7_days'] else 'NO, sell soon'}\n")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="shelflife")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def where(p):
        p.add_argument("--lat", type=float)
        p.add_argument("--lon", type=float)
        p.add_argument("--storage", default="shed", choices=["shed", "open", "cold_room"])

    e = sub.add_parser("estimate")
    e.add_argument("--crop", required=True)
    e.add_argument("--harvested", required=True)
    e.add_argument("--now", help="pretend 'now' is this time (default: now)")
    e.add_argument("--temp", type=float)
    e.add_argument("--hum", type=float)
    e.add_argument("--json", action="store_true")
    where(e)

    b = sub.add_parser("batch")
    bs = b.add_subparsers(dest="bcmd", required=True)
    bn = bs.add_parser("new")
    bn.add_argument("--crop", required=True)
    bn.add_argument("--harvested", required=True)
    where(bn)
    ba = bs.add_parser("add")
    ba.add_argument("--id", required=True)
    ba.add_argument("--temp", type=float, required=True)
    ba.add_argument("--hum", type=float, required=True)
    ba.add_argument("--gas", type=float)
    ba.add_argument("--ts")
    be = bs.add_parser("estimate")
    be.add_argument("--id", required=True)
    be.add_argument("--json", action="store_true")
    bs.add_parser("list")

    t = sub.add_parser("train")
    t.add_argument("--batches", type=int, default=2000)

    a = ap.parse_args(argv)
    if a.cmd == "estimate":
        r = run_estimate(a.crop, pd.Timestamp(a.harvested), pd.Timestamp(a.now) if a.now else _now(),
                         a.lat, a.lon, a.storage, temp=a.temp, hum=a.hum)
        print(json.dumps(r, indent=1, default=str)) if a.json else show(r)
    elif a.cmd == "batch":
        if a.bcmd == "new":
            print(store.new_batch(a.crop, a.harvested, a.lat, a.lon, a.storage))
        elif a.bcmd == "add":
            store.add_reading(a.id, a.temp, a.hum, a.gas, a.ts)
            print("saved")
        elif a.bcmd == "list":
            print(store.batches().to_string(index=False))
        else:
            bt = store.batch(a.id)
            lat = None if pd.isna(bt["lat"]) else bt["lat"]
            lon = None if pd.isna(bt["lon"]) else bt["lon"]
            r = run_estimate(bt["crop"], pd.Timestamp(bt["harvested_at"]), _now(), lat, lon,
                             bt["storage"], own=store.readings(a.id))
            print(json.dumps(r, indent=1, default=str)) if a.json else show(r)
    else:
        df = synthetic.generate(a.batches)
        print(learn.train(df)["markdown"])
