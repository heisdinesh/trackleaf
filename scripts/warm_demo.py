"""Pre-load the demo so nothing is slow live (first request for a crop x state trains its models).

    .venv/bin/python -m scripts.warm_demo                  # API at http://localhost:8010
Run it again after every API restart.
"""
from __future__ import annotations

import sys
import time

import requests

API = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8010"
PLANS = [
    {"commodity": "tomato", "state": "Karnataka", "district": "Kolar", "as_of": "2023-07-27"},
    {"commodity": "tomato", "state": "Karnataka", "district": "Kolar", "as_of": "2024-10-01"},
    {"commodity": "tomato", "state": "Karnataka", "district": "Kolar", "as_of": "2024-10-01", "harvested": "2024-09-26"},
    {"commodity": "tomato", "state": "Karnataka", "district": "Kolar", "as_of": "2024-11-29"},
    {"commodity": "onion", "state": "Karnataka", "district": "Bangalore", "as_of": "2024-08-20"},
    {"commodity": "tomato", "state": "Karnataka", "district": "Kolar"},
    # /shelf-life page (fetches and caches Open-Meteo archive weather for the district)
    {"commodity": "tomato", "state": "Karnataka", "district": "Kolar", "as_of": "2024-10-01", "shelf_life": "true"},
    {"commodity": "tomato", "state": "Karnataka", "district": "Kolar", "as_of": "2024-10-01", "shelf_life": "true",
     "storage": "cold_room"},
    {"commodity": "tomato", "state": "Karnataka", "district": "Kolar", "as_of": "2024-10-01", "shelf_life": "true",
     "storage": "open"},
]
DETAILS = [("tomato", "Karnataka", m) for m in ("Kolar", "Chickkaballapura", "Srinivasapur")] + \
          [("onion", "Karnataka", "Bangalore")]

t0 = time.time()
for crop in ("tomato", "onion", "potato", "banana", "mango"):
    requests.get(f"{API}/districts", params={"commodity": crop}, timeout=300).raise_for_status()
for p in PLANS:
    r = requests.get(f"{API}/district_plan", params={**p, "quantity_quintals": 10}, timeout=300)
    j = r.json()
    print(f"{r.status_code} {p.get('as_of', 'latest'):10s} {p['commodity']:6s} {p['district']:9s} -> "
          f"{j.get('action')} {j.get('market')}  right={(j.get('outcome') or {}).get('right')}")
for crop, state, market in DETAILS:
    for path in ("evaluation", "backtest"):
        r = requests.get(f"{API}/{path}", params={"commodity": crop, "state": state, "market": market}, timeout=600)
        print(f"{r.status_code} {path:10s} {crop} {market}")
print(f"warm in {time.time() - t0:.0f} s")
