# 7-day price model comparison: tomato, Pune(Pimpri) (Maharashtra)

Lower WAPE is better (average miss as a share of the actual price). All rows in a table are scored on the
same dates. Five candidate models use only this mandi's history and the same six inputs
(lp, chg7, chg14, dev_ma7, spread, month). The app model (LightGBM, what the API uses today) and "CatBoost (pooled)" are
trained on every usable mandi of the state with the app's feature set.

## 1. Validation (choose the model): origins 2024-03-01 .. 2024-08-31, trained on targets before 2024-03-01

171 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | **CatBoost (pooled)** | 15.8% |
| 2 | App model (pooled LightGBM) | 16.2% |
| 3 | SARIMA | 19.3% |
| 4 | Baseline: today's price | 19.6% |
| 5 | CatBoost | 20.6% |
| 6 | LightGBM | 22.4% |
| 7 | XGBoost | 22.7% |
| 8 | Ridge | 25.5% |
| 9 | Baseline: same week last year | 56.2% |

**Winner on validation: CatBoost (pooled).**

## 2. Held-out test: origins from 2024-09-01, trained on targets before 2024-09-01

108 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | App model (pooled LightGBM) | 19.2% |
| 2 | **CatBoost (pooled)** | 19.5% |
| 3 | CatBoost | 20.8% |
| 4 | XGBoost | 21.6% |
| 5 | Baseline: today's price | 21.7% |
| 6 | SARIMA | 21.8% |
| 7 | LightGBM | 21.9% |
| 8 | Ridge | 26.4% |
| 9 | Baseline: same week last year | 47.8% |

## 3. Walk-forward (refit monthly) from 2023-04-01

346 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | **CatBoost (pooled)** | 16.1% |
| 2 | App model (pooled LightGBM) | 16.3% |
| 3 | SARIMA | 19.5% |
| 4 | Baseline: today's price | 19.6% |
| 5 | CatBoost | 20.1% |
| 6 | XGBoost | 21.5% |
| 7 | LightGBM | 21.9% |
| 8 | Ridge | 26.4% |
| 9 | Baseline: same week last year | 52.7% |

## 4. What the hold-or-sell advice would have cost

Each forecast becomes "hold 7 days" if, after 1.5%/day spoilage, it beats today's price by
>3%; otherwise "sell now". Loss = Rs/quintal given up versus the better of the two in hindsight.
Spike days = the price moved more than 30% in the following 7 days
(136 of 593 days: 90 up, 46 down).

| Model | Avg loss on spike days (Rs/q) | Right on spike days | Avg loss all days (Rs/q) | Right all days |
|---|---|---|---|---|
| CatBoost (pooled) | 203 | 62% | 69 | 80% |
| App model (pooled LightGBM) | 209 | 61% | 71 | 79% |
| Ridge | 379 | 49% | 128 | 72% |
| CatBoost | 451 | 41% | 162 | 70% |
| XGBoost | 464 | 43% | 170 | 69% |
| SARIMA | 489 | 34% | 130 | 73% |
| Never hold (always sell today) | 491 | 34% | 130 | 73% |
| LightGBM | 547 | 39% | 207 | 64% |
