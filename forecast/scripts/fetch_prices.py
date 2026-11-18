"""Fetch newer mandi prices from data.gov.in into data/mandi_prices/updates/.

Needs a personal data.gov.in API key (free): sign in at https://data.gov.in, open "My Account",
generate a key, then either
    export DATA_GOV_IN_API_KEY=...        or put  DATA_GOV_IN_API_KEY=...  in forecast/.env

Usage (from forecast/):
    .venv/bin/python -m scripts.fetch_prices --probe          # check the key and query format first
    .venv/bin/python -m scripts.fetch_prices                  # fetch from the day after the newest price to today
    .venv/bin/python -m scripts.fetch_prices --since 2025-01-01 --until 2025-01-31

Writes one CSV per commodity and month: updates/mandi_prices_<crop>_<YYYY-MM>.csv, with the same
columns as the 2023-2024 files. It is safe to re-run: finished days are recorded in
updates/_fetched_days.json and skipped, and the app drops duplicate rows when loading.
Restart the API afterwards so it retrains on the new data.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests

from app import data

RESOURCE = "35985678-0d79-46b4-9ed6-6f13308a1d24"  # Variety-wise Daily Market Prices (Agmarknet / DMI)
URL = f"https://api.data.gov.in/resource/{RESOURCE}"
STATES = ["Maharashtra", "Karnataka", "Rajasthan", "Uttar Pradesh"]
PAGE = 1000
STATE_FILE = data.UPDATES_DIR / "_fetched_days.json"
COLUMNS = ["arrival_date", "state", "district", "market", "commodity", "commodity_code", "variety", "grade",
           "min_price_rs_per_quintal", "max_price_rs_per_quintal", "modal_price_rs_per_quintal"]
# API field name (lower-cased, spaces/underscores removed) -> our column
FIELD_MAP = {
    "arrivaldate": "arrival_date", "state": "state", "district": "district", "market": "market",
    "commodity": "commodity", "commoditycode": "commodity_code", "variety": "variety", "grade": "grade",
    "minprice": "min_price_rs_per_quintal", "maxprice": "max_price_rs_per_quintal",
    "modalprice": "modal_price_rs_per_quintal",
}


def api_key() -> str:
    key = os.getenv("DATA_GOV_IN_API_KEY")
    env = Path(__file__).resolve().parents[1] / ".env"
    if not key and env.exists():
        for line in env.read_text().splitlines():
            if line.strip().startswith("DATA_GOV_IN_API_KEY="):
                key = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not key:
        sys.exit("Set DATA_GOV_IN_API_KEY (environment or forecast/.env). See the docstring at the top of this file.")
    return key


def query(key: str, filters: dict, offset: int = 0, limit: int = PAGE, retries: int = 4) -> dict:
    params = {"api-key": key, "format": "json", "limit": limit, "offset": offset}
    params.update({f"filters[{k}]": v for k, v in filters.items()})
    for attempt in range(retries):
        try:
            r = requests.get(URL, params=params, timeout=90)
            if r.status_code == 200:
                return r.json()
            err = f"HTTP {r.status_code}: {r.text[:200]}"
        except (requests.RequestException, ValueError) as e:
            err = str(e)
        time.sleep(2 ** attempt)
    raise RuntimeError(f"data.gov.in request failed after {retries} tries ({err})")


def normalise(records: list) -> pd.DataFrame:
    if not records:
        return pd.DataFrame(columns=COLUMNS)
    df = pd.DataFrame(records)
    df = df.rename(columns={c: FIELD_MAP[c.lower().replace("_", "").replace(" ", "")]
                            for c in df.columns if c.lower().replace("_", "").replace(" ", "") in FIELD_MAP})
    missing = [c for c in COLUMNS if c not in df.columns]
    if "arrival_date" in missing or "modal_price_rs_per_quintal" in missing:
        raise RuntimeError(f"Unexpected API fields {list(records[0])}; update FIELD_MAP in {__file__}")
    for c in missing:
        df[c] = None
    df["arrival_date"] = pd.to_datetime(df["arrival_date"], dayfirst=True, errors="coerce").dt.date
    for c in COLUMNS[-3:]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df[COLUMNS].dropna(subset=["arrival_date", "modal_price_rs_per_quintal"])


def fetch_day(key: str, state: str, day: date) -> pd.DataFrame:
    """All rows for one state and day, then keep only our five crops."""
    filters = {"State": state, "Arrival_Date": day.strftime("%d-%m-%Y")}
    first = query(key, filters)
    records = list(first.get("records", []))
    total = int(first.get("total") or 0)
    for offset in range(PAGE, total, PAGE):
        records += query(key, filters, offset=offset).get("records", [])
    df = normalise(records)
    return df[df["commodity"].str.lower().isin(data.COMMODITIES)]


def probe(key: str) -> None:
    """Try a few query shapes on a recent date and print what comes back."""
    day = (date.today() - timedelta(days=3)).strftime("%d-%m-%Y")
    shapes = {
        "state + date": {"State": "Karnataka", "Arrival_Date": day},
        "state + district + date": {"State": "Karnataka", "District": "Kolar", "Arrival_Date": day},
        "state + district + commodity": {"State": "Karnataka", "District": "Kolar", "Commodity": "Tomato"},
        "no filters": {},
    }
    for name, f in shapes.items():
        d = query(key, f, limit=3)
        recs = d.get("records", [])
        print(f"{name:30s} total={d.get('total')} count={d.get('count')} message={d.get('message')!r}")
        if recs:
            print("   fields:", list(recs[0]))
            print("   sample:", recs[0])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--probe", action="store_true", help="test the key and query shapes, fetch nothing")
    ap.add_argument("--since", type=date.fromisoformat, help="first day to fetch (default: day after newest price)")
    ap.add_argument("--until", type=date.fromisoformat, default=date.today(), help="last day (default: today)")
    ap.add_argument("--states", nargs="+", default=STATES)
    args = ap.parse_args()
    key = api_key()
    if args.probe:
        return probe(key)

    if args.since is None:
        newest = max(data.load_raw(c)["date"].max() for c in data.COMMODITIES)
        args.since = (newest + pd.Timedelta(days=1)).date()
    data.UPDATES_DIR.mkdir(parents=True, exist_ok=True)
    done = set(json.loads(STATE_FILE.read_text())) if STATE_FILE.exists() else set()
    days = [args.since + timedelta(days=i) for i in range((args.until - args.since).days + 1)]
    print(f"Fetching {len(days)} days x {len(args.states)} states ({args.since} to {args.until})")

    for i, day in enumerate(days, 1):
        frames = []
        for state in args.states:
            tag = f"{state}|{day}"
            if tag in done:
                continue
            frames.append(fetch_day(key, state, day))
            done.add(tag)
        new = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=COLUMNS)
        for crop, g in new.groupby(new["commodity"].str.lower()):
            out = data.UPDATES_DIR / f"mandi_prices_{crop}_{day:%Y-%m}.csv"
            g.to_csv(out, mode="a", header=not out.exists(), index=False)
        STATE_FILE.write_text(json.dumps(sorted(done)))  # checkpoint after every day
        print(f"  [{i}/{len(days)}] {day}: {len(new)} rows", flush=True)
    print(f"Done. Files are in {data.UPDATES_DIR}. Restart the API to retrain on the new data.")


if __name__ == "__main__":
    main()
