"""One-time: look up the centre of every district in the price data -> data/geo/district_centroids.csv.

    .venv/bin/python -m scripts.geocode_districts          # only districts not in the file yet

Uses OpenStreetMap Nominatim (https://nominatim.org, 1 request/second, data (c) OpenStreetMap
contributors, ODbL) with district and state names only. The web app uses this table to find the
farmer's nearest district on the device, so no location ever leaves the phone.
"""
from __future__ import annotations

import time

import pandas as pd
import requests

from app import data

OUT = data.DATA_DIR / "geo" / "district_centroids.csv"
URL = "https://nominatim.openstreetmap.org/search"
HEADERS = {"User-Agent": "mandi-forecast-geocoder/1.0"}

# Agmarknet district names that OpenStreetMap knows under another name.
ALIASES = {
    ("Karnataka", "Bangalore"): "Bengaluru Urban",
    ("Karnataka", "Belgaum"): "Belagavi",
    ("Karnataka", "Bellary"): "Ballari",
    ("Karnataka", "Bijapur"): "Vijayapura",
    ("Karnataka", "Gulbarga"): "Kalaburagi",
    ("Karnataka", "Mysore"): "Mysuru",
    ("Karnataka", "Shimoga"): "Shivamogga",
    ("Karnataka", "Tumkur"): "Tumakuru",
    ("Karnataka", "Chikmagalur"): "Chikkamagaluru",
    ("Karnataka", "Chamrajnagar"): "Chamarajanagar",
    ("Karnataka", "Madikeri(Kodagu)"): "Kodagu",
    ("Maharashtra", "Ahmednagar"): "Ahilyanagar",
    ("Maharashtra", "Aurangabad"): "Chhatrapati Sambhajinagar",
    ("Maharashtra", "Osmanabad"): "Dharashiv",
    ("Uttar Pradesh", "Allahabad"): "Prayagraj",
    ("Uttar Pradesh", "Faizabad"): "Ayodhya",
    ("Karnataka", "Karwar(Uttar Kannad)"): "Uttara Kannada",
    ("Karnataka", "Mangalore(Dakshin Kannad)"): "Dakshina Kannada",
    ("Maharashtra", "Amarawati"): "Amravati",
    ("Maharashtra", "Chattrapati Sambhajinagar"): "Chhatrapati Sambhajinagar",
    ("Maharashtra", "Dharashiv(Usmanabad)"): "Dharashiv",
    ("Rajasthan", "Jaipur Rural"): "Jaipur",
    ("Rajasthan", "Jhunjunu"): "Jhunjhunu",
    ("Rajasthan", "Rajasamand"): "Rajsamand",
    ("Rajasthan", "Swai Madhopur"): "Sawai Madhopur",
    ("Uttar Pradesh", "Ambedkarnagar"): "Ambedkar Nagar",
    ("Uttar Pradesh", "Bhadohi(Sant Ravi Nagar)"): "Bhadohi",
    ("Uttar Pradesh", "Farukhabad"): "Farrukhabad",
    ("Uttar Pradesh", "Kannuj"): "Kannauj",
    ("Uttar Pradesh", "Khiri (Lakhimpur)"): "Lakhimpur Kheri",
    ("Uttar Pradesh", "Mau(Maunathbhanjan)"): "Mau",
    ("Uttar Pradesh", "Pillibhit"): "Pilibhit",
}


def lookup(district: str, state: str) -> dict | None:
    name = ALIASES.get((state, district), district)
    for q in (f"{name} district, {state}, India", f"{name}, {state}, India"):
        r = requests.get(URL, params={"q": q, "format": "json", "limit": 5, "countrycodes": "in"},
                         headers=HEADERS, timeout=30)
        time.sleep(1.1)
        r.raise_for_status()
        hits = [h for h in r.json() if state.lower() in h.get("display_name", "").lower()]
        if hits:
            # Prefer an administrative district boundary over a town of the same name.
            hits.sort(key=lambda h: (h.get("addresstype") != "state_district", -float(h.get("importance", 0))))
            h = hits[0]
            return {"lat": round(float(h["lat"]), 5), "lon": round(float(h["lon"]), 5),
                    "osm_name": h["display_name"], "osm_type": h.get("addresstype"), "query": q}
    return None


def main():
    pairs = set()
    for c in data.COMMODITIES:
        d = data.daily_prices(c)
        pairs |= set(map(tuple, d[["state", "district"]].drop_duplicates().values))
    done = pd.read_csv(OUT) if OUT.exists() else pd.DataFrame(columns=["state", "district"])
    have = set(zip(done["state"], done["district"]))
    todo = sorted(pairs - have)
    print(f"{len(pairs)} districts, {len(todo)} to look up")
    rows, missing = [], []
    for state, district in todo:
        hit = lookup(district, state)
        if hit:
            rows.append({"state": state, "district": district, **hit})
            print(f"  {state:14s} {district:24s} {hit['lat']:.3f},{hit['lon']:.3f}  {hit['osm_type']}", flush=True)
        else:
            missing.append((state, district))
            print(f"  {state:14s} {district:24s} NOT FOUND", flush=True)
    out = pd.concat([done, pd.DataFrame(rows)], ignore_index=True).sort_values(["state", "district"])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"wrote {OUT}: {len(out)} districts; not found: {missing}")


if __name__ == "__main__":
    main()
