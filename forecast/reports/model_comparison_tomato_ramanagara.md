# 7-day price model comparison: tomato, Ramanagara (Karnataka)

Lower WAPE is better (average miss as a share of the actual price). All rows in a table are scored on the
same dates. Five candidate models use only this mandi's history and the same six inputs
(lp, chg7, chg14, dev_ma7, spread, month). The app model (LightGBM, what the API uses today) and "CatBoost (pooled)" are
trained on every usable mandi of the state with the app's feature set.

## 1. Validation (choose the model): origins 2024-03-01 .. 2024-08-31, trained on targets before 2024-03-01

173 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | **CatBoost (pooled)** | 24.2% |
| 2 | App model (pooled LightGBM) | 24.2% |
| 3 | Baseline: today's price | 24.3% |
| 4 | SARIMA | 25.0% |
| 5 | CatBoost | 28.7% |
| 6 | XGBoost | 29.5% |
| 7 | LightGBM | 31.2% |
| 8 | Ridge | 33.7% |
| 9 | Baseline: same week last year | 77.1% |

**Winner on validation: CatBoost (pooled).**

## 2. Held-out test: origins from 2024-09-01, trained on targets before 2024-09-01

91 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | **CatBoost (pooled)** | 26.3% |
| 2 | App model (pooled LightGBM) | 26.5% |
| 3 | Baseline: today's price | 26.6% |
| 4 | SARIMA | 26.7% |
| 5 | CatBoost | 27.6% |
| 6 | XGBoost | 28.9% |
| 7 | LightGBM | 30.4% |
| 8 | Ridge | 33.1% |
| 9 | Baseline: same week last year | 59.2% |

## 3. Walk-forward (refit monthly) from 2023-04-01

328 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | **CatBoost (pooled)** | 24.3% |
| 2 | App model (pooled LightGBM) | 24.4% |
| 3 | Baseline: today's price | 24.6% |
| 4 | SARIMA | 25.1% |
| 5 | CatBoost | 26.6% |
| 6 | XGBoost | 27.9% |
| 7 | LightGBM | 30.0% |
| 8 | Ridge | 31.6% |
| 9 | Baseline: same week last year | 68.6% |

## 4. What the hold-or-sell advice would have cost

Each forecast becomes "hold 7 days" if, after 1.5%/day spoilage, it beats today's price by
>3%; otherwise "sell now". Loss = Rs/quintal given up versus the better of the two in hindsight.
Spike days = the price moved more than 30% in the following 7 days
(216 of 576 days: 130 up, 86 down).

| Model | Avg loss on spike days (Rs/q) | Right on spike days | Avg loss all days (Rs/q) | Right all days |
|---|---|---|---|---|
| CatBoost (pooled) | 470 | 41% | 234 | 62% |
| App model (pooled LightGBM) | 480 | 40% | 235 | 61% |
| SARIMA | 485 | 40% | 208 | 62% |
| Never hold (always sell today) | 485 | 40% | 208 | 62% |
| Ridge | 538 | 41% | 281 | 56% |
| XGBoost | 540 | 43% | 321 | 54% |
| CatBoost | 547 | 39% | 314 | 56% |
| LightGBM | 626 | 35% | 350 | 52% |
