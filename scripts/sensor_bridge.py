"""Bridge between the ESP32 storage sensor (USB serial) and the forecast app.

- Reads JSON lines from the ESP32 (firmware: esp32/sensors-usb) and appends them to
  data/sensors/readings_<YYYY-MM-DD>.csv, which the API reads (/sensors/latest, /recommend?use_sensors=true).
- Every few minutes asks the API for today's advice and sends it to the ESP32 OLED.
- --simulate produces realistic readings without a board (for demos and testing).

Usage (from forecast/):
    .venv/bin/python -m scripts.sensor_bridge                       # auto-detect the ESP32 port
    .venv/bin/python -m scripts.sensor_bridge --port /dev/cu.usbserial-0001
    .venv/bin/python -m scripts.sensor_bridge --simulate            # no board needed
    .venv/bin/python -m scripts.sensor_bridge --simulate --sim-spoil   # gas rises over ~20 min
Options: --commodity tomato --market Kolar --api http://localhost:8010 --advice-every 10

On a Mac, prefix with `caffeinate -i` so the laptop doesn't sleep and pause logging:
    caffeinate -i .venv/bin/python -m scripts.sensor_bridge
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import math
import random
import sys
import threading
import time
from datetime import datetime, timezone

import requests

from app import sensors

PORT_PATTERNS = ["/dev/cu.usbserial*", "/dev/cu.SLAB_USBtoUART*", "/dev/cu.wchusbserial*",
                 "/dev/cu.usbmodem*", "/dev/ttyUSB*", "/dev/ttyACM*"]


def find_port() -> str:
    for pat in PORT_PATTERNS:
        hits = sorted(glob.glob(pat))
        if hits:
            return hits[0]
    sys.exit("No ESP32 serial port found. Plug it in, pass --port, or use --simulate.")


def append(row: dict) -> None:
    sensors.SENSOR_DIR.mkdir(parents=True, exist_ok=True)
    path = sensors.SENSOR_DIR / f"readings_{datetime.now(timezone.utc):%Y-%m-%d}.csv"
    new = not path.exists()
    with path.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=sensors.COLUMNS)
        if new:
            w.writeheader()
        w.writerow({k: row.get(k) for k in sensors.COLUMNS})


def advice_lines(api: str, commodity: str, market: str) -> list:
    """Three short lines for a 128x64 OLED (about 21 chars each)."""
    try:
        r = requests.get(f"{api}/recommend", params={"commodity": commodity, "market": market,
                                                      "use_sensors": "true"}, timeout=60)
        r.raise_for_status()
        rec = r.json()
    except Exception as e:  # API down or still training: say so on the screen
        return ["Advice unavailable", "API offline", str(e)[:21]]
    action = {"HOLD": "HOLD 7 days", "SELL_NOW": "SELL NOW", "SELL_NEARBY": "SELL NEARBY"}.get(rec["action"], rec["action"])
    fc = rec["forecast"]
    head = f"{commodity.title()} @ {market}"[:21]
    tail = f"Rs{rec['price_today']:.0f}->{fc['forecast']:.0f} 7d"
    if rec.get("storage", {}).get("spoilage_alert"):
        tail = "Spoilage alert!"
    return [head, action, tail[:21]]


class Simulator:
    """Plausible storage-room readings: daily temperature cycle, humidity opposite to it,
    gas around a baseline with noise; --sim-spoil ramps gas up after a few minutes."""

    def __init__(self, spoil: bool):
        self.t0 = time.time()
        self.spoil = spoil

    def read(self) -> dict:
        hour = datetime.now().hour + datetime.now().minute / 60
        cyc = math.sin((hour - 9) / 24 * 2 * math.pi)
        mins = (time.time() - self.t0) / 60
        ramp = max(0.0, min(1.0, (mins - 3) / 20)) if self.spoil else 0.0
        return {"temp": round(28 + 4 * cyc + random.gauss(0, 0.3), 1),
                "hum": round(48 - 10 * cyc + random.gauss(0, 1.0), 1),
                "gas": int(420 * (1 + 0.8 * ramp) + random.gauss(0, 12))}


class AdviceFetcher(threading.Thread):
    """Fetches advice in the background so a slow or offline API never stalls sensor logging."""

    def __init__(self, args):
        super().__init__(daemon=True)
        self.args, self.lines, self.version = args, None, 0
        self.lock = threading.Lock()

    def run(self):
        while True:
            lines = advice_lines(self.args.api, self.args.commodity, self.args.market)
            with self.lock:
                self.lines, self.version = lines, self.version + 1
            print("Advice ->", " | ".join(lines), flush=True)
            time.sleep(self.args.advice_every * 60)

    def latest(self):
        with self.lock:
            return self.version, self.lines


def run(args) -> None:
    sim = Simulator(args.sim_spoil) if args.simulate else None
    device = "simulated" if sim else None
    ser = None
    sent_version = 0
    last_sim = 0.0
    fetcher = AdviceFetcher(args)
    fetcher.start()
    print(f"Logging to {sensors.SENSOR_DIR}/readings_<date>.csv  (Ctrl+C to stop)")

    while True:
        if sim is None and ser is None:
            try:
                import serial  # pyserial
                port = args.port or find_port()
                ser = serial.Serial()
                ser.port, ser.baudrate, ser.timeout = port, 115200, 1
                ser.dtr = ser.rts = False          # don't reset the board when opening the port
                ser.open()
                device = port.rsplit("/", 1)[-1]
                sent_version = 0                   # resend the current advice after (re)connecting
                print(f"Connected to {port}")
            except Exception as e:
                print(f"Waiting for ESP32 ({e}); retrying in 5 s", flush=True)
                ser = None
                time.sleep(5)
                continue

        version, lines = fetcher.latest()
        if ser and lines and version != sent_version:
            try:
                ser.write(("ADV|" + "|".join(l.replace("|", "/") for l in lines) + "\n").encode())
                sent_version = version
            except Exception as e:
                print(f"Lost connection ({e}); reconnecting", flush=True)
                ser = None
                continue

        if sim:
            if time.time() - last_sim < 5:
                time.sleep(0.5)
                continue
            last_sim = time.time()
            msg = {"type": "reading", **sim.read()}
        else:
            try:
                raw = ser.readline().decode(errors="replace").strip()
            except Exception as e:
                print(f"Lost connection ({e}); reconnecting", flush=True)
                ser = None
                continue
            if not raw.startswith("{"):
                continue
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                continue
        if msg.get("type") != "reading":
            continue
        row = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), "device": device,
               "temp": msg.get("temp"), "hum": msg.get("hum"), "gas": msg.get("gas"),
               "simulated": bool(sim)}
        append(row)
        print(f"{row['ts']}  temp={row['temp']}  hum={row['hum']}  gas={row['gas']}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port")
    ap.add_argument("--simulate", action="store_true", help="no board: generate readings")
    ap.add_argument("--sim-spoil", action="store_true", help="with --simulate: gas rises like ripening produce")
    ap.add_argument("--commodity", default="tomato")
    ap.add_argument("--market", default="Kolar")
    ap.add_argument("--api", default="http://localhost:8010")
    ap.add_argument("--advice-every", type=float, default=10, help="minutes between advice updates")
    try:
        run(ap.parse_args())
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()
