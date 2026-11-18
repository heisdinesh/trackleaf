# Problem 5 plan: Mandi price forecasting + live data + storage sensors

Goal: win on **forecast accuracy** (WAPE, 7d and 30d), beat both required baselines honestly,
keep data fresh automatically (every 3 hours), and use the ESP32 sensors to make the
hold/sell advice measurable instead of assumed.

---

## 0. Where we are today

Already built (in `forecast/`, `web/`, `data/`):

- FastAPI service: `/forecast`, `/recommend`, `/explain` (Gemini), `/evaluation`, `/backtest`, `/examples`.
- LightGBM quantile model (p10/p50/p90) on log price change, pooled over all mandis in a state.
- Both baselines, WAPE on a held-out last-4-months window, walk-forward advice backtest with
  spike analysis and ₹ cost of wrong advice.
- Next.js UI with chart, advice card, nearby mandis, track record.
- ESP32 with MQ-135 (gas), DHT11 (temp/humidity) and OLED, working (`esp32/`).

Current honest results (tomato @ Kolar, holdout Sep–Dec 2024):

| Horizon | Model | Tomorrow = today | Same week last year |
|---|---|---|---|
| 7d Kolar | 21.9% | **20.4%** | 45.4% |
| 7d all 21 Karnataka mandis | **28.2%** | 28.9% | 55.8% |
| 30d Kolar | 48.0% | 43.1% | **40.6%** |

**Gaps that block winning:**

1. **Data stops at 2024-12-31**, and only covers 2 years. Seasonality can't be learned from one prior year.
2. **No arrivals data**, which is the strongest known price driver.
3. Model **loses to "tomorrow = today" at Kolar 7d** and to both baselines at 30d.
4. p10–p90 range covers 72% of actuals (target 80%), so ranges are too narrow.
5. Fresh-data fetcher exists (`scripts/fetch_prices.py`) but needs a personal data.gov.in key.
   The public demo key is currently rate-limited (HTTP 429, checked 2026-11-17).
6. Sensors aren't connected to anything yet.

---

## 1. How we win on accuracy (priority order)

Each step is kept **only if it improves WAPE on the validation window**. The final holdout is
touched once, at the end.

### 1.1 Evaluation protocol (do first, freeze it)

- **Final holdout:** the most recent 4 complete months once fresh data is in
  (e.g. Jul–Oct 2026), plus Nov 2026 as a live check. Never used for tuning.
- **Validation:** rolling-origin, 6 monthly folds before the holdout. All feature, model and
  ensemble choices are made here.
- **Metrics:** WAPE (primary) for 7d and 30d, per mandi and pooled; also directional accuracy
  (up/down), p10–p90 coverage and pinball loss for the ranges.
- **One command** produces the leaderboard: `scripts/evaluate.py --all` → every crop × mandi ×
  horizon vs both baselines. The report says plainly where we lose.

### 1.2 More history (biggest single lever)

- Backfill **2015 → today** for the 5 crops, from CEDA (cleaned, has **arrivals**, district
  mapping) or the data.gov.in key. With 10 years, "same week last year" turns into a
  multi-year seasonal profile, and the seasonal features that hurt today (they memorised the
  July 2023 crisis) start to help.
- Widen states: add Andhra Pradesh, Madhya Pradesh, Gujarat, Delhi (Azadpur), Tamil Nadu,
  because tomato and onion flow across state lines and big terminal markets lead the others.

### 1.3 Arrivals features

- Arrivals vs the same week's multi-year norm (supply shock), 7/14-day arrival trend,
  state-wide and national arrivals, and arrivals at the main source mandis (e.g. Kolar,
  Lasalgaon, Agra).
- Expected to help most at 7d during spikes, which is exactly where the current model fails.

### 1.4 Better features

- **Cross-market lead-lag:** returns of hub mandis and the national median, lagged 1–7 days.
- **Seasonal profile:** median log price for this week-of-year across all past years, minus today's
  level (robust to one bad year).
- **Weather where the crop grows, not where it's sold:** rainfall anomaly, heat days and
  excess-rain days over 2–8 weeks, for the main growing districts per crop. For the 7d horizon,
  use the **Open-Meteo 16-day forecast**.
