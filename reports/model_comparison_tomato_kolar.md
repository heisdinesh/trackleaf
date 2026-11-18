# 7-day price model comparison: tomato, Kolar (Karnataka)

Lower WAPE is better (average miss as a share of the actual price). All rows in a table are scored on the
same dates. Five candidate models use only this mandi's history and the same six inputs
(lp, chg7, chg14, dev_ma7, spread, month). The app model (LightGBM, what the API uses today) and "CatBoost (pooled)" are
trained on every usable mandi of the state with the app's feature set.

## 1. Validation (choose the model): origins 2024-03-01 .. 2024-08-31, trained on targets before 2024-03-01

176 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | Baseline: today's price | 26.6% |
| 2 | **App model (pooled LightGBM)** | 26.8% |
| 3 | SARIMA | 26.9% |
| 4 | CatBoost (pooled) | 27.2% |
| 5 | CatBoost | 29.9% |
| 6 | LightGBM | 31.6% |
| 7 | XGBoost | 31.6% |
| 8 | Ridge | 36.3% |
| 9 | Baseline: same week last year | 73.4% |

**Winner on validation: App model (pooled LightGBM).**

## 2. Held-out test: origins from 2024-09-01, trained on targets before 2024-09-01

102 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | Baseline: today's price | 20.4% |
| 2 | SARIMA | 20.4% |
| 3 | CatBoost | 21.2% |
| 4 | **App model (pooled LightGBM)** | 22.0% |
| 5 | CatBoost (pooled) | 22.2% |
| 6 | Ridge | 22.6% |
| 7 | LightGBM | 23.1% |
| 8 | XGBoost | 24.0% |
| 9 | Baseline: same week last year | 45.4% |

## 3. Walk-forward (refit monthly) from 2023-04-01

343 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | Baseline: today's price | 23.2% |
| 2 | SARIMA | 23.2% |
| 3 | **App model (pooled LightGBM)** | 23.6% |
| 4 | CatBoost (pooled) | 23.8% |
| 5 | CatBoost | 24.6% |
| 6 | LightGBM | 26.0% |
| 7 | XGBoost | 26.5% |
| 8 | Ridge | 29.3% |
| 9 | Baseline: same week last year | 59.6% |

## 4. What the hold-or-sell advice would have cost

Each forecast becomes "hold 7 days" if, after 1.5%/day spoilage, it beats today's price by
>3%; otherwise "sell now". Loss = Rs/quintal given up versus the better of the two in hindsight.
Spike days = the price moved more than 30% in the following 7 days
(174 of 604 days: 113 up, 61 down).

| Model | Avg loss on spike days (Rs/q) | Right on spike days | Avg loss all days (Rs/q) | Right all days |
|---|---|---|---|---|
| App model (pooled LightGBM) | 270 | 45% | 129 | 65% |
| CatBoost (pooled) | 272 | 45% | 138 | 65% |
| SARIMA | 365 | 35% | 126 | 65% |
| Never hold (always sell today) | 365 | 35% | 126 | 65% |
| CatBoost | 436 | 36% | 193 | 60% |
| Ridge | 457 | 33% | 170 | 57% |
| LightGBM | 483 | 36% | 225 | 57% |
| XGBoost | 510 | 34% | 226 | 58% |
