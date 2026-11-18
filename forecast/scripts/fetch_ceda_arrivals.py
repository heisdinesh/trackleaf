"""Fetch daily arrivals (quantity, tonnes) from the CEDA Agmarknet API into data/arrivals/.

Needs CEDA_API_KEY (environment or forecast/.env); register at https://api.ceda.ashoka.edu.in.
CEDA allows only 40 requests per hour per key, so every response is cached in data/arrivals/cache/
and the script paces itself; it is safe to stop and re-run, finished requests are not repeated.

Usage (from forecast/):
    .venv/bin/python -m scripts.fetch_ceda_arrivals --level state      # 1 request per crop x state (20)
    .venv/bin/python -m scripts.fetch_ceda_arrivals --level district   # per mandi; ~2 requests per
                                                                       # district x crop, takes hours
Options: --since/--until (default 2022-01-01 .. 2024-12-31), --crops tomato onion ...

Writes
    data/arrivals/ceda_state_arrivals.csv      date, state, commodity, quantity_tonnes
    data/arrivals/ceda_market_arrivals.csv     date, state, commodity, ceda_district, market_id,
                                               ceda_market, quantity_tonnes
District mode only queries districts that contain a mandi the model uses (>= MIN_DAYS_FOR_MARKET
reporting days). app/data.py maps CEDA names to the Agmarknet names in the price files.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

from app import data

API = "https://api.ceda.ashoka.edu.in/v1/agmarknet"
STATES = ["Karnataka", "Maharashtra", "Rajasthan", "Uttar Pradesh"]
MIN_GAP_S = 3600 / 38  # stay just under 40 requests/hour
CACHE = data.ARRIVALS_DIR / "cache"


def api_key() -> str:
    key = os.getenv("CEDA_API_KEY")
    env = Path(__file__).resolve().parents[1] / ".env"
    if not key and env.exists():
        for line in env.read_text().splitlines():
            if line.strip().startswith("CEDA_API_KEY="):
                key = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not key:
        sys.exit("Set CEDA_API_KEY (environment or forecast/.env).")
    return key


def norm(name: str) -> str:
    """Loose district/market key: lower-case letters only, common suffixes dropped."""
    s = re.sub(r"\(.*?\)", "", str(name).lower())
    s = re.sub(r"\b(apmc|mandi|market|yard|f&v|urban|rural|district)\b", "", s)
    return re.sub(r"[^a-z]", "", s)


class Client:
    def __init__(self, key: str):
        self.s = requests.Session()
        self.s.headers.update({"Authorization": f"Bearer {key}"})
        self.last = 0.0
        self.calls = 0

    def call(self, method: str, path: str, body: dict | None = None) -> list:
        CACHE.mkdir(parents=True, exist_ok=True)
        tag = hashlib.sha1(json.dumps([method, path, body], sort_keys=True).encode()).hexdigest()[:16]
        f = CACHE / f"{path}_{tag}.json"
        if f.exists():
            return json.loads(f.read_text())
        while True:
            wait = self.last + MIN_GAP_S - time.time()
            if wait > 0:
                time.sleep(wait)
            self.last = time.time()
            self.calls += 1
            r = self.s.request(method, f"{API}/{path}", json=body, timeout=180)
            if r.status_code == 429:
                retry = int(r.headers.get("Retry-After", "600"))
                print(f"  rate limited, sleeping {retry} s", flush=True)
                time.sleep(retry + 5)
                continue
            if r.status_code != 200:
                raise RuntimeError(f"CEDA {path} HTTP {r.status_code}: {r.text[:200]}")
            out = r.json().get("output", {}).get("data") or []
            f.write_text(json.dumps(out))
            return out


def fetch_state(cl, commodities, geo, crops, since, until) -> pd.DataFrame:
    states = geo.drop_duplicates("census_state_id")
    parts = []
    for crop in crops:
        for st in states.itertuples():
            rows = cl.call("POST", "quantities", {"commodity_id": commodities[crop],
                                                  "state_id": int(st.census_state_id),
                                                  "from_date": since, "to_date": until})
            if rows:
                df = pd.DataFrame(rows)[["date", "quantity"]]
                df["state"], df["commodity"] = st.census_state_name, crop
                parts.append(df)
            print(f"  state  {crop:7s} {st.census_state_name:14s} {len(rows):5d} days", flush=True)
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def wanted_districts(crop: str, geo: pd.DataFrame) -> pd.DataFrame:
    """CEDA census districts that contain a mandi the model uses for this crop."""
    d = data.daily_prices(crop)
    d = d[d["state"].isin(STATES)]
    days = d.groupby(["state", "district", "market"])["date"].nunique()
    used = days[days >= data.MIN_DAYS_FOR_MARKET].reset_index()
    keys = {(r.state, norm(r.district)) for r in used.itertuples()}
    g = geo.assign(k=geo["census_district_name"].map(norm))
    hit = g[[(s, k) in keys for s, k in zip(g["census_state_name"], g["k"])]]
    missing = keys - set(zip(hit["census_state_name"], hit["k"]))
    if missing:
        print(f"  {crop}: no CEDA district match for {sorted(missing)}")
    return hit


def fetch_districts(cl, commodities, geo, crops, since, until) -> pd.DataFrame:
    parts = []
    for crop in crops:
        dists = wanted_districts(crop, geo)
        print(f"  district {crop}: {len(dists)} districts (~{2 * len(dists)} requests)", flush=True)
        for row in dists.itertuples():
            base = {"commodity_id": commodities[crop], "state_id": int(row.census_state_id),
                    "district_id": int(row.census_district_id), "from_date": since, "to_date": until}
            q = cl.call("POST", "quantities", base)
            if not q:
                continue
            names = {m["market_id"]: m["market_name"]
                     for m in cl.call("POST", "markets", {**base, "indicator": "quantity"})}
            df = pd.DataFrame(q)[["date", "market_id", "quantity"]]
            df["state"], df["commodity"] = row.census_state_name, crop
            df["ceda_district"] = row.census_district_name
            df["ceda_market"] = df["market_id"].map(names)
            parts.append(df)
            print(f"    {crop:7s} {row.census_state_name:14s} {row.census_district_name:22s} "
                  f"{df['market_id'].nunique():2d} mandis", flush=True)
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def finish(df: pd.DataFrame, path: Path, cols: list):
    df = df.rename(columns={"quantity": "quantity_tonnes"})
    df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None).dt.date
    df[cols].sort_values(cols[:3]).to_csv(path, index=False)
    print(f"wrote {path} ({len(df)} rows)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--level", choices=["state", "district"], default="state")
    ap.add_argument("--since", default="2022-01-01")
    ap.add_argument("--until", default="2024-12-31")
    ap.add_argument("--crops", nargs="*", default=data.COMMODITIES)
    args = ap.parse_args()

    cl = Client(api_key())
    commodities = {c["commodity_name"].lower(): c["commodity_id"] for c in cl.call("GET", "commodities")}
    geo = pd.DataFrame(cl.call("GET", "geographies"))
    geo = geo[geo["census_state_name"].isin(STATES)]
    data.ARRIVALS_DIR.mkdir(parents=True, exist_ok=True)

    if args.level == "state":
        df = fetch_state(cl, commodities, geo, args.crops, args.since, args.until)
        finish(df, data.ARRIVALS_DIR / "ceda_state_arrivals.csv",
               ["date", "state", "commodity", "quantity_tonnes"])
    else:
        df = fetch_districts(cl, commodities, geo, args.crops, args.since, args.until)
        finish(df, data.ARRIVALS_DIR / "ceda_market_arrivals.csv",
               ["date", "state", "commodity", "ceda_district", "market_id", "ceda_market", "quantity_tonnes"])
    print(f"{cl.calls} API requests this run")


if __name__ == "__main__":
    main()
