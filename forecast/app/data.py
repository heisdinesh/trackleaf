"""Load and clean Agmarknet mandi prices into daily per-market series."""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
PRICE_DIR = DATA_DIR / "mandi_prices"
UPDATES_DIR = PRICE_DIR / "updates"  # newer prices written by scripts/fetch_prices.py
WEATHER_DIR = DATA_DIR / "weather"
ARRIVALS_DIR = DATA_DIR / "arrivals"  # CEDA daily arrivals, written by scripts/fetch_ceda_arrivals.py

COMMODITIES = ["tomato", "onion", "potato", "banana", "mango"]

# Weather file used as a regional signal per state (only 3 locations were downloaded).
STATE_WEATHER = {
    "Karnataka": "kolar_karnataka_daily_2023_2024.csv",
    "Maharashtra": "nashik_maharashtra_daily_2023_2024.csv",
    "Uttar Pradesh": "delhi_azadpur_daily_2023_2024.csv",
    "Rajasthan": "delhi_azadpur_daily_2023_2024.csv",
}

MIN_DAYS_FOR_MARKET = 300  # markets with fewer reporting days are too sparse to use


@lru_cache(maxsize=8)
def load_raw(commodity: str) -> pd.DataFrame:
    commodity = commodity.lower()
    if commodity not in COMMODITIES:
        raise ValueError(f"Unknown commodity '{commodity}'. Choose from {COMMODITIES}")
    files = [PRICE_DIR / f"mandi_prices_{commodity}_2023_2024.csv"]
    files += sorted(UPDATES_DIR.glob(f"mandi_prices_{commodity}_*.csv"))
    df = pd.concat([pd.read_csv(f, parse_dates=["arrival_date"]) for f in files], ignore_index=True)
    df = df.rename(columns={
        "arrival_date": "date",
        "min_price_rs_per_quintal": "min_price",
        "max_price_rs_per_quintal": "max_price",
        "modal_price_rs_per_quintal": "modal_price",
    })
    df["market"] = df["market"].str.strip()
    # Repeated entries: identical rows uploaded more than once.
    df = df.drop_duplicates(subset=["date", "state", "market", "variety", "grade", "modal_price"])
    # Obviously broken rows.
    df = df[(df["modal_price"] > 0) & df["modal_price"].notna()]
    return df


@lru_cache(maxsize=8)
def daily_prices(commodity: str) -> pd.DataFrame:
    """One modal price per (state, market, date): median across variety/grade rows,
    with gross data-entry outliers (>4x away from the market's 15-day rolling median) removed."""
    df = load_raw(commodity)
    d = (df.groupby(["state", "district", "market", "date"], as_index=False)["modal_price"].median())
    d = d.sort_values(["state", "market", "date"])
    roll = (d.groupby(["state", "market"])["modal_price"]
              .transform(lambda s: s.rolling(15, center=True, min_periods=3).median()))
    ratio = d["modal_price"] / roll
    d = d[(ratio.isna()) | ((ratio < 4) & (ratio > 0.25))]
    return d.reset_index(drop=True)


def market_catalog(commodity: str, state: Optional[str] = None) -> pd.DataFrame:
    d = daily_prices(commodity)
    if state:
        d = d[d["state"].str.lower() == state.lower()]
    cat = (d.groupby(["state", "district", "market"])
             .agg(days=("date", "nunique"), first=("date", "min"), last=("date", "max"),
                  median_price=("modal_price", "median"))
             .reset_index().sort_values("days", ascending=False))
    return cat


def resolve_market(commodity: str, market: str, state: Optional[str] = None) -> Dict[str, str]:
    cat = market_catalog(commodity, state)
    hit = cat[cat["market"].str.lower() == market.lower()]
    if hit.empty:
        raise KeyError(f"No {commodity} data for market '{market}'" + (f" in {state}" if state else ""))
    row = hit.iloc[0]
    return {"state": row["state"], "district": row["district"], "market": row["market"]}


@lru_cache(maxsize=8)
def state_panel(commodity: str, state: str) -> pd.DataFrame:
    """Wide daily table (date x market) of observed modal prices for usable markets in a state.
    NaN = market did not report that day."""
    d = daily_prices(commodity)
    d = d[d["state"] == state]
    counts = d.groupby("market")["date"].nunique()
    keep = counts[counts >= MIN_DAYS_FOR_MARKET].index
    d = d[d["market"].isin(keep)]
    wide = d.pivot_table(index="date", columns="market", values="modal_price", aggfunc="median")
    full = pd.date_range(wide.index.min(), wide.index.max(), freq="D")
    return wide.reindex(full)


def district_of(commodity: str, state: str) -> Dict[str, str]:
    d = daily_prices(commodity)
    d = d[d["state"] == state]
    return d.groupby("market")["district"].agg(lambda s: s.mode().iloc[0]).to_dict()


def nearby_markets(commodity: str, state: str, market: str) -> List[str]:
    """Same-district markets with usable data (the realistic 'nearby' options for a farmer)."""
    panel = state_panel(commodity, state)
    dist = district_of(commodity, state)
    own = dist.get(market)
    return [m for m in panel.columns if m != market and dist.get(m) == own]


