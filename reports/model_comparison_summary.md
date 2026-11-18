# Model comparison summary: 7-day modal price, 9 mandis

Produced by `scripts/compare_models.py --summary` (one detailed report per mandi in this folder).
The first five models use only the mandi's own history and the same six inputs. "App" (LightGBM, what the
API uses today) and "CatBoost pooled" are trained on every usable mandi of the state with the app's features.

Validation winners (Mar-Aug 2024): tomato / Kolar: App model (pooled LightGBM), tomato / Ramanagara: CatBoost (pooled), tomato / Chintamani: SARIMA, tomato / Pune(Pimpri): CatBoost (pooled), tomato / Kamthi: App model (pooled LightGBM), onion / Pune(Manjri): CatBoost (pooled), onion / Pune(Pimpri): CatBoost (pooled), potato / Puwaha: CatBoost (pooled), potato / Sambhal: App model (pooled LightGBM).

## Held-out test WAPE, Sep-Dec 2024 (lower is better)

| Mandi | CatBoost | LightGBM | XGBoost | Ridge | SARIMA | App | CatBoost pooled | Today's price | Same week last yr |
|---|---|---|---|---|---|---|---|---|---|
| tomato / Kolar | 21.2% | 23.1% | 24.0% | 22.6% | 20.4% | 22.0% | 22.2% | 20.4% | 45.4% |
| tomato / Ramanagara | 27.6% | 30.4% | 28.9% | 33.1% | 26.7% | 26.5% | 26.3% | 26.6% | 59.2% |
| tomato / Chintamani | 21.9% | 21.4% | 22.8% | 25.3% | 21.3% | 23.9% | 24.7% | 21.5% | 43.5% |
| tomato / Pune(Pimpri) | 20.8% | 21.9% | 21.6% | 26.4% | 21.8% | 19.2% | 19.5% | 21.7% | 47.8% |
| tomato / Kamthi | 28.0% | 31.5% | 27.6% | 27.2% | 21.1% | 22.5% | 23.1% | 21.0% | 58.5% |
| onion / Pune(Manjri) | 17.9% | 21.6% | 20.3% | 19.0% | 16.0% | 14.7% | 14.3% | 18.0% | 30.1% |
| onion / Pune(Pimpri) | 14.7% | 16.0% | 15.6% | 18.2% | 17.4% | 17.1% | 17.0% | 18.6% | 33.1% |
| potato / Puwaha | 2.7% | 2.8% | 2.9% | 3.2% | 3.4% | 2.8% | 2.7% | 3.2% | 51.8% |
| potato / Sambhal | 6.8% | 6.8% | 7.1% | 6.0% | 5.6% | 5.8% | 5.7% | 5.9% | 59.7% |
| **Average** | **18.0%** | **19.5%** | **19.0%** | **20.1%** | **17.1%** | **17.2%** | **17.3%** | **17.4%** | **47.7%** |

Mandis where the model beats "today's price": CatBoost 4/9, LightGBM 3/9, XGBoost 3/9, Ridge 1/9, SARIMA 4/9, App 6/9, CatBoost pooled 6/9

## Walk-forward WAPE, monthly refits, 2024 origins

| Mandi | CatBoost | LightGBM | XGBoost | Ridge | SARIMA | App | CatBoost pooled | Today's price | Same week last yr |
|---|---|---|---|---|---|---|---|---|---|
| tomato / Kolar | 24.6% | 26.0% | 26.5% | 29.3% | 23.2% | 23.6% | 23.8% | 23.2% | 59.6% |
| tomato / Ramanagara | 26.6% | 30.0% | 27.9% | 31.6% | 25.1% | 24.4% | 24.3% | 24.6% | 68.6% |
| tomato / Chintamani | 21.5% | 25.6% | 24.0% | 31.0% | 19.3% | 20.3% | 20.6% | 19.5% | 62.4% |
| tomato / Pune(Pimpri) | 20.1% | 21.9% | 21.5% | 26.4% | 19.5% | 16.3% | 16.1% | 19.6% | 52.7% |
| tomato / Kamthi | 25.3% | 28.1% | 26.5% | 28.1% | 21.2% | 21.5% | 21.8% | 21.1% | 64.9% |
| onion / Pune(Manjri) | 16.2% | 19.6% | 17.7% | 18.0% | 15.0% | 14.6% | 14.1% | 16.6% | 37.4% |
| onion / Pune(Pimpri) | 14.2% | 15.0% | 15.0% | 16.2% | 15.4% | 15.0% | 14.8% | 17.1% | 41.3% |
| potato / Puwaha | 7.7% | 5.6% | 6.3% | 5.0% | 3.9% | 2.9% | 2.8% | 3.8% | 47.3% |
| potato / Sambhal | 8.3% | 8.0% | 8.1% | 9.3% | 6.2% | 6.4% | 6.5% | 6.3% | 54.2% |
| **Average** | **18.3%** | **20.0%** | **19.3%** | **21.7%** | **16.5%** | **16.1%** | **16.1%** | **16.9%** | **54.3%** |

Mandis where the model beats "today's price": CatBoost 2/9, LightGBM 1/9, XGBoost 1/9, Ridge 1/9, SARIMA 5/9, App 5/9, CatBoost pooled 5/9

## Average loss on spike days, Rs/quintal (hold-vs-sell advice, walk-forward from Apr 2023)

| Mandi | CatBoost | LightGBM | XGBoost | Ridge | SARIMA | App | CatBoost pooled | Never hold |
|---|---|---|---|---|---|---|---|---|
| tomato / Kolar | 436 | 483 | 510 | 457 | 365 | 270 | 272 | 365 |
| tomato / Ramanagara | 547 | 626 | 540 | 538 | 485 | 480 | 470 | 485 |
| tomato / Chintamani | 411 | 443 | 429 | 391 | 352 | 337 | 324 | 353 |
| tomato / Pune(Pimpri) | 451 | 547 | 464 | 379 | 489 | 209 | 203 | 491 |
| tomato / Kamthi | 591 | 688 | 588 | 519 | 496 | 532 | 506 | 514 |
| onion / Pune(Manjri) | 295 | 347 | 351 | 368 | 319 | 210 | 213 | 596 |
| onion / Pune(Pimpri) | 362 | 360 | 378 | 370 | 421 | 298 | 285 | 569 |
| potato / Puwaha | 422 | 422 | 422 | 749 | 749 | 422 | 422 | 422 |
| potato / Sambhal | 414 | 435 | 435 | 445 | 445 | 445 | 187 | 445 |
| **Average** | **436** | **483** | **457** | **468** | **458** | **356** | **320** | **471** |
