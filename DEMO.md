# Demo, 12:00: Mandi selling advice ("where and when to sell")

## Before you start (11:30)

```bash
# Terminal 1: forecast API
cd ~/trackleaf/dev/forecast
GEMINI_API_KEY=... .venv/bin/uvicorn app.main:app --port 8010    # key optional (AI text in dev mode only)

# Terminal 2: web
cd ~/trackleaf/dev/web && npm run dev                              # http://localhost:3001

# Terminal 3: once the API is up, pre-load (takes ~1 min; re-run after any API restart)
cd ~/trackleaf/dev/forecast && .venv/bin/python -m scripts.warm_demo
```

- Laptop on power, Wi-Fi on (needed for 📍 location and Gemini), Do Not Disturb on.
- Open these tabs in order (Dev mode OFF unless noted):
  0. http://localhost:3001/?lang=en (live flow: allow location, pick **Tomato**; the district fills itself, press
     **Get selling advice**. Uses the latest data date, 31 Dec 2024)
  1. http://localhost:3001/?lang=en&crop=tomato&state=Karnataka&district=Kolar&date=2023-07-27&qty=10
  2. http://localhost:3001/?lang=en&crop=tomato&state=Karnataka&district=Kolar&date=2024-10-01&qty=10
  3. http://localhost:3001/?lang=en&crop=tomato&state=Karnataka&district=Kolar&date=2024-10-01&harvested=2024-09-26&qty=10
  4. http://localhost:3001/?lang=en&crop=onion&state=Karnataka&district=Bangalore&date=2024-08-20&qty=10
  5. http://localhost:3001/?lang=en&crop=tomato&state=Karnataka&district=Kolar&date=2024-11-29&qty=10
  6. http://localhost:3001/shelf-life?lang=en&crop=tomato&state=Karnataka&district=Kolar&date=2024-10-01&qty=10
     (shelf life in the decision; switch Storage to Cold room → holding becomes possible)
- Backup: screenshots of each tab in case the network fails.

## The story (5 minutes)

**1. The farmer's question (30 s).** "I have 10 quintals of tomato. Sell today, wait a week, or take it to
another mandi?" Prices swing 30% in a week; one wrong call can cost a month's income.

**2. Where AND when (2 min, tabs 1–3).**
- Tab 1, **27 Jul 2023, peak of the tomato crisis.** We only ask for the district (📍 finds it from GPS).
  The app compares every mandi in Kolar district: **"Sell today at Srinivasapur"**: ₹8,003/q vs ₹6,670 at
  Kolar, **≈ ₹13,300 more for 10 quintals**. Scroll: 👍 *looking back, this was the best choice.*
- Tab 2, **1 Oct 2024.** "Sell today at Chickkaballapura." Point at:
  📞 *"usually quotes higher than Kolar, phone to confirm"* (we discount mandis that habitually quote high),
  and **"If this advice is wrong": price could rise to ₹3,775, ~3 in 10 chance, ≈ ₹5,650 missed.**
  Every recommendation carries its own cost of being wrong.
- Tab 3, same day, **harvested 5 days ago**: "Tomato keeps about 10 days, so holding is not advised."
- Switch language to **ಕನ್ನಡ / हिन्दी**: the whole page in 6 languages (in Dev mode the Gemini explanation follows
  the language too).

**3. Honest forecasting (1 min).** Toggle **Dev mode** on tab 2: every mandi, 7 and 30-day forecasts with
ranges; click a mandi for its chart and track record.
- 842 mandi × crop series, 5 crops, 4 states, Agmarknet 2023–24 (528k price rows).
- **7 days:** model 11.1% WAPE vs 11.6% "tomorrow = today" vs 35.6% "same week last year";
  beats "tomorrow = today" on **14 of 16** crop × state pairs (test months Sep–Dec 2024, never trained on).
- **30 days:** model + seasonal blend 20.3% vs 21.4% vs 33.8% on average (tomato 37.2% vs 42.5%).
- Ranges: the p10–p90 range contains the actual price **~80%** of the time, as intended.

**4. The money (1 min).** Back-tested on **7,266 decisions, 69 districts, Sep–Dec 2024**:
- District plan vs always selling at the main mandi: **+₹101 per quintal (+3.4%)**; tomato **+₹161**,
  onion **+₹110**, potato **+₹63**. ≈ **₹1,600 more per 10-quintal tomato sale.**
- Picks the best option **81%** of the time vs **47%**.
- Tab 4, Bangalore onion 20 Aug 2024: a "wait 7 days" call that paid ≈ ₹7,300 more for 10 q, with the
  ~3-in-10 risk shown upfront.

**5. Honesty (30 s, tab 5).** 29 Nov 2024, "sell today", prices jumped, cost ≈ ₹15,300. The app had said
the chance of being wrong was about 4 in 10. We show our misses.

**5b. Shelf life (optional, 1 min, tab 6).** Same page, but the decision knows how long the produce lasts:
weather since harvest + the next 16 days at the district (Open-Meteo), and the storage type. Shed in Kolar:
"about 6.2 more days, too short to hold 7 days"; switch Storage to **Cold room** → about 22 days, holding
allowed and spoilage drops from 2.7 % to 0.8 % per day. Separate model, explained in `shelflife/README.md`
(physics + ML on synthetic data; with the ESP32 gas sensor the error drops from 3.5 to 2.0 days).

**6. What's next (30 s).** Per-mandi **arrivals** from CEDA (API connected this morning; state-wide totals
did not help, tested honestly); 10+ years of history for seasonality; live data every 3 hours; ESP32
storage sensors to measure spoilage instead of assuming it; harvest-date planning before harvest.

## If asked

- **"Is the forecast better than just using today's price?"** At 7 days yes, slightly but consistently
  (14/16 pairs). Prices are close to a random walk at a week; the real money is in *where* to sell.
- **"How often do you say hold, and is it right?"** Rarely (2–4% of days). It is the weakest part: right
  12/20 times for Bangalore onion, but 0/12 at Kolar tomato. We keep it conservative and show the risk.
- **"Did you tune on the test period?"** No. Every choice (inputs, blend weights, holding rule) was made on
  Mar–Aug 2024; Sep–Dec 2024 was only used to report.
- **"What about weather / arrivals?"** Tested both: weather and state-wide arrivals made forecasts worse with
  only 2 years of data; reports in `reports/feature_evaluation.md`.
- **"Is the farmer's location sent anywhere?"** Only rounded to ~1 km, to OpenStreetMap, to find the
  district, and only when they tap 📍. It is kept on the phone.
- **"Why a past date?"** Our price data ends 31 Dec 2024; the live version uses today and refreshes prices
  every few hours. Picking past dates lets us show whether the advice was right.

## Reports

- `reports/district_evaluation.md`: where-and-when backtest (+₹101/q)
- `reports/blend_evaluation.md`: 7/30-day accuracy vs both baselines
- `reports/feature_evaluation.md`: weather / arrivals / all-India inputs
- `reports/model_comparison_summary.md`: CatBoost, LightGBM, XGBoost, Ridge, SARIMA
