"""Sanity tests: physics behaves as postharvest science says, history matters, gas matters, CSV store and
ESP32 pickup work. No network (constant conditions)."""
import numpy as np
import pandas as pd
import pytest

from shelflife import cli, crops, kinetics, learn, store

H0 = pd.Timestamp("2024-05-01 08:00")


def remaining(crop, temp, hum, past_days=0.0, past_temp=None, past_hum=None, gas=None):
    c = crops.get(crop)
    now = H0 + pd.Timedelta(days=past_days)
    hist_ts = pd.date_range(H0, now, freq="1h")
    hist = pd.DataFrame({"ts": hist_ts, "temp": past_temp if past_temp is not None else temp,
                         "hum": past_hum if past_hum is not None else hum,
                         "gas": np.nan if gas is None else gas(len(hist_ts))})
    fut = pd.DataFrame({"ts": pd.date_range(now + pd.Timedelta(hours=1), periods=24 * 400, freq="1h"),
                        "temp": temp, "hum": hum})
    return kinetics.estimate(c, hist, fut, H0, now)


def test_hotter_is_shorter_for_every_crop():
    for crop in crops.CROPS:
        assert remaining(crop, 30, 90).remaining_days < remaining(crop, 20, 90).remaining_days


def test_tomato_is_best_cool_but_not_cold():
    best = remaining("tomato", 12, 90).remaining_days
    assert best > remaining("tomato", 4, 90).remaining_days     # chilling injury
    assert best > remaining("tomato", 25, 90).remaining_days


def test_onion_rots_faster_when_humid():
    assert remaining("onion", 25, 90).remaining_days < remaining("onion", 25, 65).remaining_days


def test_reference_conditions_give_reference_shelf_life():
    for crop, c in crops.CROPS.items():
        r = remaining(crop, c.t_ref, (c.rh_low + c.rh_high) / 2)
        assert r.remaining_days == pytest.approx(c.shelf_ref_days, rel=0.02)
        assert r.remaining_low < r.remaining_days < r.remaining_high


def test_history_since_harvest_matters():
    hot_past = remaining("tomato", 20, 90, past_days=3, past_temp=34)
    cool_past = remaining("tomato", 20, 90, past_days=3, past_temp=14)
    assert hot_past.quality_left < cool_past.quality_left
    assert hot_past.remaining_days < cool_past.remaining_days


def test_rising_gas_shortens_shelf_life():
    flat = remaining("tomato", 22, 90, past_days=3, gas=lambda n: np.full(n, 300.0))
    rising = remaining("tomato", 22, 90, past_days=3, gas=lambda n: np.linspace(300, 480, n))
    assert rising.gas_rise_now == pytest.approx(0.6, abs=0.1)
    assert rising.remaining_days < flat.remaining_days


def test_spoiled_produce_has_zero_days():
    assert remaining("banana", 32, 70, past_days=10).remaining_days == 0


@pytest.fixture()
def tmp_store(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "ROOT", tmp_path)
    monkeypatch.setattr(store, "BATCHES", tmp_path / "batches.csv")
    monkeypatch.setattr(store, "READINGS", tmp_path / "readings")
    monkeypatch.setattr(store, "ESP32_DIR", tmp_path / "sensors")
    return tmp_path


def test_batch_readings_and_esp32_pickup(tmp_store):
    bid = store.new_batch("tomato", "2024-05-01T08:00", None, None)
    store.add_reading(bid, 30, 60, 320, "2024-05-01T09:00")
    (tmp_store / "sensors").mkdir()
    pd.DataFrame({"ts": ["2024-05-01T05:30:00+00:00", "2024-05-01T04:00:00+00:00"],  # 11:00 / 09:30 IST
                  "device": "esp32", "temp": [31, 29], "hum": [58, 61], "gas": [330, 325],
                  "simulated": [False, True]}).to_csv(tmp_store / "sensors" / "readings_2024-05-01.csv", index=False)
    esp = store.esp32_readings(pd.Timestamp("2024-05-01T08:00"))
    assert len(esp) == 1 and esp.iloc[0]["ts"] == pd.Timestamp("2024-05-01T11:00")  # simulated row skipped
    own = pd.concat([store.readings(bid), esp], ignore_index=True)
    w = pd.DataFrame({"ts": pd.date_range("2024-05-01T08:00", periods=6, freq="1h"), "temp": 25.0, "hum": 70.0})
    h = store.history(own, w, pd.Timestamp("2024-05-01T08:00"), pd.Timestamp("2024-05-01T13:00"))
    by_hour = h.set_index(h["ts"].dt.floor("h"))["source"]
    assert by_hour[pd.Timestamp("2024-05-01T09:00")] == "manual"   # sensor/manual beats weather
    assert by_hour[pd.Timestamp("2024-05-01T11:00")] == "esp32"
    assert by_hour[pd.Timestamp("2024-05-01T08:00")] == "weather"  # weather fills the gaps


def test_cli_estimate_with_constant_conditions(tmp_store):
    r = cli.run_estimate("tomato", H0, H0 + pd.Timedelta(days=2), temp=20, hum=90)
    assert r["remaining_days"] == pytest.approx(10, abs=0.2) and r["can_hold_7_days"]


def test_trained_models_load_if_present():
    for kind in ("gas", "nogas"):
        b = learn.load(kind)
        if b is None:
            pytest.skip("run `python -m shelflife train` first")
        assert b.num_trees() > 0
