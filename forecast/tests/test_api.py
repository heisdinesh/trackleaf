"""API smoke tests (startup warm-up is not run by a plain TestClient)."""
import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
Q = {"commodity": "tomato", "market": "Kolar", "state": "Karnataka", "as_of": "2024-07-31"}


def test_meta():
    r = client.get("/meta")
    assert r.status_code == 200
    assert "tomato" in r.json()["commodities"] and r.json()["horizons"] == [7, 30]


@pytest.mark.parametrize("h", [7, 30])
def test_forecast(h):
    r = client.get("/forecast", params={**Q, "horizon": h})
    assert r.status_code == 200, r.text
    fc = r.json()
    lo, hi = fc["range_p10_p90"]
    assert lo <= fc["forecast"] <= hi and fc["horizon_days"] == h


def test_recommend_has_cost_of_being_wrong_for_every_action():
    r = client.get("/recommend", params={**Q, "quantity_quintals": 10})
    assert r.status_code == 200, r.text
    rec = r.json()
    assert rec["action"] in {"HOLD", "SELL_NOW", "SELL_NEARBY"}
    assert rec["if_wrong"] == rec["if_wrong_by_action"][rec["action"]]
    assert set(rec["if_wrong_by_action"]) == {"HOLD", "SELL_NOW", "SELL_NEARBY"}
    for w in rec["if_wrong_by_action"].values():
        assert w["loss_total"] >= 0


def test_unknown_market_is_404():
    r = client.get("/recommend", params={**Q, "market": "Nowhere"})
    assert r.status_code == 404


def test_districts_and_district_plan():
    ds = client.get("/districts", params={"commodity": "tomato"}).json()
    kolar = next(d for d in ds if d["district"] == "Kolar")
    assert "Kolar" in kolar["markets"]
    r = client.get("/district_plan", params={"commodity": "tomato", "state": "Karnataka", "district": "Kolar",
                                             "as_of": "2024-10-01", "quantity_quintals": 10})
    assert r.status_code == 200, r.text
    p = r.json()
    assert p["action"] in {"HOLD", "SELL_NOW"} and p["market"] in kolar["markets"]
    assert client.get("/district_plan", params={"commodity": "tomato", "state": "Karnataka",
                                                "district": "Atlantis"}).status_code == 404


def test_harvest_after_advice_date_is_rejected():
    r = client.get("/district_plan", params={"commodity": "tomato", "state": "Karnataka", "district": "Kolar",
                                             "as_of": "2024-10-01", "harvested": "2024-10-05"})
    assert r.status_code == 422


def test_shelf_life_mode(monkeypatch):
    """Shelf-life mode with constant fake weather (no network): hot storage blocks holding, a cold room
    allows it, and the standard plan is untouched."""
    import pandas as pd
    from app import shelf

    def fake(temp, hum):
        def _w(lat, lon, start, end):
            ts = pd.date_range(pd.Timestamp(start), pd.Timestamp(end) + pd.Timedelta(hours=23), freq="1h")
            return pd.DataFrame({"ts": ts, "temp": temp, "hum": hum})
        return _w

    base = {"commodity": "tomato", "state": "Karnataka", "district": "Kolar", "as_of": "2024-10-01",
            "quantity_quintals": 10}
    standard = client.get("/district_plan", params=base).json()
    assert "shelf_life" not in standard

    monkeypatch.setattr(shelf, "_weather", fake(34.0, 60.0))
    hot = client.get("/district_plan", params={**base, "shelf_life": True}).json()
    assert hot["shelf_life"]["remaining_days"] < 7 and hot["hold_possible"] is False
    assert hot["shelf_life"]["loss_per_day"] > hot["shelf_life"]["base_loss_per_day"]

    cold = client.get("/district_plan", params={**base, "shelf_life": True, "storage": "cold_room"}).json()
    assert cold["shelf_life"]["remaining_days"] > 7 and cold["hold_possible"] is True
    assert client.get("/district_plan", params={**base, "shelf_life": True, "storage": "fridge"}).status_code == 422
