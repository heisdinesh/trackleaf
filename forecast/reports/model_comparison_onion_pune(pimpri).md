# 7-day price model comparison: onion, Pune(Pimpri) (Maharashtra)

Lower WAPE is better (average miss as a share of the actual price). All rows in a table are scored on the
same dates. Five candidate models use only this mandi's history and the same six inputs
(lp, chg7, chg14, dev_ma7, spread, month). The app model (LightGBM, what the API uses today) and "CatBoost (pooled)" are
trained on every usable mandi of the state with the app's feature set.

## 1. Validation (choose the model): origins 2024-03-01 .. 2024-08-31, trained on targets before 2024-03-01

171 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | **CatBoost (pooled)** | 11.3% |
| 2 | App model (pooled LightGBM) | 11.5% |
| 3 | SARIMA | 12.1% |
| 4 | CatBoost | 12.4% |
| 5 | XGBoost | 13.0% |
| 6 | Baseline: today's price | 13.8% |
| 7 | LightGBM | 13.8% |
| 8 | Ridge | 18.4% |
| 9 | Baseline: same week last year | 51.6% |

**Winner on validation: CatBoost (pooled).**

## 2. Held-out test: origins from 2024-09-01, trained on targets before 2024-09-01

107 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | CatBoost | 14.7% |
| 2 | XGBoost | 15.6% |
| 3 | LightGBM | 16.0% |
| 4 | **CatBoost (pooled)** | 17.0% |
| 5 | App model (pooled LightGBM) | 17.1% |
| 6 | SARIMA | 17.4% |
| 7 | Ridge | 18.2% |
| 8 | Baseline: today's price | 18.6% |
| 9 | Baseline: same week last year | 33.1% |

## 3. Walk-forward (refit monthly) from 2023-04-01

314 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | CatBoost | 14.2% |
| 2 | **CatBoost (pooled)** | 14.8% |
| 3 | LightGBM | 15.0% |
| 4 | XGBoost | 15.0% |
| 5 | App model (pooled LightGBM) | 15.0% |
| 6 | SARIMA | 15.4% |
| 7 | Ridge | 16.2% |
| 8 | Baseline: today's price | 17.1% |
| 9 | Baseline: same week last year | 41.3% |

## 4. What the hold-or-sell advice would have cost

Each forecast becomes "hold 7 days" if, after 0.2%/day spoilage, it beats today's price by
>3%; otherwise "sell now". Loss = Rs/quintal given up versus the better of the two in hindsight.
Spike days = the price moved more than 30% in the following 7 days
(111 of 565 days: 78 up, 33 down).

| Model | Avg loss on spike days (Rs/q) | Right on spike days | Avg loss all days (Rs/q) | Right all days |
|---|---|---|---|---|
| CatBoost (pooled) | 285 | 68% | 114 | 64% |
| App model (pooled LightGBM) | 298 | 67% | 119 | 63% |
| LightGBM | 360 | 60% | 139 | 62% |
| CatBoost | 362 | 59% | 137 | 62% |
| Ridge | 370 | 59% | 143 | 58% |
| XGBoost | 378 | 56% | 149 | 58% |
| SARIMA | 421 | 55% | 151 | 62% |
| Never hold (always sell today) | 569 | 30% | 189 | 51% |
