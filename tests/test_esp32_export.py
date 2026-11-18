"""The ESP32 copy of the shelf-life model must match the Python one.

Builds tests/esp32_host.cpp (the device code compiled for this computer) and checks:
  1. tree predictions vs LightGBM on the synthetic feature rows
  2. features + physics + ML from hourly readings vs synthetic._features (conditions ahead = mean of
     the last 24 h, as on the device)
Skipped when no C++ compiler or no exported header is available.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from shelflife import crops, learn, synthetic
from shelflife.store import ROOT

TESTS = Path(__file__).resolve().parent
HEADER = TESTS.parents[1] / "esp32" / "shelflife-usb" / "shelf_model.h"
CXX = shutil.which("c++") or shutil.which("g++") or shutil.which("clang++")

pytestmark = pytest.mark.skipif(not (CXX and HEADER.exists() and (ROOT / "model_gas.txt").exists()),
                                reason="needs a C++ compiler, the trained models and the exported header")


@pytest.fixture(scope="module")
def host(tmp_path_factory):
    exe = tmp_path_factory.mktemp("esp32") / "host"
    subprocess.run([CXX, "-O2", "-std=c++11", "-o", str(exe), str(TESTS / "esp32_host.cpp")], check=True)
    return exe


def run(exe, text: str) -> list:
    out = subprocess.run([str(exe)], input=text, capture_output=True, text=True, check=True).stdout
    return [list(map(float, line.split())) for line in out.strip().splitlines()]


def test_trees_match_lightgbm(host):
    df = pd.read_csv(ROOT / "synthetic_batches.csv")
    df = df.sample(min(len(df), 1500), random_state=0)
    gas, nogas = learn.load("gas"), learn.load("nogas")
    want_g = learn.predict(gas, df[synthetic.FEATURES])
    want_n = learn.predict(nogas, df[synthetic.NO_GAS])
    lines = "".join("P " + " ".join(repr(float(v)) for v in row) + "\n" for row in df[synthetic.FEATURES].to_numpy())
    got = np.array(run(host, lines))
    # float32 thresholds: allow a rare flipped split, but nearly all rows must be identical
    for g, w in ((got[:, 0], want_g), (got[:, 1], want_n)):
        close = np.isclose(g, w, rtol=1e-4, atol=1e-3)
        assert close.mean() > 0.995, f"{(~close).sum()} rows differ"
        assert np.abs(g - w).mean() < 0.01


@pytest.mark.parametrize("crop,hours,seed", [("tomato", 30, 1), ("tomato", 80, 2), ("banana", 50, 3),
                                             ("mango", 24, 4), ("onion", 400, 5), ("potato", 200, 6)])
def test_tracker_matches_python(host, crop, hours, seed):
    rng = np.random.default_rng(seed)
    c = crops.get(crop)
    temp = 26 + 6 * np.sin(np.arange(hours) / 24 * 2 * np.pi) + rng.normal(0, 1, hours)
    if crop == "mango":
        temp -= 16                                   # exercise chilling hours
    hum = np.clip(60 + rng.normal(0, 8, hours), 0, 100)
    gas = 200 * (1 + np.linspace(0, 0.6, hours) ** 2) + rng.normal(0, 4, hours)
    # the device stores readings as float32
    temp, hum, gas = (a.astype(np.float32).astype(float) for a in (temp, hum, gas))

    fc_t = np.full(synthetic.FORECAST_H, temp[-24:].mean())
    fc_h = np.full(synthetic.FORECAST_H, hum[-24:].mean())
    want = synthetic._features(c, hours, temp, hum, gas, fc_t, fc_h)
    want_ml = float(learn.predict(learn.load("gas"), pd.DataFrame([want])[synthetic.FEATURES])[0])

    text = f"T {synthetic.CROP_IDS[crop]} {hours}\n" + "".join(f"{t:.17g} {h:.17g} {g:.17g}\n" for t, h, g in zip(temp, hum, gas))
    got = run(host, text)[0]
    for name, g in zip(synthetic.FEATURES, got[:13]):
        assert g == pytest.approx(want[name], rel=1e-4, abs=1e-5), name
    assert got[13] == pytest.approx(want["physics_days"], rel=1e-4, abs=1e-3)
    assert got[14] == pytest.approx(want_ml, rel=1e-3, abs=1e-2)
