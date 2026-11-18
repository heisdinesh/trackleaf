# 7-day price model comparison: tomato, Chintamani (Karnataka)

Lower WAPE is better (average miss as a share of the actual price). All rows in a table are scored on the
same dates. Five candidate models use only this mandi's history and the same six inputs
(lp, chg7, chg14, dev_ma7, spread, month). The app model (LightGBM, what the API uses today) and "CatBoost (pooled)" are
trained on every usable mandi of the state with the app's feature set.

## 1. Validation (choose the model): origins 2024-03-01 .. 2024-08-31, trained on targets before 2024-03-01

172 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | Baseline: today's price | 19.2% |
| 2 | **SARIMA** | 19.2% |
| 3 | App model (pooled LightGBM) | 20.1% |
| 4 | CatBoost (pooled) | 20.5% |
| 5 | CatBoost | 24.3% |
| 6 | XGBoost | 27.5% |
| 7 | LightGBM | 33.7% |
| 8 | Ridge | 34.8% |
| 9 | Baseline: same week last year | 79.0% |

**Winner on validation: SARIMA.**

## 2. Held-out test: origins from 2024-09-01, trained on targets before 2024-09-01

87 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | **SARIMA** | 21.3% |
| 2 | LightGBM | 21.4% |
| 3 | Baseline: today's price | 21.5% |
| 4 | CatBoost | 21.9% |
| 5 | XGBoost | 22.8% |
| 6 | App model (pooled LightGBM) | 23.9% |
| 7 | CatBoost (pooled) | 24.7% |
| 8 | Ridge | 25.3% |
| 9 | Baseline: same week last year | 43.5% |

## 3. Walk-forward (refit monthly) from 2023-04-01

319 forecasts

| Rank | Model | WAPE |
|---|---|---|
| 1 | **SARIMA** | 19.3% |
| 2 | Baseline: today's price | 19.5% |
| 3 | App model (pooled LightGBM) | 20.3% |
| 4 | CatBoost (pooled) | 20.6% |
| 5 | CatBoost | 21.5% |
| 6 | XGBoost | 24.0% |
| 7 | LightGBM | 25.6% |
| 8 | Ridge | 31.0% |
| 9 | Baseline: same week last year | 62.4% |

## 4. What the hold-or-sell advice would have cost

Each forecast becomes "hold 7 days" if, after 1.5%/day spoilage, it beats today's price by
>3%; otherwise "sell now". Loss = Rs/quintal given up versus the better of the two in hindsight.
Spike days = the price moved more than 30% in the following 7 days
(158 of 554 days: 101 up, 57 down).

| Model | Avg loss on spike days (Rs/q) | Right on spike days | Avg loss all days (Rs/q) | Right all days |
|---|---|---|---|---|
| CatBoost (pooled) | 324 | 45% | 136 | 66% |
| App model (pooled LightGBM) | 337 | 42% | 136 | 67% |
| SARIMA | 352 | 40% | 123 | 67% |
| Never hold (always sell today) | 353 | 36% | 119 | 67% |
| Ridge | 391 | 45% | 163 | 60% |
| CatBoost | 411 | 43% | 181 | 62% |
| XGBoost | 429 | 46% | 195 | 60% |
| LightGBM | 443 | 45% | 180 | 60% |