@lru_cache(maxsize=8)
def weather(state: str) -> Optional[pd.DataFrame]:
    fname = STATE_WEATHER.get(state)
    if not fname:
        return None
    w = pd.read_csv(WEATHER_DIR / fname, parse_dates=["time"]).set_index("time").asfreq("D")
    out = pd.DataFrame(index=w.index)
    out["rain_7"] = w["precipitation_sum"].rolling(7, min_periods=1).sum()
    out["rain_30"] = w["precipitation_sum"].rolling(30, min_periods=1).sum()
    out["tmax_7"] = w["temperature_2m_max"].rolling(7, min_periods=1).mean()
    out["tmin_7"] = w["temperature_2m_min"].rolling(7, min_periods=1).mean()
    return out


# ---------------- arrivals (CEDA, scripts/fetch_ceda_arrivals.py) ----------------
def _norm_market(name: str) -> str:
    """Matching key for mandi names across sources: 'Pune(Pimpri) APMC' -> 'punepimpri'."""
    s = re.sub(r"\b(apmc|mandi|market|yard|f&v)\b", "", str(name).lower())
    return re.sub(r"[^a-z0-9]", "", s)


def arrival_signals(a: pd.Series, prefix: str) -> pd.DataFrame:
    """Supply-shock features from a daily arrivals series (NaN = not reported). Each value at date t
    uses arrivals up to and including t only (arrivals are reported the same day as prices)."""
    la = np.log1p(a)
    m7 = la.rolling(7, min_periods=3).mean()
    m30 = la.rolling(30, min_periods=10).mean()
    return pd.DataFrame({
        f"{prefix}_dev7": m7 - m30,                 # this week vs the last month
        f"{prefix}_chg7": m7 - m7.shift(7),         # week-on-week change
        f"{prefix}_yoy": m7 - m7.shift(364),        # vs the same week last year
    })


@lru_cache(maxsize=32)
def state_arrivals(commodity: str, state: str) -> Optional[pd.Series]:
    """Daily state-wide arrivals in tonnes, or None if not downloaded."""
    f = ARRIVALS_DIR / "ceda_state_arrivals.csv"
    if not f.exists():
        return None
    d = pd.read_csv(f, parse_dates=["date"])
    d = d[(d["commodity"] == commodity.lower()) & (d["state"] == state)]
    if d.empty:
        return None
    s = d.groupby("date")["quantity_tonnes"].sum()
    return s.reindex(pd.date_range(s.index.min(), s.index.max(), freq="D"))


@lru_cache(maxsize=32)
def market_arrivals(commodity: str, state: str) -> Optional[pd.DataFrame]:
    """Wide daily arrivals (date x Agmarknet market name) for mandis matched to CEDA by name,
    or None if per-mandi arrivals have not been downloaded."""
    f = ARRIVALS_DIR / "ceda_market_arrivals.csv"
    if not f.exists():
        return None
    d = pd.read_csv(f, parse_dates=["date"])
    d = d[(d["commodity"] == commodity.lower()) & (d["state"] == state)]
    if d.empty:
        return None
    ours = {}
    for m in state_panel(commodity, state).columns:
        ours.setdefault(_norm_market(m), []).append(m)
    ours = {k: v[0] for k, v in ours.items() if len(v) == 1}  # skip ambiguous keys
    d["market"] = d["ceda_market"].map(lambda n: ours.get(_norm_market(n)))
    d = d.dropna(subset=["market"])
    if d.empty:
        return None
    wide = d.pivot_table(index="date", columns="market", values="quantity_tonnes", aggfunc="sum")
    return wide.reindex(pd.date_range(wide.index.min(), wide.index.max(), freq="D"))


@lru_cache(maxsize=8)
def national_signals(commodity: str) -> pd.DataFrame:
    """All-India momentum: median over every mandi (all states in the data) of its 7/14/28-day log
    price change. Uses prices up to and including each date only."""
    d = daily_prices(commodity)
    counts = d.groupby(["state", "market"])["date"].nunique()
    keep = counts[counts >= MIN_DAYS_FOR_MARKET].index
    d = d.set_index(["state", "market"]).loc[keep].reset_index()
    wide = d.pivot_table(index="date", columns=["state", "market"], values="modal_price", aggfunc="median")
    wide = wide.reindex(pd.date_range(wide.index.min(), wide.index.max(), freq="D"))
    lp = np.log(wide.ffill(limit=7))
    return pd.DataFrame({f"nat_r{k}": (lp - lp.shift(k)).median(axis=1) for k in (7, 14, 28)})


@lru_cache(maxsize=1)
def district_centroids() -> Dict[Tuple[str, str], Tuple[float, float]]:
    """(state, district) -> (lat, lon) of the district centre, from scripts/geocode_districts.py."""
    f = DATA_DIR / "geo" / "district_centroids.csv"
    if not f.exists():
        return {}
    d = pd.read_csv(f)
    return {(r.state, r.district): (float(r.lat), float(r.lon)) for r in d.itertuples()}
