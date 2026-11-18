# Tomato @ Kolar (Karnataka): forecast evaluation

Held-out period: origins from 2024-09-01 to 2024-12-31 (target dates inside data). Metric: WAPE = sum|actual - forecast| / sum|actual| (lower is better).

| Horizon | Scope | n | Model | Tomorrow = today | Same week last year | Beats both? | p10-p90 coverage |
|---|---|---|---|---|---|---|---|
| 7d | holdout_this_market | 102 | 21.9% | 20.4% | 45.4% | **no** | 72.5% |
| 7d | holdout_all_markets_in_state | 1242 | 28.2% | 28.9% | 55.8% | yes | 68.1% |
| 7d | walk_forward_this_market_2023_04_to_2024_12 | 343 | 23.6% | 23.2% | 59.6% | **no** | 77.0% |
| 30d | holdout_this_market | 80 | 48.0% | 43.1% | 40.6% | **no** | 85.0% |
| 30d | holdout_all_markets_in_state | 971 | 54.1% | 53.7% | 53.2% | **no** | 76.0% |
| 30d | walk_forward_this_market_2023_04_to_2024_12 | 343 | 46.4% | 44.5% | 59.6% | **no** | 88.9% |

## Advice backtest (7-day hold vs sell now vs sell nearby)

Every decision uses a model trained only on data before that month. Regret = Rs/quintal lost versus the best of {sell now, sell nearby, hold 7d} in hindsight.

Assumptions: {'loss_per_day': 0.015, 'storage_per_day': 0.0, 'transport_nearby': 120, 'min_gain': 0.03, 'nearby_min_gain': 0.1}

- **whole_backtest**: 604 days, advice best 69.4% of the time, avg regret Rs 102.6/q (always-sell-now: Rs 382.4/q), worst Rs 4025.8/q on 2023-07-31. Actions: {'SELL_NEARBY': 323, 'SELL_NOW': 261, 'HOLD': 20}
  - forecast-only *hold 7d vs sell now*: said hold on 55 days, hold was actually better on 210; decision correct 65.1%, avg regret Rs 128.8/q vs Rs 125.7/q for never holding
- **holdout**: 102 days, advice best 70.6% of the time, avg regret Rs 51.1/q (always-sell-now: Rs 435.7/q), worst Rs 706.4/q on 2024-11-09. Actions: {'SELL_NEARBY': 63, 'SELL_NOW': 39}
  - forecast-only *hold 7d vs sell now*: said hold on 1 days, hold was actually better on 33; decision correct 66.7%, avg regret Rs 83.8/q vs Rs 80.3/q for never holding

## Price spikes (actual 7-day move > 30%)

