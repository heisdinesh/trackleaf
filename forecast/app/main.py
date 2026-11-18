"""FastAPI service: mandi modal-price forecasts and sell/hold advice.

Run:  uvicorn app.main:app --port 8010   (from the forecast/ directory)
Docs: http://localhost:8010/docs
"""
from __future__ import annotations

import dataclasses
import requests
import os
import threading
from datetime import date
from typing import Optional

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from . import advice, data, explain, model, report, sensors, shelf

DEFAULT = {"commodity": "tomato", "state": "Karnataka", "market": "Kolar"}

app = FastAPI(
    title="Mandi Price Forecast",
    version="0.1.0",
    description=(
        "Forecasts the modal wholesale price 7 (and 30) days ahead for a crop and mandi, "
        "compares against the 'tomorrow equals today' and 'same week last year' baselines, and turns "
        "the forecast into HOLD / SELL_NOW / SELL_NEARBY advice. Data: Agmarknet via data.gov.in, 2023-2024. "
        f"Default: {DEFAULT['commodity']} @ {DEFAULT['market']}, {DEFAULT['state']}."
    ),
)

# The Next.js app (web/) calls this API from the browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.getenv(
        "FORECAST_CORS_ORIGINS", "http://localhost:3001,http://127.0.0.1:3001").split(",") if o.strip()],
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _warm_up():
    """Train the default crop/mandi models in the background so the first page load is fast."""
    def run():
        m = model.get_model(DEFAULT["commodity"], DEFAULT["state"])
        report.evaluation(DEFAULT["commodity"], DEFAULT["state"], DEFAULT["market"])
        report.advice_backtest(DEFAULT["commodity"], DEFAULT["state"], DEFAULT["market"],
                               advice.costs_for(DEFAULT["commodity"]))
        for h in model.HORIZONS:
            m.fit(h, m.cutoff_for(m.data_end))
    threading.Thread(target=run, daemon=True).start()


def _ctx(commodity: str, market: str, state: Optional[str]):
    try:
        info = data.resolve_market(commodity, market, state)
        m = model.get_model(commodity, info["state"])
    except (KeyError, ValueError) as e:
        raise HTTPException(404, str(e))
    if info["market"] not in data.state_panel(commodity, info["state"]).columns:
        raise HTTPException(422, f"{info['market']} has fewer than {data.MIN_DAYS_FOR_MARKET} reporting days; too sparse to model")
    return m, info


def _as_of(m: model.CropStateModel, as_of: Optional[date]) -> pd.Timestamp:
    return m.data_end if as_of is None else pd.Timestamp(as_of)


def _costs(commodity, loss_per_day, storage_per_day, transport_nearby):
    return advice.costs_for(commodity, loss_per_day=loss_per_day, storage_per_day=storage_per_day,
                            transport_nearby=transport_nearby)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/meta")
def meta():
    """What the UI needs to build its form: crops, date range, defaults, cost assumptions."""
    m = model.get_model(DEFAULT["commodity"], DEFAULT["state"])
    return {
        "commodities": data.COMMODITIES,
        "default": DEFAULT,
        "data_start": str(m.base["date"].min().date()),
        "data_end": str(m.data_end.date()),
        "first_forecast_date": str(model.FIRST_CUTOFF.date()),
        "holdout_start": str(m.holdout_start.date()),
        "horizons": list(model.HORIZONS),
        "unit": "Rs/quintal",
        "costs": {k: advice.asdict(v) for k, v in advice.CROP_COSTS.items()},
    }


@app.get("/markets")
def markets(commodity: str = DEFAULT["commodity"], state: Optional[str] = None, limit: int = 50):
    """Markets with data for a crop, sorted by number of reporting days."""
    try:
        cat = data.market_catalog(commodity, state)
    except ValueError as e:
        raise HTTPException(404, str(e))
    cat = cat.head(limit).copy()
    cat["modelled"] = cat["days"] >= data.MIN_DAYS_FOR_MARKET
    for c in ("first", "last"):
        cat[c] = cat[c].dt.date.astype(str)
    return cat.to_dict(orient="records")


@app.get("/districts")
def districts(commodity: str = DEFAULT["commodity"]):
    """Districts with at least one modelled mandi for the crop, with their mandis (busiest first) and
    the district centre (lat/lon, null if unknown) so the browser can find the nearest one on-device."""
    out = []
    for state in sorted(data.daily_prices(commodity)["state"].unique()):
        try:
            dist = data.district_of(commodity, state)
            panel = data.state_panel(commodity, state)
        except ValueError:
            continue
        for d in sorted({dist[mk] for mk in panel.columns if mk in dist}):
            lat, lon = data.district_centroids().get((state, d), (None, None))
            out.append({"state": state, "district": d, "lat": lat, "lon": lon,
                        "markets": advice.district_markets(commodity, state, d)})
    return out


