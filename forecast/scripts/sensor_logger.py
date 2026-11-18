"""Log the ESP32 storage sensors to CSV every N seconds and show them in the terminal.

    .venv/bin/python -m scripts.sensor_logger                 # every 10 s, port auto-detected
    .venv/bin/python -m scripts.sensor_logger --every 30 --port /dev/cu.usbserial-0001

Works with both sketches:
    text  (sensors-read / sensors-oled):  "MQ135 raw= 791 (Good) | temp=26.1 C | humidity=36.4 % | oled=OK"
    JSON  (sensors-usb):                  {"type":"reading","temp":26.1,"hum":36.4,"gas":791,...}
Each row is the average of the readings received in that interval. Rows go to
data/sensors/readings_<YYYY-MM-DD>.csv (ts in UTC), the same file format as scripts/sensor_bridge.py, so the
shelf-life model (../shelflife) and /recommend?use_sensors=true read them automatically. Ctrl+C to stop.
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import re
import sys
import time
from datetime import datetime, timezone

import serial

from app import sensors

TEXT = re.compile(r"raw=\s*(?P<gas>\d+).*?temp=\s*(?P<temp>-?[\d.]+).*?humidity=\s*(?P<hum>[\d.]+)", re.I)


def parse(line: str):
    """(temp, hum, gas) from one serial line, or None. Missing values are None."""
    line = line.strip()
    if line.startswith("{"):
        try:
            d = json.loads(line)
        except ValueError:
            return None
        if d.get("type") != "reading":
            return None
        return d.get("temp"), d.get("hum"), d.get("gas")
    m = TEXT.search(line)
    if not m:
        return None
    return float(m["temp"]), float(m["hum"]), float(m["gas"])


def find_port() -> str:
    ports = sorted(glob.glob("/dev/cu.usbserial*") + glob.glob("/dev/cu.SLAB*") + glob.glob("/dev/ttyUSB*"))
    if not ports:
        sys.exit("No ESP32 serial port found. Plug the board in, or pass --port.")
    return ports[0]


def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(sum(xs) / len(xs), 1) if xs else None


def write(row: dict) -> str:
    sensors.SENSOR_DIR.mkdir(parents=True, exist_ok=True)
    path = sensors.SENSOR_DIR / f"readings_{datetime.now(timezone.utc):%Y-%m-%d}.csv"
    new = not path.exists()
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=sensors.COLUMNS)
        if new:
            w.writeheader()
        w.writerow({k: row.get(k) for k in sensors.COLUMNS})
    return str(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--every", type=float, default=10, help="seconds per logged row")
    ap.add_argument("--device", default="esp32-1")
    a = ap.parse_args()

    port = a.port or find_port()
    ser = serial.Serial(port, a.baud, timeout=1)
    print(f"Reading {port} at {a.baud} baud; one row every {a.every:g} s -> {sensors.SENSOR_DIR}/readings_<date>.csv")
    print(f"{'time':8s}  {'temp °C':>7s}  {'hum %':>6s}  {'gas':>6s}  {'gas vs start':>12s}  {'n':>2s}")
    first_gas, buf, t_next = None, [], time.time() + a.every
    try:
        while True:
            got = parse(ser.readline().decode(errors="replace"))
            if got:
                buf.append(got)
            if time.time() < t_next:
                continue
            t_next += a.every
            if not buf:
                print(f"{datetime.now():%H:%M:%S}  no readings in the last {a.every:g} s (check the sketch / cable)")
                continue
            temp, hum, gas = (mean([b[i] for b in buf]) for i in range(3))
            n, buf = len(buf), []
            if first_gas is None and gas:
                first_gas = gas
            rise = f"{gas / first_gas - 1:+.0%}" if gas and first_gas else "-"
            path = write({"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), "device": a.device,
                          "temp": temp, "hum": hum, "gas": gas, "simulated": False})
            print(f"{datetime.now():%H:%M:%S}  {temp!s:>7}  {hum!s:>6}  {gas!s:>6}  {rise:>12}  {n:>2}", flush=True)
    except KeyboardInterrupt:
        print(f"\nStopped. Data in {path if 'path' in dir() else sensors.SENSOR_DIR}")
    finally:
        ser.close()


if __name__ == "__main__":
    main()
