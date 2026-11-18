# Problem 5 — Mandi Price Forecasting for Horticultural Crops

Staged 2026-11-16. **Real daily price/arrival data was successfully downloaded** — the three
named sources in the hackathon doc (CEDA, data.gov.in's commodity-price resource, official
Agmarknet 2.0) all turned out to require either a real browser session or a personal API key
(see §2 below for the evidence), so the actual price time series came from a **different**,
openly-queryable data.gov.in resource covering the same underlying Agmarknet data.

## 1. Real price data — `mandi_prices/` (DONE)

- Source: data.gov.in resource `35985678-0d79-46b4-9ed6-6f13308a1d24` ("Variety-wise Daily
  Market Prices Data of Commodity", DMI/Agmarknet via data.gov.in's public Elasticsearch-backed
  API).
- Auth: used data.gov.in's own **public demo API key** (the one data.gov.in publishes on its API
  docs page for anyone to try a resource without registering — not a personal/registered key,
  no login performed, no CAPTCHA bypassed).
- Coverage: **2023-2024** (2 full years), commodities **Tomato, Onion, Potato, Banana, Mango**,
  states **Maharashtra, Karnataka, Rajasthan, Uttar Pradesh**.
- Files:
  - `mandi_prices_tomato_2023_2024.csv` (11.7 MB)
  - `mandi_prices_onion_2023_2024.csv` (12.4 MB)
  - `mandi_prices_potato_2023_2024.csv` (11.6 MB)
  - `mandi_prices_banana_2023_2024.csv` (5.0 MB)
  - `mandi_prices_mango_2023_2024.csv` (1.0 MB)
  - `mandi_prices_all_commodities_2023_2024.csv` (6.0 MB, combined) — **68,961 rows total**
- Columns: `arrival_date, state, district, market, commodity, commodity_code, variety, grade,
  min_price_rs_per_quintal, max_price_rs_per_quintal, modal_price_rs_per_quintal`.
- Rerun/extend script: `/tmp/claude-.../scratchpad/fetch_mandi_prices.py` (copy preserved —
  ask if you need it relocated into this repo) — edit `COMMODITIES`/`STATES` lists to pull more.
- License: Government of India Open Government Data; underlying source DMI, Ministry of
  Agriculture & Farmers Welfare (Agmarknet, data since 2001).

## 2. Why the three *named* sources weren't used directly

- **CEDA** (agmarknet.ceda.ashoka.edu.in) — its public dropdown API (`/api/commodities`,
  `/api/states`, `/api/districts`) is open and saved to `ceda_metadata/`, but the actual price
  endpoint (`POST /api/prices`) is driven by client-side JS state that couldn't be replicated
  with ~50 payload-shape probes; CEDA also runs a separate, properly documented Bearer-token API
  at api.ceda.ashoka.edu.in, but that needs signup.
- **data.gov.in's own commodity-price resource** (`9ef84268-d588-465a-a308-a864a43d0070`,
  the one literally named in the hackathon doc) returns HTTP 403 on its direct file path and
  rejects the public demo key with `"Key not authorised"` — this specific resource needs a
  personally-registered data.gov.in API key. (The resource actually used above, `35985678-...`,
  is a different, open resource with overlapping data.)
- **Agmarknet official** (agmarknet.gov.in, relaunched as "Agmarknet 2.0" Nov 2025) — filter
  metadata is open (saved to `agmarknet_official_metadata/`) but every price-returning endpoint
  requires solving a CAPTCHA (`"Captcha key and captcha value are required"`), confirmed by
  reverse-engineering the SPA's JS bundle. Not bypassed, per instructions.
- Reference lookup tables from both (commodity/state/district/market name↔ID mappings) are kept
  in `ceda_metadata/` and `agmarknet_official_metadata/` since they're useful regardless of
  which source you eventually script against.

## 3. Weather — `weather/` (DONE)

- Source: Open-Meteo historical archive (https://archive-api.open-meteo.com/v1/archive), free,
  no key, CC-BY 4.0 (ERA5/ERA5-Land reanalysis).
- 2 full years (2023-01-01 to 2024-12-31) of daily `temperature_2m_max/min`, `precipitation_sum`
  for 3 mandi-representative locations: Nashik (Maharashtra, onion/tomato hub), Delhi Azadpur
  (largest fruit/veg mandi in Asia), Kolar (Karnataka, tomato hub). Both `.json` and `.csv` per
  location.

## File inventory

```
05_mandi_price_forecast/
├── mandi_prices/                        (~47 MB) — real 2023-2024 price/arrival data, 5 crops x 4 states
├── ceda_metadata/                       (64 KB)  — CEDA commodity/state/district ID lookups
├── agmarknet_official_metadata/        (160 KB)  — official Agmarknet commodity/state/district/market ID lookups
└── weather/                            (148 KB)  — 2 years daily weather, 3 mandi locations
```

## What's still blocked (optional extra sources, not required — primary price data is done)

1. **CEDA's own download** — manual browser session ("Download Data" button), or sign up for
   the Bearer-token API at api.ceda.ashoka.edu.in, if you specifically want CEDA's cleaned/
   district-mapped version instead of the data.gov.in one used here.
2. **data.gov.in's `9ef84268-...` resource** — create a free account, generate a personal API
   key, then `https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070?api-key=<KEY>&format=csv&limit=10000`.
3. **Agmarknet official report download** — manual browser session to solve the CAPTCHA (max
   1-year span per query).