@app.get("/district_plan")
def district_plan(commodity: str = DEFAULT["commodity"], state: str = DEFAULT["state"],
                  district: str = "Kolar", as_of: Optional[date] = None, quantity_quintals: float = 10.0,
                  harvested: Optional[date] = Query(None, description="Harvest date; old produce may not keep 7 more days"),
                  shelf_life: bool = Query(False, description="Use the shelf-life model (weather since harvest + ahead)"),
                  storage: str = Query("shed", description="shed | open | cold_room (with shelf_life)"),
                  loss_per_day: Optional[float] = Query(None, description="Spoilage fraction per day held"),
                  storage_per_day: Optional[float] = Query(None, description="Rs/quintal/day")):
    """Where and when to sell: every modelled mandi of the district, today vs in 7 days."""
    try:
        m = model.get_model(commodity, state)
    except (KeyError, ValueError) as e:
        raise HTTPException(404, str(e))
    costs = _costs(commodity, loss_per_day, storage_per_day, None)
    try:
        day = _as_of(m, as_of)
        if harvested is not None and pd.Timestamp(harvested) > day:
            raise HTTPException(422, "harvested date is after the advice date")
        harvest_ts = None if harvested is None else pd.Timestamp(harvested)
        if not shelf_life:
            return advice.district_plan(m, district, day, costs, quantity_quintals, harvested=harvest_ts)
        # Shelf-life mode: holding allowed only if the produce safely lasts 7 more days, and spoilage
        # while holding follows the expected storage conditions instead of a fixed rate.
        if storage not in shelf.STORAGE_TYPES:
            raise HTTPException(422, f"storage must be one of {shelf.STORAGE_TYPES}")
        centre = data.district_centroids().get((state, district))
        if centre is None:
            raise HTTPException(422, f"No location known for {district}, {state}")
        try:
            est = shelf.estimate(commodity, *centre, harvest_ts if harvest_ts is not None else day, day,
                                 storage, costs.loss_per_day)
        except (requests.RequestException, KeyError) as e:
            raise HTTPException(503, f"Shelf-life weather unavailable: {e}")
        costs = dataclasses.replace(costs, loss_per_day=est["loss_per_day"])
        plan = advice.district_plan(m, district, day, costs, quantity_quintals, harvested=harvest_ts,
                                    hold_allowed=bool(est["can_hold_7_days"]))
        plan["shelf_life"] = est
        return plan
    except KeyError as e:
        raise HTTPException(404, str(e).strip("'\""))


@app.get("/history")
def history(commodity: str = DEFAULT["commodity"], market: str = DEFAULT["market"],
            state: Optional[str] = None, start: Optional[date] = None, end: Optional[date] = None):
    """Observed daily modal price (Rs/quintal) for a market."""
    m, info = _ctx(commodity, market, state)
    s = data.state_panel(commodity, info["state"])[info["market"]].dropna()
    if start:
        s = s[s.index >= pd.Timestamp(start)]
    if end:
        s = s[s.index <= pd.Timestamp(end)]
    return {**info, "unit": "Rs/quintal", "prices": [{"date": str(d.date()), "modal_price": float(v)} for d, v in s.items()]}


@app.get("/forecast")
def forecast(commodity: str = DEFAULT["commodity"], market: str = DEFAULT["market"],
             state: Optional[str] = None,
             as_of: Optional[date] = Query(None, description="Origin date; default = last date in data"),
             horizon: int = Query(7, description="7 or 30 days")):
    """Modal price forecast with a p10-p90 range and both baselines. For past dates the
    model is trained only on data available before that month, so `actual` is a fair check."""
    if horizon not in model.HORIZONS:
        raise HTTPException(422, f"horizon must be one of {model.HORIZONS}")
    m, info = _ctx(commodity, market, state)
    try:
        return {**info, "as_of": str(_as_of(m, as_of).date()), "unit": "Rs/quintal",
                **m.predict(info["market"], _as_of(m, as_of), horizon)}
    except KeyError as e:
        raise HTTPException(404, str(e))


