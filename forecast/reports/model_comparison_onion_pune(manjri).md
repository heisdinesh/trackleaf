# 7-day price model comparison: onion, Pune(Manjri) (Maharashtra)

Lower WAPE is better (average miss as a share of the actual price). All rows in a table are scored on the
same dates. Five candidate models use only this mandi's history and the same six inputs
(lp, chg7, chg14, dev_ma7, spread, month). The app model (LightGBM, what the API uses today) and "CatBoost (pooled)" are
trained on every usable mandi of the state with the app's feature set.

## 1. Validation (choose the model): origins 2024-03-01 .. 2024-08-31, trained on targets before 2024-03-01

161 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | **CatBoost (pooled)** | 13.0% |
| 2 | App model (pooled LightGBM) | 13.3% |
| 3 | SARIMA | 14.1% |
| 4 | CatBoost | 14.3% |
| 5 | XGBoost | 16.1% |
| 6 | Baseline: today's price | 16.2% |
| 7 | LightGBM | 18.6% |
| 8 | Ridge | 18.7% |
| 9 | Baseline: same week last year | 47.5% |

**Winner on validation: CatBoost (pooled).**

## 2. Held-out test: origins from 2024-09-01, trained on targets before 2024-09-01

108 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | **CatBoost (pooled)** | 14.3% |
| 2 | App model (pooled LightGBM) | 14.7% |
| 3 | SARIMA | 16.0% |
| 4 | CatBoost | 17.9% |
| 5 | Baseline: today's price | 18.0% |
| 6 | Ridge | 19.0% |
| 7 | XGBoost | 20.3% |
| 8 | LightGBM | 21.6% |
| 9 | Baseline: same week last year | 30.1% |

## 3. Walk-forward (refit monthly) from 2023-04-01

334 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | **CatBoost (pooled)** | 14.1% |
| 2 | App model (pooled LightGBM) | 14.6% |
| 3 | SARIMA | 15.0% |
| 4 | CatBoost | 16.2% |
| 5 | Baseline: today's price | 16.6% |
| 6 | XGBoost | 17.7% |
| 7 | Ridge | 18.0% |
| 8 | LightGBM | 19.6% |
| 9 | Baseline: same week last year | 37.4% |

## 4. What the hold-or-sell advice would have cost

Each forecast becomes "hold 7 days" if, after 0.2%/day spoilage, it beats today's price by
>3%; otherwise "sell now". Loss = Rs/quintal given up versus the better of the two in hindsight.
Spike days = the price moved more than 30% in the following 7 days
(107 of 562 days: 75 up, 32 down).

| Model | Avg loss on spike days (Rs/q) | Right on spike days | Avg loss all days (Rs/q) | Right all days |
|---|---|---|---|---|
| App model (pooled LightGBM) | 210 | 69% | 95 | 69% |
| CatBoost (pooled) | 213 | 68% | 94 | 69% |
| CatBoost | 295 | 64% | 127 | 64% |
| SARIMA | 319 | 62% | 122 | 66% |
| LightGBM | 347 | 61% | 148 | 60% |
| XGBoost | 351 | 61% | 147 | 60% |
| Ridge | 368 | 55% | 136 | 62% |
| Never hold (always sell today) | 596 | 30% | 179 | 59% |
