# 7-day price model comparison: tomato, Kamthi (Maharashtra)

Lower WAPE is better (average miss as a share of the actual price). All rows in a table are scored on the
same dates. Five candidate models use only this mandi's history and the same six inputs
(lp, chg7, chg14, dev_ma7, spread, month). The app model (LightGBM, what the API uses today) and "CatBoost (pooled)" are
trained on every usable mandi of the state with the app's feature set.

## 1. Validation (choose the model): origins 2024-03-01 .. 2024-08-31, trained on targets before 2024-03-01

158 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | **App model (pooled LightGBM)** | 18.7% |
| 2 | CatBoost (pooled) | 19.1% |
| 3 | Baseline: today's price | 19.2% |
| 4 | SARIMA | 19.2% |
| 5 | CatBoost | 24.6% |
| 6 | XGBoost | 25.4% |
| 7 | LightGBM | 27.0% |
| 8 | Ridge | 28.7% |
| 9 | Baseline: same week last year | 69.1% |

**Winner on validation: App model (pooled LightGBM).**

## 2. Held-out test: origins from 2024-09-01, trained on targets before 2024-09-01

102 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | Baseline: today's price | 21.0% |
| 2 | SARIMA | 21.1% |
| 3 | **App model (pooled LightGBM)** | 22.5% |
| 4 | CatBoost (pooled) | 23.1% |
| 5 | Ridge | 27.2% |
| 6 | XGBoost | 27.6% |
| 7 | CatBoost | 28.0% |
| 8 | LightGBM | 31.5% |
| 9 | Baseline: same week last year | 58.5% |

## 3. Walk-forward (refit monthly) from 2023-04-01

319 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | Baseline: today's price | 21.1% |
| 2 | SARIMA | 21.2% |
| 3 | **App model (pooled LightGBM)** | 21.5% |
| 4 | CatBoost (pooled) | 21.8% |
| 5 | CatBoost | 25.3% |
| 6 | XGBoost | 26.5% |
| 7 | LightGBM | 28.1% |
| 8 | Ridge | 28.1% |
| 9 | Baseline: same week last year | 64.9% |

## 4. What the hold-or-sell advice would have cost

Each forecast becomes "hold 7 days" if, after 1.5%/day spoilage, it beats today's price by
>3%; otherwise "sell now". Loss = Rs/quintal given up versus the better of the two in hindsight.
Spike days = the price moved more than 30% in the following 7 days
(237 of 569 days: 145 up, 92 down).

| Model | Avg loss on spike days (Rs/q) | Right on spike days | Avg loss all days (Rs/q) | Right all days |
|---|---|---|---|---|
| SARIMA | 496 | 43% | 223 | 66% |
| CatBoost (pooled) | 506 | 45% | 260 | 63% |
| Never hold (always sell today) | 514 | 39% | 229 | 65% |
| Ridge | 519 | 49% | 277 | 61% |
| App model (pooled LightGBM) | 532 | 44% | 267 | 63% |
| XGBoost | 588 | 45% | 329 | 57% |
| CatBoost | 591 | 46% | 330 | 58% |
| LightGBM | 688 | 43% | 377 | 57% |
