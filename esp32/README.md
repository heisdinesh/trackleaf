# ESP32 sketches

Board: ESP32 DevKit (ESP32-D0WD-V3, CP2102 USB-serial). FQBN `esp32:esp32:esp32`.

## Wiring
| Part | Pin | ESP32 |
|---|---|---|
| MQ-135 | VCC / GND / AO | VIN / GND / D34 |
| DHT11 | + / – / OUT | 3V3 / GND / D4 |
| OLED SSD1306 128x64 (I2C 0x3C) | VCC / GND / SCK / SDA | 3V3 / GND / D22 / D21 |

## Sketches
- `shelflife-usb/` – sensors-usb + **on-device shelf life** OLED page (no computer/internet needed).
  Model exported by `shelflife/scripts/export_esp32.py` (re-run after retraining); parity test:
  `shelflife/tests/test_esp32_export.py`. BOOT button: tap = next page, hold 3 s = next crop / new batch.
  Serial: `NEW|tomato|12` (new batch, harvested 12 h ago), `SHELF`, `SPEED|10` (demo: 1 h = 10 s).
- `sensors-oled/` – **main**: MQ-135 + DHT11 shown on the OLED and Serial
- `sensors-read/` – MQ-135 + DHT11 to Serial only
- `mq135-read/` – MQ-135 only
- `oled-name/` – animated name on the OLED
- `oled-hello/`, `oled-diag/` – OLED tests (diag alternates SSD1306/SH1106)
- `i2c-scan/`, `i2c-pinfind/` – I2C bus scanner / search pin pairs for the OLED
- `esp32-test/` – board check: LED blink + serial echo

## Build & upload
Libraries: `DHT sensor library`, `Adafruit Unified Sensor`, `U8g2`.
```
arduino-cli compile --fqbn esp32:esp32:esp32 sensors-oled
arduino-cli upload  -p /dev/cu.usbserial-0001 --fqbn esp32:esp32:esp32 sensors-oled
arduino-cli monitor -p /dev/cu.usbserial-0001 -c baudrate=115200
```
