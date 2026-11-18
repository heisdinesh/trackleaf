# Mandi price forecast (Problem 5, starter scope)

Forecasts the **modal wholesale price 7 days ahead** (30 days is also available) for one crop and mandi, compares it
against the two required baselines with **WAPE** on a held-out recent period, and turns the forecast into
**HOLD / SELL_NOW / SELL_NEARBY** advice. Served with FastAPI.

Headline crop and mandi: **Tomato @ Kolar, Karnataka**. Kolar is a major tomato hub with 701 of 731 days
reported, and the data covers the July 2023 price crisis plus the 2024 spikes. Every endpoint also accepts any
other crop or market that has at least 300 reporting days.

## Run

```bash
cd forecast
uv venv .venv && uv pip install -r requirements.txt     # or: python -m venv .venv && pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --port 8010              # Swagger UI: http://localhost:8010/docs
.venv/bin/python -m scripts.evaluate tomato Kolar       # writes reports/evaluation_tomato_kolar.{md,json}
```

The web UI lives in `../web` (Next.js, `npm run dev` → http://localhost:3001). It calls this API from the browser,
so CORS allows `http://localhost:3001` by default; set `FORECAST_CORS_ORIGINS` (comma-separated) for other origins.

The default crop/mandi is trained in the background at startup. The first request for any other crop/state trains its models (a few seconds); later requests are cached.

| Endpoint | What it returns |
|---|---|
| `GET /forecast?commodity=tomato&market=Kolar&as_of=2024-10-01&horizon=7` | p50 forecast, p10–p90 range, both baselines, and the actual price for past dates |
| `GET /recommend?market=Kolar&as_of=2024-10-21&quantity_quintals=25` | Action plus plain-language advice, nearby mandi quotes, and the cost assumptions. Override `loss_per_day`, `storage_per_day` or `transport_nearby` to change them |
| `GET /explain?market=Kolar&as_of=2024-12-05&quantity_quintals=10&language=Kannada` | Farmer-friendly advice written by Gemini from the recommendation, holdout scores and backtest. Gemini never sees prices after `as_of`, and may pick a safer action than the rule if the evidence is weak. Needs `GEMINI_API_KEY` (optional `GEMINI_MODEL`, default `gemini-flash-latest`) in the environment or `forecast/.env`; returns 503 without it, and the web UI then falls back to template text |
| `GET /evaluation` | Holdout WAPE: model vs "tomorrow = today" vs "same week last year" |
| `GET /backtest` | How right or wrong the advice was, including each past price spike, in Rs/quintal |
| `GET /examples?dates=2023-07-31,2024-10-21` | Advice on real past dates and what actually happened |
| `GET /meta` | Crops, data date range, defaults and cost assumptions (used by the web form) |
| `GET /markets`, `GET /history` | Coverage per market; the cleaned daily price series |

`as_of` defaults to the last date in the data (2024-12-31). For any past date, the model used was trained only on
targets that fall before the start of that month, so past forecasts never see the future.

## Method

- **Data**: `../data/mandi_prices` (Agmarknet via data.gov.in, 2023–2024). Cleaning steps: drop duplicate uploads,
  drop zero prices, take the median across variety/grade rows per market-day, and remove entries more than 4x away
  from the 15-day rolling median (typing errors). Gaps are forward-filled for features only, up to 7 days.
  **There is no arrivals column in this dataset**, so arrivals are not used.
- **Model**: LightGBM quantile regression (p10/p50/p90) on the log price change from t to t+h. Features are
  recent returns (1–28 days), deviation from 7/30-day means, volatility, days since the last report, the price
  gap to other mandis in the same district and state, and the state-wide 7-day trend. The model is **pooled
  across all 21 usable Karnataka tomato mandis** to get more training rows.
- **Feature selection was done on a validation window (Mar–Aug 2024), before the holdout.** Seasonal features
  (day of year, last year's level), price level and weather (Open-Meteo, Kolar) all made forecasts *worse*:
  with only one prior year, they learn the July 2023 crisis as if it were a seasonal pattern. They are computed
  but excluded (`EXCLUDED_FEATURES` in `app/model.py`).
- **Baselines**: *tomorrow = today* uses the last known price as the forecast for t+h. *Same week last year*
  uses the mean of observed prices within ±3 days of (t+h − 364 days).
- **Holdout**: forecasts made from 2024-09-01 to 2024-12-31 (the most recent 4 months), using one frozen
  model trained on targets before 2024-09-01.

## Results: tomato @ Kolar (full report: `reports/evaluation_tomato_kolar.md`)

| Horizon | Scope | Model | Tomorrow = today | Same week last year |
|---|---|---|---|---|
| 7d | Kolar, holdout (n=102) | 21.9% | **20.4%** | 45.4% |
| 7d | All 21 Karnataka mandis, holdout (n=1242) | **28.2%** | 28.9% | 55.8% |
| 30d | Kolar, holdout (n=80) | 48.0% | 43.1% | **40.6%** |

**The model does not beat "tomorrow equals today" at Kolar.** It beats "same week last year" by a wide margin
and narrowly beats both baselines across all Karnataka mandis at 7 days, but on Kolar alone it is 1.5 points
worse than the naive forecast. At 30 days it loses to both baselines at Kolar. Tomato prices over a week behave
close to a random walk, and two years of data is not enough to learn much more. The p10–p90 range holds the
actual price 72% of the time (80% would be ideal), so the ranges are somewhat too narrow.

## Advice and the cost of being wrong

Rules (`app/advice.py`), for a farmer at Kolar on day t:

- **HOLD** if the expected price in 7 days, after spoilage and storage costs, beats the best sale available
  today by more than 3%.
- **SELL_NEARBY** if a same-district mandi offers more than 10% more after transport. Only its *unusual*
  premium counts. Small mandis such as Bangarpet normally report about 88% above Kolar (different grade, thin
  volumes), so that normal gap is not treated as money the farmer can collect, and the price is capped at what
  that mandi actually quoted.
- **SELL_NOW** otherwise.

The default tomato assumptions are 1.5% spoilage per day, no storage cost, and ₹120/q transport to a nearby
mandi. These are assumptions, not values from the data.

Monthly walk-forward backtest, Apr 2023 – Dec 2024 (604 trading days). Regret is the ₹/quintal lost compared
with the best of the three actions in hindsight.

- Overall: the advice picked the best action 69% of the time, with an average regret of ₹103/q. Always selling at
  Kolar would have had an average regret of ₹382/q. Almost all of that gain comes from *sell nearby*, and that
  gain cannot be verified with this data.
- **Hold vs sell-now, driven by the forecast alone: no measurable value.** The decision was right 65% of the
  time, with an average regret of ₹129/q compared with ₹126/q for never holding. Tomatoes lose about 10% over a
  week, so the forecast rarely justifies waiting.
- **Upward spikes are missed.** In 8 of 10 upward-spike windows the hold-vs-sell call was correct on 0–29% of
  days, so the model sold into rallies. Example: 8–16 June 2024, when Kolar prices rose by up to 107% within a
  week. Average regret there was ₹948/q.
- **Worst call: 2023-07-31, the peak of the crisis.** The model said HOLD at ₹9,330 (expected ₹12,068). Seven
  days later the price was ₹6,670, a loss of **₹4,026/q** compared with the best action (₹40,000 on 10 quintals).
- Falling-price windows were handled well: the hold-vs-sell call was 80–100% correct.

## Limits and next steps (full scope)

There are no arrivals data (the strongest known driver), only two years of history, and nearby-mandi prices
that are not like-for-like. Next steps: add arrivals from Agmarknet or CEDA, use longer history so seasonality
can be learned, run several mandis at once, and calibrate the quantile ranges (conformal adjustment).
