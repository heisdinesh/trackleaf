# Mandi price forecasting and selling advice

Three parts: **(1)** what a farmer gets, **(2)** how the forecast is built and how it compares with the two
required baselines on a held-out period, with example recommendations on real past dates, and **(3)** the
drawbacks, and how shelf life is estimated from on-site hardware rather than an external service.

Everything here is reproducible from this repository; the commands are in Part 2.

---

## Part 1: The farmer's view: what they get

**The question we answer:** *"I have 10 quintals of tomato. Should I sell today, wait a week, or take it to
another mandi? And where?"* Wholesale prices can swing 30 % in a week; one wrong call can cost a month's income.

**What the farmer does (one screen, in their language):**
1. Opens the app; it finds their **district from the phone's location** (or they pick it).
2. Picks the **crop**, the **harvest date** and the **quantity**.
3. Presses **Get selling advice**.

**What they get back:**

| They see | Example (Kolar district, tomato, 1 Oct 2024) |
|---|---|
| **Where and when to sell** | "✅ Sell today at **Chickkaballapura**" |
| **Why, in plain words** | "Best realistic price in Kolar today: ₹2,813 per quintal. Waiting 7 days is not expected to pay more after spoilage." |
| **Money for their quantity** | "You can expect roughly **₹28,134** for your 10 quintals" |
| **A warning when a quote may not be real** | "📞 Chickkaballapura usually quotes higher than Kolar. Phone a trader to confirm today's rate before you travel." |
| **The risk of being wrong, upfront** | "Note: if the price rises to ₹3,775, you would miss about ₹5,650. Chance of that: about 3 in 10." |
| **Every mandi in the district** | Today's realistic price and the likely price in 7 days (after spoilage) for all 7 Kolar mandis |
| **Whether the produce will keep** | "Harvested 5 days ago: tomato keeps about 10 days, so holding 7 more days is not advised." |

**What makes it trustworthy for a farmer:**
- **Six languages:** English, हिन्दी, ಕನ್ನಡ, తెలుగు, தமிழ், मराठी (every label, sentence and warning).
- **No inflated quotes:** small mandis that habitually quote above the main mandi (different grade, tiny
  volumes) are discounted by their usual gap; the advice never assumes more than the mandi actually quoted.
- **Honest about risk:** every recommendation shows its chance of being wrong and what that would cost.
- **Privacy:** the location is rounded to about 1 km, used only to find the district, and kept on the phone.

**What it is worth (back-test on 7,266 decisions the model never saw, 69 districts, Sep–Dec 2024):**

| | Avg ₹ per quintal received | vs selling at the main mandi | Picked the best option |
|---|---|---|---|
| Always sell today at the district's main mandi | 2,954 | – | 47 % |
| **Our district plan** | **3,055** | **+₹101 (+3.4 %)** | **81 %** |

By crop: tomato **+₹161/q**, onion **+₹110/q**, potato **+₹63/q**, banana **+₹28/q**. For a 10-quintal
tomato sale that is about **₹1,600 more**, on average, per sale.

---

## Part 2: The model, held-out comparison and real examples

### 2.1 Data

- **Prices:** Agmarknet (via data.gov.in), daily modal price per mandi, **Jan 2023 – Dec 2024**,
  5 crops (tomato, onion, potato, banana, mango) × 4 states (Karnataka, Maharashtra, Rajasthan, Uttar Pradesh):
  **528,236 raw rows → 842 mandi × crop series** with at least 300 reporting days.
- **Cleaning:** duplicate uploads and zero prices dropped; median across variety/grade per mandi-day; entries
  more than 4× away from the 15-day rolling median removed (typing errors); gaps filled for inputs only, up to 7 days.
- **Also tested (and rejected on validation, see 2.5):** daily weather (Open-Meteo), state-wide arrivals
  (CEDA, 2022–2024), all-India price momentum.

### 2.2 Model

- **One model per crop × state, pooled over all its mandis** (pooling beat single-mandi models; see 2.5).
- **LightGBM quantile regression** (p10 / p50 / p90) on the **log price change** from today to 7 or 30 days
  ahead, so each forecast comes with a likely range.
- **Inputs:** recent price changes (1–28 days), distance from 7/30-day averages, volatility, days since the
  last report, the gap to other mandis in the same district and state, and the state-wide 7-day trend.
- **Blend with the baselines** for each crop and horizon: forecast = today's price, moved by a weight × the
  model's change and a weight × the gap to the same week last year. The weights were chosen on validation; at
  30 days they let tomato lean on last year's seasonal pattern.
