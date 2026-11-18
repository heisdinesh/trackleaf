# TrackLeaf: when and where to sell your harvest

TrackLeaf helps smallholder farmers decide whether to **sell today, hold 7 days, or sell at a nearby mandi**.
It forecasts wholesale (mandi) prices 7 and 30 days ahead, turns them into plain advice in six Indian languages,
and checks with an on-site ESP32 sensor whether the produce will keep long enough to hold.

**Read [SUBMISSION.md](SUBMISSION.md) for the full write-up:** what the farmer sees, how the model works, the
held-out comparison with the required baselines, example recommendations on real past dates, and the drawbacks.

## Headline results (held-out test, Sep–Dec 2024)

| | Our model | Tomorrow = today | Same week last year |
|---|---|---|---|
| 7-day price forecast, WAPE (avg of 16 crop × state pairs) | **11.0 %** | 11.6 % | 35.6 % |
| 30-day price forecast, WAPE | **20.3 %** | 21.4 % | 33.8 % |

Following the district advice earned **+₹101 per quintal (+3.4 %)** on average over always selling at the main
mandi, across 7,266 past decisions (tomato: +₹161/q).

## What is in this repository

| Folder | What it is |
|---|---|
| [`forecast/`](forecast/) | Price forecasting and selling advice: LightGBM quantile models, evaluation scripts and reports, FastAPI service (Python) |
| [`web/`](web/) | Farmer-facing web app (Next.js), six languages |
| [`shelflife/`](shelflife/) | Remaining shelf life from storage conditions since harvest (physics + LightGBM), CLI (Python) |
| [`esp32/`](esp32/) | ESP32 storage-sensor firmware (DHT11, MQ-135, OLED), including on-device shelf-life estimation |
| [`data/`](data/) | Mandi prices 2023–24 (Agmarknet via data.gov.in), weather, arrivals, sensor logs, trained shelf-life models |
| [`service/`](service/) | Node/Express + Prisma backend scaffold |

## Run it

```bash
# 1. Price forecast API (Python 3.9+)
cd forecast
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --port 8010          # Swagger UI: http://localhost:8010/docs

# 2. Web app (Node 18+), in another terminal
cd web
cp .env.example .env && npm install && npm run dev   # http://localhost:3001

# 3. Optional: log the ESP32 sensor (board on USB), in another terminal
cd forecast
.venv/bin/python -m scripts.sensor_logger --every 5  # writes data/sensors/readings_<date>.csv

# 4. Optional: shelf-life estimate
cd shelflife
../forecast/.venv/bin/python -m shelflife estimate --crop tomato --harvested 2024-12-01T08:00 --temp 30 --hum 60
```

Optional: set `GEMINI_API_KEY` in `forecast/.env` for advice written in plain language by Gemini; without it the
app uses its built-in text. Each folder has its own README with details.

## Data sources

Mandi prices: Agmarknet via data.gov.in. Weather: Open-Meteo. Arrivals: CEDA (Ashoka University).
Map data © OpenStreetMap. See [`data/README.md`](data/README.md).