- **Calendar and policy:** festivals (Diwali, Ganesh, Eid), monsoon onset, and onion export
  bans / minimum export prices as dated events.

### 1.5 Model and ensemble

- Keep direct per-horizon LightGBM quantile models on log change. Pool across crops and states
  with crop/state as categories (more rows).
- Add statistical candidates (ETS / Theta via `statsforecast`) and the two baselines.
- **Shrink toward naive:** `forecast = today × exp(w × predicted_log_change)`, with `w` tuned per
  crop × horizon on validation. If the model has no edge, `w → 0` and we tie the naive instead of
  losing to it.
- **Stacked ensemble:** a weighted blend of {naive, multi-year seasonal, LightGBM, ETS}, with weights
  per crop × horizon from validation. For 30d this lets the seasonal component carry more weight.
- Tune with Optuna on the rolling folds; average 3–5 seeds.

### 1.6 Calibrated ranges

- Conformalised quantile regression on validation residuals, per crop × horizon, so p10–p90
  actually holds about 80%. Report coverage per crop.

### 1.7 Pick headline pairs honestly

- Run the leaderboard on validation, choose headline crop × mandi pairs where data is dense
  (≥ 85% reporting days), then report **their holdout** results. Pairs are not chosen by holdout
  score.
- Expected to be easier than tomato: **onion @ Lasalgaon/Pune** and **potato @ Agra** (storable,
  slower-moving, strong arrival signal). Tomato stays as the "hard case" with honest numbers.

---

## 2. Fresh data pipeline (every 3 hours)

```
 data.gov.in (key) ─┐                              ┌─ /forecast /recommend (FastAPI)
 CEDA API (key)  ───┼─► fetch job ─► Postgres ─────┼─ retrain job (nightly)
 Open-Meteo      ───┘   every 3h     (raw, clean,  └─ web dashboard (Next.js)
 ESP32 sensors ─────► service API ─►  forecasts,
                       every 60s      sensors)
```

**Fetch job (every 3 hours, 06:00–23:00 IST):**
- Pull today and the **last 7 days** for all crops and states, because Agmarknet entries
  arrive late and get corrected.
- Upsert keyed by (date, state, market, variety, grade). Keep raw rows; cleaning is a view or job.
- Pull the Open-Meteo forecast and the last 7 days of observations for each growing district.
- Log each run: rows added, mandis reporting today, failures.