- **Advice:** for every mandi in the district, compare *sell today* (realistic price) with *hold 7 days*
  (forecast after spoilage and storage cost); recommend the best, with its cost of being wrong.

### 2.3 Held-out conditions (how the comparison was kept honest)

| | Period | Used for |
|---|---|---|
| Training | Jan 2023 → targets before **1 Sep 2024** | Fitting the model (no outcome after August is seen) |
| Validation | **Mar – Aug 2024** | **Every choice:** inputs, blend weights, holding rule, model type, whether to calibrate ranges |
| **Held-out test** | **Forecasts made 1 Sep – 24 Dec 2024** (7 days) / 1 Sep – 1 Dec 2024 (30 days), the **most recent months** | **Only reporting.** Nothing was tuned on it |

- **Baselines (as required):** *tomorrow = today* (last known price) and *same week last year* (average of
  observed prices within ±3 days of the target date minus 364 days).
- **Metric:** WAPE = Σ|actual − forecast| / Σ actual (lower is better), on the same rows for all methods.
- **Scale of the test:** **68,832** 7-day forecasts and **54,225** 30-day forecasts across **826 mandis**.
- **Advice back-tests** use monthly re-training: each month is predicted by a model trained only on data before
  that month, as if the farmer used the app live.

### 2.4 Results on the held-out period

**Average over the 16 crop × state pairs:**

| Horizon | **Our model** | Tomorrow = today | Same week last year | Pairs where model beats "tomorrow = today" | Actual price inside p10–p90 |
|---|---|---|---|---|---|
| **7 days** | **11.0 %** | 11.6 % | 35.6 % | **15 of 16** | ~79 % |
| **30 days** | **20.3 %** | 21.4 % | 33.8 % | 7 of 16 | ~80 % |

**Per crop × state, 7 days ahead (held-out WAPE, lower is better):**

| Crop | State | Mandis | Forecasts | **Model** | Tomorrow = today | Same week last yr |
|---|---|---|---|---|---|---|
| Banana | Uttar Pradesh | 78 | 6,442 | **3.2 %** | 3.2 % | 11.7 % |
| Potato | Uttar Pradesh | 179 | 15,636 | **3.6 %** | 4.0 % | 52.7 % |
| Onion | Uttar Pradesh | 165 | 14,296 | **5.6 %** | 6.0 % | 29.4 % |
| Banana | Maharashtra | 4 | 379 | 5.9 % | **5.7 %** | 19.0 % |
| Potato | Maharashtra | 25 | 2,026 | **7.2 %** | 7.5 % | 43.9 % |
| Mango | Rajasthan | 1 | 21 | **7.8 %** | 9.8 % | 12.8 % |
| Potato | Rajasthan | 26 | 2,049 | **8.3 %** | 8.6 % | 50.4 % |
| Banana | Rajasthan | 8 | 530 | **9.1 %** | 9.8 % | 13.1 % |
| Potato | Karnataka | 11 | 596 | **9.4 %** | 9.9 % | 31.8 % |
| Onion | Rajasthan | 27 | 2,032 | **9.7 %** | 9.9 % | 32.9 % |
| **Tomato** | **Uttar Pradesh** | 161 | 14,324 | **9.8 %** | 12.1 % | 51.3 % |
| Onion | Karnataka | 11 | 603 | **14.1 %** | 14.6 % | 29.4 % |
| Onion | Maharashtra | 46 | 3,567 | **14.8 %** | 14.9 % | 30.9 % |
| Tomato | Rajasthan | 27 | 2,005 | **14.9 %** | 15.8 % | 49.4 % |
| Tomato | Maharashtra | 36 | 3,030 | **25.0 %** | 25.5 % | 55.2 % |
| Tomato | Karnataka | 21 | 1,296 | **27.8 %** | 28.5 % | 55.8 % |

**Per crop × state, 30 days ahead:** tomato is where the model helps most. Tomato **Maharashtra 40.4 % vs
47.7 %**, **Uttar Pradesh 29.4 % vs 35.6 %**, **Karnataka 48.9 % vs 53.1 %**, **Rajasthan 30.1 % vs 33.8 %**.
Potato and banana tie "tomorrow = today". **Onion loses** (e.g. Maharashtra 33.9 % vs 26.6 %), see Part 3.

**Where the error is low and the model clearly earns its keep.** These are mandis whose price moves a lot
(so "tomorrow = today" is ≥ 10 % off), where the model cuts the error the most:

