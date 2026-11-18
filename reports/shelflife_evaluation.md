# Shelf-life model: synthetic test

5708 synthetic observations from 1937 storage batches (5 crops, real 2023-24 hourly
weather at Kolar / Nashik / Delhi, shed / open / cold room). Tested on 387 batches never used for
training. **Synthetic data:** this checks that the method works and how much a gas sensor can add; real
accuracy needs storage trials with real produce.

## All crops
| Method | Avg error (days) | Median % error | 'Hold 7 days?' right | Said hold but it spoiled |
|---|---|---|---|---|
| Physics (temp + humidity) | 3.48 | 53% | 91% | 5.9% |
| Physics + gas | 3.00 | 33% | 92% | 2.6% |
| ML, no sensor | 3.08 | 35% | 91% | 3.8% |
| ML, with gas sensor | 2.02 | 15% | 97% | 1.9% |

## Average error in days, by crop
| Crop | Test cases | Physics | Physics + gas | ML, no sensor | ML, with gas |
|---|---|---|---|---|---|
| banana | 218 | 0.90 | 0.49 | 0.55 | 0.19 |
| mango | 187 | 1.34 | 0.70 | 0.79 | 0.29 |
| onion | 250 | 7.61 | 7.18 | 7.65 | 5.33 |
| potato | 222 | 5.17 | 5.11 | 4.85 | 3.48 |
| tomato | 266 | 1.79 | 0.99 | 0.99 | 0.39 |

Why ML with gas wins here: each batch has a hidden ripeness at harvest. Temperature and humidity cannot
reveal it; the gas sensor's rise over its own baseline can.
