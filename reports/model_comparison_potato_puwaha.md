# 7-day price model comparison: potato, Puwaha (Uttar Pradesh)

Lower WAPE is better (average miss as a share of the actual price). All rows in a table are scored on the
same dates. Five candidate models use only this mandi's history and the same six inputs
(lp, chg7, chg14, dev_ma7, spread, month). The app model (LightGBM, what the API uses today) and "CatBoost (pooled)" are
trained on every usable mandi of the state with the app's feature set.

## 1. Validation (choose the model): origins 2024-03-01 .. 2024-08-31, trained on targets before 2024-03-01

180 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | **CatBoost (pooled)** | 2.5% |
| 2 | App model (pooled LightGBM) | 2.7% |
| 3 | Baseline: today's price | 3.8% |
| 4 | SARIMA | 4.0% |
| 5 | LightGBM | 7.9% |
| 6 | XGBoost | 9.6% |
| 7 | CatBoost | 15.6% |
| 8 | Ridge | 18.6% |
| 9 | Baseline: same week last year | 46.6% |

**Winner on validation: CatBoost (pooled).**

## 2. Held-out test: origins from 2024-09-01, trained on targets before 2024-09-01

113 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | CatBoost | 2.7% |
| 2 | **CatBoost (pooled)** | 2.7% |
| 3 | LightGBM | 2.8% |
| 4 | App model (pooled LightGBM) | 2.8% |
| 5 | XGBoost | 2.9% |
| 6 | Baseline: today's price | 3.2% |
| 7 | Ridge | 3.2% |
| 8 | SARIMA | 3.4% |
| 9 | Baseline: same week last year | 51.8% |

## 3. Walk-forward (refit monthly) from 2023-04-01

361 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | **CatBoost (pooled)** | 2.8% |
| 2 | App model (pooled LightGBM) | 2.9% |
| 3 | Baseline: today's price | 3.8% |
| 4 | SARIMA | 3.9% |
| 5 | Ridge | 5.0% |
| 6 | LightGBM | 5.6% |
| 7 | XGBoost | 6.3% |
| 8 | CatBoost | 7.7% |
| 9 | Baseline: same week last year | 47.3% |

## 4. What the hold-or-sell advice would have cost

Each forecast becomes "hold 7 days" if, after 0.1%/day spoilage, it beats today's price by
>3%; otherwise "sell now". Loss = Rs/quintal given up versus the better of the two in hindsight.
Spike days = the price moved more than 30% in the following 7 days
(4 of 626 days: 3 up, 1 down).

| Model | Avg loss on spike days (Rs/q) | Right on spike days | Avg loss all days (Rs/q) | Right all days |
|---|---|---|---|---|
| CatBoost | 422 | 25% | 18 | 76% |
| LightGBM | 422 | 25% | 19 | 75% |
| XGBoost | 422 | 25% | 18 | 76% |
| App model (pooled LightGBM) | 422 | 25% | 11 | 82% |
| CatBoost (pooled) | 422 | 25% | 11 | 82% |
| Never hold (always sell today) | 422 | 25% | 18 | 76% |
| Ridge | 749 | 0% | 22 | 73% |
| SARIMA | 749 | 0% | 20 | 76% |
