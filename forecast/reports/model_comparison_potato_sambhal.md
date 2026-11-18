# 7-day price model comparison: potato, Sambhal (Uttar Pradesh)

Lower WAPE is better (average miss as a share of the actual price). All rows in a table are scored on the
same dates. Five candidate models use only this mandi's history and the same six inputs
(lp, chg7, chg14, dev_ma7, spread, month). The app model (LightGBM, what the API uses today) and "CatBoost (pooled)" are
trained on every usable mandi of the state with the app's feature set.

## 1. Validation (choose the model): origins 2024-03-01 .. 2024-08-31, trained on targets before 2024-03-01

181 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | Baseline: today's price | 7.2% |
| 2 | **App model (pooled LightGBM)** | 7.3% |
| 3 | SARIMA | 7.4% |
| 4 | CatBoost (pooled) | 7.5% |
| 5 | CatBoost | 9.8% |
| 6 | LightGBM | 10.2% |
| 7 | XGBoost | 11.0% |
| 8 | Ridge | 23.9% |
| 9 | Baseline: same week last year | 54.4% |

**Winner on validation: App model (pooled LightGBM).**

## 2. Held-out test: origins from 2024-09-01, trained on targets before 2024-09-01

112 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | SARIMA | 5.6% |
| 2 | CatBoost (pooled) | 5.7% |
| 3 | **App model (pooled LightGBM)** | 5.8% |
| 4 | Baseline: today's price | 5.9% |
| 5 | Ridge | 6.0% |
| 6 | CatBoost | 6.8% |
| 7 | LightGBM | 6.8% |
| 8 | XGBoost | 7.1% |
| 9 | Baseline: same week last year | 59.7% |

## 3. Walk-forward (refit monthly) from 2023-04-01

361 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | SARIMA | 6.2% |
| 2 | Baseline: today's price | 6.3% |
| 3 | **App model (pooled LightGBM)** | 6.4% |
| 4 | CatBoost (pooled) | 6.5% |
| 5 | LightGBM | 8.0% |
| 6 | XGBoost | 8.1% |
| 7 | CatBoost | 8.3% |
| 8 | Ridge | 9.3% |
| 9 | Baseline: same week last year | 54.2% |

## 4. What the hold-or-sell advice would have cost

Each forecast becomes "hold 7 days" if, after 0.1%/day spoilage, it beats today's price by
>3%; otherwise "sell now". Loss = Rs/quintal given up versus the better of the two in hindsight.
Spike days = the price moved more than 30% in the following 7 days
(17 of 626 days: 12 up, 5 down).

| Model | Avg loss on spike days (Rs/q) | Right on spike days | Avg loss all days (Rs/q) | Right all days |
|---|---|---|---|---|
| CatBoost (pooled) | 187 | 59% | 24 | 64% |
| CatBoost | 414 | 41% | 28 | 67% |
| LightGBM | 435 | 35% | 28 | 68% |
| XGBoost | 435 | 35% | 28 | 68% |
| Ridge | 445 | 29% | 30 | 66% |
| SARIMA | 445 | 29% | 29 | 67% |
| App model (pooled LightGBM) | 445 | 29% | 31 | 64% |
| Never hold (always sell today) | 445 | 29% | 30 | 66% |
