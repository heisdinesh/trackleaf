# Shelf life: how many more days will this produce stay sellable?

Standalone model, kept separate from the price-forecast app. Give it a **crop**, the **harvest time** and
**where/how it is stored**; it uses the **conditions since harvest** (history) and **expected conditions
ahead** (forecast) to estimate the remaining shelf life, and says whether holding 7 more days is safe.

```bash
cd ~/trackleaf/dev/shelflife
PY=../forecast/.venv/bin/python          # reuses the forecast service's environment

# Location weather: Open-Meteo history since harvest + 16-day forecast (location rounded to ~1 km)
$PY -m shelflife estimate --crop tomato --harvested 2026-11-14T08:00 --lat 13.14 --lon 78.13 --storage shed

# No location: constant conditions
$PY -m shelflife estimate --crop tomato --harvested 2026-11-14T08:00 --temp 32 --hum 55

# Track a batch; readings are stored as CSV; ESP32 readings are picked up automatically
$PY -m shelflife batch new --crop tomato --harvested 2026-11-14T08:00 --lat 13.14 --lon 78.13
$PY -m shelflife batch add --id <id> --temp 31 --hum 60 --gas 360     # manual reading (optional)
$PY -m shelflife batch estimate --id <id>

# Rebuild synthetic data, retrain and re-test (~10 s) -> reports/shelflife_evaluation.md
$PY -m shelflife train --batches 2000
$PY -m pytest tests -q
```

Storage: `shed` (default: ambient, +5 points humidity), `open` (+3 °C, -5 points), `cold_room` (12 °C, 90 %).

## How it works

**1. Physics (spoilage kinetics), `shelflife/kinetics.py`.** Quality starts at 100 % at harvest and is used
up every hour at a rate that rises with temperature (Q10: 2-2.5x per +10 °C), with chilling below the crop's
limit (tomato 10 °C, banana 13 °C, mango 12 °C), with humidity outside the crop's good band (dry: water loss;
too wet: rot), and with a rising gas signal. Remaining days = hours until what is left is used up under the
forecast. Range = shelf-life assumption ±20 % and Q10 uncertainty.

**2. History since harvest matters.** Five days at 33 °C use far more shelf life than five days at 22 °C, even
if today is the same. Hours since harvest are filled from, in order: ESP32 readings, manual readings,
location weather.

**3. ML on synthetic data, `shelflife/synthetic.py` + `learn.py`.** No public dataset links produce, gas
sensor, temperature, humidity and shelf life, so 2,000 storage batches are simulated in real 2023-24 hourly
weather (Kolar, Nashik, Delhi), with hidden ripeness at harvest and realistic sensor error (DHT11 ±2 °C,
humidity ±5 %, MQ-135 baseline/drift/noise). LightGBM learns remaining days from what an app can see.

| Test (387 unseen synthetic batches) | Avg error | "Hold 7 days?" right | Said hold but it spoiled |
|---|---|---|---|
| Physics (temp + humidity) | 3.5 days | 91 % | 5.9 % |
| Physics + gas | 3.0 days | 92 % | 2.6 % |
| ML, no sensor | 3.1 days | 91 % | 3.8 % |
| **ML, with gas sensor** | **2.0 days** | **97 %** | **1.9 %** |

Tomato: 1.8 days average error with physics, 0.4 with ML + gas. The gas sensor helps because it reveals
how ripe the produce already is, which temperature and humidity cannot.

## ESP32

Run the bridge (`forecast/scripts/sensor_bridge.py`); it logs to `data/sensors/readings_<date>.csv`
(temp, hum, gas). `estimate` and `batch estimate` read that log for the time since harvest automatically
(simulated readings are ignored). With 24+ hours of gas readings the gas model is used.

## Honest limits

- **Crop parameters are assumptions** from general postharvest guidance (FAO, UC Davis, Q10 studies), tuned to
  common values (e.g. tomato ~12 days at 20 °C, ~3 days at 32 °C, ~3 weeks at 12 °C), not measured. Edit
  `shelflife/crops.py` when storage trials exist.
- **ML is trained on synthetic data**, so it learns the simulator (e.g. its ripening speed-up makes ML lower
  than physics). It shows the method and the value of a gas sensor; real accuracy needs logged batches with
  the day they actually became unsellable.
- MQ-135 is not an ethylene sensor; only its rise over its own baseline is used, never ppm.
- Next: log real batches (harvest, storage, ESP32 readings, the day quality was lost), refit `crops.py` and
  retrain on real data; then feed the remaining shelf life into the selling advice.