| Horizon | Mandi (crop) | Forecasts | **Model** | Tomorrow = today | Error cut |
|---|---|---|---|---|---|
| 7 days | Badayoun, UP (tomato) | 105 | **6.0 %** | 11.1 % | −46 % |
| 7 days | Pilibhit, UP (tomato) | 115 | **6.1 %** | 11.0 % | −45 % |
| 7 days | Vishalpur, UP (tomato) | 111 | **6.1 %** | 10.9 % | −44 % |
| 7 days | Shahjahanpur, UP (tomato) | 84 | **6.2 %** | 11.2 % | −45 % |
| 7 days | Sandila, UP (tomato) | 113 | **6.4 %** | 10.4 % | −38 % |
| 30 days | Hasanpur, UP (tomato) | 57 | **14.0 %** | 27.6 % | −49 % |
| 30 days | Sahiyapur, UP (tomato) | 64 | **19.3 %** | 30.3 % | −36 % |
| 30 days | Kota (F&V), Rajasthan (tomato) | 72 | **30.0 %** | 44.8 % | −33 % |
| 30 days | Jaipur (F&V), Rajasthan (tomato) | 49 | **30.1 %** | 45.8 % | −34 % |
| 30 days | Kamthi, Maharashtra (tomato) | 80 | **32.0 %** | 47.6 % | −33 % |

Mandis with very steady prices (e.g. Nasik banana 0.2 %, Atrauli potato 0.5 %) have the lowest WAPE of all,
but there "tomorrow = today" is just as good, so they are not counted as wins.

### 2.5 What we tried and rejected (all decided on validation)

| Idea | Result on validation | Decision |
|---|---|---|
| CatBoost, LightGBM, XGBoost, Ridge, SARIMA on one mandi's history | None reliably beat "tomorrow = today"; SARIMA only copied it | Pool all mandis of a state |
| CatBoost pooled vs LightGBM pooled | Tie (16.1 % vs 16.1 % walk-forward) | Keep LightGBM |
| + weather | Worse (learns one-off events as seasons with 2 years of data) | Off |
| + state-wide arrivals (CEDA) | Worse at both horizons | Off; per-mandi arrivals next |
| + all-India price momentum | Slightly better at 30 d on validation, worse on test | Off |
| Calibrating the ranges | Raw ranges already ~80 % (7 d); calibration overshot | Off |
| Blending with the baselines | 30 d: 23.4 % → 20.9 % on validation | **On** |

### 2.6 Example recommendations on real past dates

Each uses only prices available on that date (the model for that month was trained on earlier data only).
One caveat: the blend weights were chosen once on Mar–Aug 2024, so dates before that use weights picked with
later data; the held-out results in 2.4 are not affected.

| Date | Crop / district | Recommendation | What actually happened |
|---|---|---|---|
| **27 Jul 2023** (peak of the tomato crisis) | Tomato, Kolar | **Sell today at Srinivasapur**: ₹8,003/q vs ₹6,670 at Kolar | 👍 Best choice. **≈ ₹13,300 more for 10 quintals** than selling at Kolar |
| **1 Oct 2024** (held-out period) | Tomato, Kolar | **Sell today at Chickkaballapura**: ₹2,813/q; "phone to confirm"; risk: ~3 in 10 chance of missing ≈ ₹5,650 | 👍 Best choice in the district |
| **1 Oct 2024**, harvested 26 Sep | Tomato, Kolar | Sell today; "harvested 5 days ago, tomato keeps ~10 days, holding not advised" | 👍 Best of the options available |
| **20 Aug 2024** | Onion, Bangalore | **Wait 7 days, then sell at Bangalore**: risk shown, ~3 in 10 | 👍 Paid ≈ ₹7,300 more for 10 q than selling that day |
| **29 Nov 2024** (held-out period) | Tomato, Kolar | Sell today at Kolar; risk shown upfront: **~4 in 10** chance prices rise | 👎 Prices jumped; cost ≈ ₹15,300 for 10 q. We show misses too |

### 2.7 Reproduce

```bash
cd forecast
.venv/bin/uvicorn app.main:app --port 8010              # API (Swagger at /docs)
.venv/bin/python -m pytest -q                           # 35 tests (no look-ahead, advice maths, API)
.venv/bin/python -m scripts.evaluate_blend              # held-out WAPE vs both baselines -> reports/blend_evaluation.md
.venv/bin/python -m scripts.evaluate_features           # input ablation -> reports/feature_evaluation.md
.venv/bin/python -m scripts.evaluate_district           # where-and-when back-test -> reports/district_evaluation.md
.venv/bin/python -m scripts.compare_models --summary    # 5 model types -> reports/model_comparison_summary.md
cd ../web && npm run dev                                # app at http://localhost:3001
```