**Data quality checks (after each fetch):** no rows today (alert), price > 4× the 15-day median
(flag, don't drop silently), duplicate uploads, market name changes.

**Retrain (nightly, 02:00):** refit on all data, rebuild calibration, precompute 7d and 30d
forecasts plus advice for every pair, and store them so the API reads them instantly. After
each 3-hourly fetch, re-run inference only (fast), so forecasts use the newest price.

**Storage:** one Postgres (the `service/` Prisma setup is already there) with tables
`mandi_price_raw`, `mandi_price_daily`, `arrivals_daily`, `weather_daily`, `forecast`,
`recommendation`, `sensor_device`, `sensor_reading`, `job_run`.

**Where it runs:**
- Local/demo: APScheduler inside the FastAPI app (or `launchd`).
- Deployed: Cloud Run service + Cloud Run jobs triggered by Cloud Scheduler.

**Freshness in the UI:** show "prices updated 2h ago, 214 mandis reported today" on every page.

---

## 3. Sensors: measured storage loss, not assumed

What they add: the hold decision currently assumes tomatoes lose 1.5%/day. The sensors
measure the actual storage conditions where the produce is kept.

- **Temperature/humidity → spoilage rate:** adjust `loss_per_day` using a Q10 rule (loss roughly
  doubles per +10 °C), plus a humidity penalty outside the crop's safe band. A warm, humid
  store pushes the advice toward SELL_NOW.
- **MQ-135 gas rise → ripening/rot alert:** compare against that device's clean-air baseline
  (relative change, not ppm, since MQ-135 isn't calibrated for ethylene). A sustained rise
  overrides HOLD with "produce is ripening/spoiling, sell now".
- **What this does not do:** sensors don't improve price WAPE. They improve the advice and its
  cost-of-wrong estimate. Say this clearly in the submission.

**Firmware (ESP32):**
- Wi-Fi + NTP time; POST readings every 60s to `service` `/api/sensors/readings` with a
  per-device key; buffer readings in flash when offline and resend later.
- OLED pages rotate: (1) temp/humidity/gas, (2) **today's advice for the configured crop and
  mandi** (e.g. "Tomato Kolar ₹1,840 → HOLD 7d"), fetched from `/recommend` every 3 hours.
- Calibrate MQ-135 after a 24–48h burn-in; store its baseline per device.
- Optional upgrade: SHT40 instead of DHT11 (±0.2 °C vs ±2 °C) if you have one.

**Backend and UI:** Prisma models for devices and readings, a sensor panel in the web app,
and `/recommend?device_id=...` using measured loss instead of the default assumption.

---

## 4. Deliverables for submission

1. **Notebook** (`forecast/notebooks/submission.ipynb`): data, cleaning, features, model,
   validation, then the holdout table vs both baselines (7d and 30d, several mandis), and an
   honest list of where we lose.
2. **Spike analysis:** for each past spike, what we advised, what happened and the ₹/quintal
   cost of being wrong (already built; re-run on the new data).
3. **Example recommendations on real past dates** with outcomes (already built; refresh).
4. **Live app:** fresh prices, forecasts with ranges, advice, freshness badge, sensor panel.
5. **Architecture diagram + README.**

---

## 5. Order of work

| Step | Work | Est. | Depends on |
|---|---|---|---|
| 1 | Get API keys (data.gov.in, CEDA) and confirm 2025–26 data is available | 0.5 day | **you** |
| 2 | Postgres schema + fetch job + 3-hourly scheduler + quality checks | 1 day | 1 |
| 3 | Backfill 2015 → today with arrivals, more states | 1 day (mostly download time) | 1 |
| 4 | Freeze evaluation protocol + `evaluate --all` leaderboard | 0.5 day | 3 |
| 5 | Arrivals, lead-lag, seasonal-profile, weather features | 1.5 days | 3, 4 |
| 6 | Ensemble + shrink-to-naive + conformal ranges + tuning | 1.5 days | 5 |
| 7 | Sensor firmware (Wi-Fi, POST, OLED advice page) + service endpoints | 1 day | can run in parallel with 3–6 |
| 8 | Sensor-adjusted spoilage in advice + UI panel | 0.5 day | 6, 7 |
| 9 | Final holdout run, notebook, spike report, examples, README | 1 day | 6 |

About 8–9 working days in total. Steps 2–3 and 7 can run in parallel. If time is short,
cut in this order: 30d tuning → weather → extra states. Never cut 1.1 or 1.7, since they are
what makes the accuracy claims credible.

---

## 6. Needed from you

1. **data.gov.in personal API key** (free, about 5 minutes): data.gov.in → sign in → My Account → API key.
   Put it in `forecast/.env` as `DATA_GOV_IN_API_KEY=...`.
2. **CEDA API signup** at api.ceda.ashoka.edu.in for long history plus arrivals. If that fails,
   the fallback is a manual Agmarknet 2.0 report download (needs a CAPTCHA, one year per query).
3. **Submission deadline and exact judging rules:** is accuracy scored by the organisers on their
   own hidden period, or on ours? Which crop/mandi, if fixed?
4. **Wi-Fi details for the ESP32,** and whether the sensors will sit in a real store or a demo box.

## 7. Risks

- **The data source could stop updating or rate-limit us:** keep both data.gov.in resources and
  CEDA as fallbacks, and back off politely.
- **Tomato may stay near a random walk at 7d:** shrink-to-naive guarantees we tie instead of
  losing, and onion/potato are likely the headline wins. Report it honestly either way.
- **Arrivals may be unobtainable without manual download:** the plan still works with longer
  history and cross-market features. Arrivals are the biggest single upside.
- **Sensor readings are noisy and uncalibrated:** use relative change vs each device's baseline
  and long-window averages. Never present raw MQ-135 values as ppm.