| Window | Dir | Max move | Price range | Days | Actions | Advice best | Avg regret | Always-sell-now regret | Worst | Hold/sell call correct |
|---|---|---|---|---|---|---|---|---|---|---|
| 2023-05-01 to 2023-05-08 | up | 70% | 470-670 | 8 | SELL_NOW 6, SELL_NEARBY 2 | 25.0% | Rs 116.9 | Rs 195.0 | Rs 246.0 | 0.0% |
| 2023-06-05 to 2023-06-10 | up | 50% | 1270-1470 | 6 | SELL_NEARBY 3, SELL_NOW 3 | 0.0% | Rs 237.8 | Rs 316.7 | Rs 320.0 | 0.0% |
| 2023-06-15 to 2023-06-23 | up | 99% | 1870-2670 | 9 | SELL_NOW 5, SELL_NEARBY 4 | 11.1% | Rs 744.4 | Rs 899.8 | Rs 1250.0 | 0.0% |
| 2023-07-04 to 2023-07-09 | up | 100% | 3670-5000 | 6 | HOLD 5, SELL_NEARBY 1 | 83.3% | Rs 253.0 | Rs 1663.4 | Rs 1517.8 | 100.0% |
| 2023-08-02 to 2023-08-16 | down | 54% | 3330-8000 | 13 | SELL_NOW 8, SELL_NEARBY 5 | 76.9% | Rs 31.0 | Rs 327.9 | Rs 187.7 | 100.0% |
| 2023-08-24 to 2023-08-28 | down | 46% | 1600-1730 | 5 | SELL_NOW 5 | 100.0% | Rs 0.0 | Rs 0.0 | Rs 0.0 | 100.0% |
| 2024-03-24 to 2024-03-28 | up | 59% | 800-930 | 5 | SELL_NOW 3, SELL_NEARBY 2 | 20.0% | Rs 187.5 | Rs 297.5 | Rs 336.7 | 0.0% |
| 2024-04-07 to 2024-04-11 | down | 44% | 1000-1200 | 5 | SELL_NOW 3, SELL_NEARBY 2 | 80.0% | Rs 15.1 | Rs 147.1 | Rs 75.5 | 80.0% |
| 2024-04-14 to 2024-04-20 | up | 79% | 670-860 | 7 | SELL_NEARBY 6, SELL_NOW 1 | 28.6% | Rs 106.4 | Rs 348.3 | Rs 276.7 | 28.6% |
| 2024-05-13 to 2024-05-20 | up | 125% | 800-1530 | 7 | SELL_NEARBY 7 | 100.0% | Rs 0.0 | Rs 1377.4 | Rs 0.0 | 57.1% |
| 2024-05-28 to 2024-06-04 | up | 60% | 1330-2000 | 8 | SELL_NEARBY 8 | 87.5% | Rs 21.8 | Rs 855.2 | Rs 174.2 | 25.0% |
| 2024-06-08 to 2024-06-16 | up | 107% | 2000-2670 | 8 | SELL_NEARBY 5, SELL_NOW 3 | 12.5% | Rs 948.1 | Rs 1355.4 | Rs 1646.4 | 12.5% |
| 2024-07-16 to 2024-07-24 | down | 59% | 2530-4660 | 9 | SELL_NOW 6, SELL_NEARBY 3 | 77.8% | Rs 28.3 | Rs 286.1 | Rs 220.0 | 100.0% |
| 2024-09-23 to 2024-09-27 | up | 60% | 1660-2000 | 5 | SELL_NEARBY 4, SELL_NOW 1 | 20.0% | Rs 190.4 | Rs 588.9 | Rs 380.7 | 0.0% |

## Example recommendations on real past dates

- **2023-06-26** — SELL at Srinivasapur today. It is quoting 5333 ₹/q, unusually high vs its normal +13% gap to Kolar; realistic net after ~120 transport is ~4591 vs 3330 here (about ₹12,608 more for 10 q). Holding is not worth it: expected net 2381 after spoilage. → actual after 7d: 4670; best was SELL_NEARBY (right, regret Rs 0.0/q)
- **2023-07-31** — HOLD for 7 days. Expected 12068 ₹/q on 07 Aug 2023 (range 8928-14764). After ~10% spoilage and storage that is ~10801 vs 9330 today, about ₹14,713 more for 10 q. If prices land at the low end you lose ₹13,393. → actual after 7d: 6670; best was SELL_NEARBY (wrong, regret Rs 4025.8/q)
- **2023-08-21** — SELL NOW at Kolar: 2070 ₹/q. The 7-day forecast is 1961 (range 1440-2796), worth ~1755 after spoilage and storage, which is not enough to justify waiting; best nearby realistic net is 1880. → actual after 7d: 1730; best was SELL_NOW (right, regret Rs 0.0/q)
- **2024-06-17** — SELL NOW at Kolar: 4000 ₹/q. The 7-day forecast is 3939 (range 2579-5989), worth ~3525 after spoilage and storage, which is not enough to justify waiting; best nearby realistic net is 2680. → actual after 7d: 3667; best was SELL_NOW (right, regret Rs 0.0/q)
- **2024-09-23** — SELL NOW at Kolar: 2000 ₹/q. The 7-day forecast is 1970 (range 1283-2875), worth ~1764 after spoilage and storage, which is not enough to justify waiting; best nearby realistic net is 2180. → actual after 7d: 2660; best was HOLD (wrong, regret Rs 380.7/q)
- **2024-10-21** — SELL at Srinivasapur today. It is quoting 3200 ₹/q, unusually high vs its normal -20% gap to Kolar; realistic net after ~120 transport is ~3080 vs 2000 here (about ₹10,800 more for 10 q). Holding is not worth it: expected net 1875 after spoilage. → actual after 7d: 1460; best was SELL_NEARBY (right, regret Rs 0.0/q)
- **2024-12-09** — SELL at Chickkaballapura today. It is quoting 2250 ₹/q, unusually high vs its normal +11% gap to Kolar; realistic net after ~120 transport is ~1911 vs 1330 here (about ₹5,808 more for 10 q). Holding is not worth it: expected net 1285 after spoilage. → actual after 7d: 930; best was SELL_NEARBY (right, regret Rs 0.0/q)