---

## Part 3: Drawbacks, and shelf life from on-site hardware

### 3.1 Drawbacks (what we would tell a buyer)

1. **Only two years of history.** Seasons cannot be learned from one prior year, which is why seasonal inputs
   and weather hurt, and why "same week last year" is weak. CEDA has data back to 2010; adding it is the
   single biggest planned improvement, mostly for the 30-day forecast.
2. **At 7 days the edge is small.** 11.0 % vs 11.6 % on average; a week's price move is largely unpredictable
   from prices alone. At some key mandis the model is slightly worse than "tomorrow = today" (Kolar tomato
   21.5 % vs 20.4 %, Lasalgaon onion 13.9 % vs 13.3 % at 7 days). Most of the farmer's gain comes from
   **where** to sell, not from timing.
3. **Onion at 30 days loses** to "tomorrow = today" (e.g. Maharashtra 33.9 % vs 26.6 %); the onion market is
   driven by export policy and storage releases we do not model.
4. **"Hold" advice is the weakest part.** It is given rarely (2–4 % of days) and was right 12 of 20 times for
   Bangalore onion but 0 of 12 at Kolar tomato. We keep it conservative and always show its risk.
5. **One test season.** The held-out period is Sep–Dec 2024; monsoon-season spikes (Jun–Aug) are only in
   validation and the monthly back-test.
6. **Data quality.** Some mandis report odd one-day quotes (3× their neighbours) and mix varieties and grades;
   we discount habitual premiums, but outliers can still mislead.
7. **No arrivals data yet.** Arrivals (tonnes reaching the mandi) are the strongest known driver. State-wide
   totals did not help; per-mandi arrivals are being downloaded from CEDA (40 requests/hour limit).
8. **Transport is assumed equal** to every mandi in the district, because we do not know where in the
   district the farmer is. Distances per mandi would sharpen "where to sell".

### 3.2 Shelf life from physical hardware, not an external service

The selling decision depends on how long the produce will last. A fixed number per crop (e.g. "tomato
keeps 10 days") ignores how and where it is stored. We measure storage conditions **on site**:

**Hardware (built and working): an ESP32 storage node** placed with the produce:

| Sensor | Measures | Why it matters |
|---|---|---|
| **DHT11** | Temperature, relative humidity | Spoilage roughly doubles per +10 °C (Q10); dry air causes weight loss, very humid air causes rot |
| **MQ-135** gas sensor | Rise in volatile gases over its own baseline | Ripening produce (tomato, banana, mango) gives off gases; a rising signal means ripening or rot is under way |
| OLED display | Shows readings and today's advice | Farmer sees it without a phone |

The node sends a reading every 5 seconds over USB (no Wi-Fi needed); a small bridge on the computer logs them
to a **local CSV file** (`data/sensors/readings_<date>.csv`).

**Shelf-life model (`shelflife/`), runs locally, needs no external API when the sensor is present:**
1. **History since harvest:** every hour of measured temperature, humidity and gas uses up some of the produce's
   quality (temperature by Q10, chilling below the crop's limit, humidity outside its good band, gas rise).
2. **Remaining shelf life** = how long the quality left lasts under the current conditions, with a range, and
   a clear **"safe to hold 7 more days?"**.
3. **Gas reveals ripeness** that temperature and humidity cannot. On 2,000 simulated storage batches (real
   2023–24 hourly weather, hidden ripeness at harvest, realistic sensor error), adding the gas sensor cut the
   error from **3.5 to 2.0 days**, and "hold 7 days?" was right **97 %** of the time (vs 91 % without gas),
   with only **1.9 %** unsafe "hold" calls.

**Order of sources:** ESP32 readings first; readings typed in by the farmer next; weather data (Open-Meteo) only
fills hours with no sensor reading, or replaces the sensor when a farmer has none. With the sensor connected and
logging since harvest, the estimate is made entirely from local data.

**Honest status and limits:**
- The standalone shelf-life model reads the ESP32 log directly today. The web page's shelf-life mode
  (`/shelf-life`) currently uses weather at the district centre; switching it to the sensor log is the next step.
- Crop parameters (e.g. tomato ~12 days at 20 °C, ~3 days at 32 °C, ~3 weeks at 12 °C) are assumptions from
  postharvest guidance, and the gas model is trained on simulated data. Real accuracy needs logged batches with
  the day each one became unsellable; the code is ready to retrain on them.
- DHT11 is ±2 °C and MQ-135 is not an ethylene sensor; we use only its rise over its own baseline, never ppm.
  An SHT40 and a dedicated ethylene sensor would improve both.