@app.get("/recommend")
def recommend(commodity: str = DEFAULT["commodity"], market: str = DEFAULT["market"],
              state: Optional[str] = None, as_of: Optional[date] = None,
              quantity_quintals: float = 10.0,
              loss_per_day: Optional[float] = Query(None, description="Spoilage fraction per day held"),
              storage_per_day: Optional[float] = Query(None, description="Rs/quintal/day"),
              transport_nearby: Optional[float] = Query(None, description="Rs/quintal to reach a nearby mandi"),
              use_sensors: bool = Query(False, description="Adjust spoilage from live storage sensors (ESP32)")):
    """Plain advice: HOLD (7 days), SELL_NOW, or SELL_NEARBY (same-district mandi).
    With use_sensors=true, the spoilage rate comes from measured storage conditions, and a
    sustained gas rise turns HOLD into SELL_NOW."""
    m, info = _ctx(commodity, market, state)
    costs = _costs(commodity, loss_per_day, storage_per_day, transport_nearby)
    storage = None
    if use_sensors:
        s = sensors.summary()
        storage = {"used": False, "sensor": s}
        if not s.get("available") or not s.get("fresh"):
            storage["reason"] = s.get("reason") or f"latest reading is {s.get('age_seconds')} s old (> {sensors.FRESH_SECONDS} s)"
        elif loss_per_day is not None:
            storage["reason"] = "loss_per_day was given explicitly, so the sensor estimate was not applied"
        else:
            adj = sensors.adjusted_loss(commodity, costs.loss_per_day, s)
            costs = dataclasses.replace(costs, loss_per_day=adj["loss_per_day"])
            storage.update(used=True, **adj)
    try:
        rec = advice.recommend(m, info["market"], _as_of(m, as_of), costs, quantity_quintals)
    except KeyError as e:
        raise HTTPException(404, str(e))
    if storage is not None:
        if storage.get("spoilage_alert") and rec["action"] == "HOLD":
            rec["action_from_forecast"] = rec["action"]
            rec["action"] = "SELL_NOW"
            rec["advice"] = ("SELL NOW: storage sensors show a sustained gas rise "
                             f"({storage['sensor']['gas_rise_pct']:+.0f}% over baseline), which usually means the "
                             "produce is ripening or rotting. The price forecast alone said: " + rec["advice"])
            rec["if_wrong"] = advice.if_wrong("SELL_NOW", rec["price_today"], rec["forecast"], costs,
                                              rec["quantity_quintals"])
        rec["storage"] = storage
    return rec


@app.get("/sensors/latest")
def sensors_latest(device: Optional[str] = None):
    """Latest storage-sensor reading, 15-min averages, gas baseline and freshness."""
    return sensors.summary(device)


@app.get("/sensors/history")
def sensors_history(hours: float = Query(6, gt=0, le=72), device: Optional[str] = None):
    """Raw sensor readings for the last `hours` (for charts)."""
    df = sensors.load(hours, device)
    df = df.astype(object).where(df.notna(), None)
    return {"hours": hours, "count": int(len(df)),
            "readings": [{**r, "ts": r["ts"].isoformat()} for r in df.to_dict("records")]}


@app.get("/explain")
def explain_advice(commodity: str = DEFAULT["commodity"], market: str = DEFAULT["market"],
                   state: Optional[str] = None, as_of: Optional[date] = None,
                   quantity_quintals: float = 10.0,
                   language: str = Query("simple English", description="e.g. Kannada, Hindi, Marathi")):
    """Farmer-friendly advice written by Gemini from the recommendation, holdout scores and backtest.
    Gemini never sees prices after `as_of`. Returns 503 if GEMINI_API_KEY is missing or Gemini fails."""
    m, info = _ctx(commodity, market, state)
    costs = advice.costs_for(commodity)
    try:
        rec = advice.recommend(m, info["market"], _as_of(m, as_of), costs, quantity_quintals)
    except KeyError as e:
        raise HTTPException(404, str(e))
    ev = report.evaluation(commodity, info["state"], info["market"])
    bt = report.advice_backtest(commodity, info["state"], info["market"], costs)
    try:
        return explain.explain(rec, ev, bt, language)
    except explain.ExplainError as e:
        raise HTTPException(503, str(e))


@app.get("/evaluation")
def evaluation(commodity: str = DEFAULT["commodity"], market: str = DEFAULT["market"], state: Optional[str] = None):
    """WAPE of the model vs both baselines on the held-out recent months (Sep-Dec 2024)."""
    m, info = _ctx(commodity, market, state)
    return report.evaluation(commodity, info["state"], info["market"])


@app.get("/backtest")
def backtest(commodity: str = DEFAULT["commodity"], market: str = DEFAULT["market"], state: Optional[str] = None,
             loss_per_day: Optional[float] = None, storage_per_day: Optional[float] = None,
             transport_nearby: Optional[float] = None):
    """How right or wrong the advice would have been, including during past price spikes."""
    m, info = _ctx(commodity, market, state)
    costs = _costs(commodity, loss_per_day, storage_per_day, transport_nearby)
    return report.advice_backtest(commodity, info["state"], info["market"], costs)


@app.get("/examples")
def examples(commodity: str = DEFAULT["commodity"], market: str = DEFAULT["market"], state: Optional[str] = None,
             dates: Optional[str] = Query(None, description="Comma-separated YYYY-MM-DD; default = curated spike dates")):
    """Example recommendations for real past dates, with what actually happened."""
    m, info = _ctx(commodity, market, state)
    costs = advice.costs_for(commodity)
    ds = [d.strip() for d in dates.split(",")] if dates else None
    return report.examples(commodity, info["state"], info["market"], costs, ds)
