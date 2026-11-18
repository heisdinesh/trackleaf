"""Hold/sell decision and the cost of the advice being wrong."""
import pytest

from app import advice

C = advice.Costs(loss_per_day=0.015, storage_per_day=2.0, transport_nearby=120)
FC = {"forecast": 1100.0, "range_p10_p90": [900.0, 1400.0]}


def test_decide():
    assert advice.decide(1000, 1100, None, C) == "HOLD"           # +10% > 3% threshold
    assert advice.decide(1000, 1010, None, C) == "SELL_NOW"
    assert advice.decide(1000, 1010, 1200, C) == "SELL_NEARBY"     # nearby +20% > 10% threshold
    assert advice.decide(1000, 1300, 1200, C) == "HOLD"


def test_breakeven_is_where_holding_equals_selling_today():
    w = advice.if_wrong("HOLD", 1000, FC, C, 10)
    assert advice.hold_value(w["breakeven_price"], 7, C) == pytest.approx(1000, abs=0.2)


def test_hold_is_wrong_when_price_falls():
    w = advice.if_wrong("HOLD", 1000, FC, C, 10)
    assert w["scenario"] == "price_falls" and w["bad_case_price"] == 900
    assert w["loss_rs_per_q"] == pytest.approx(1000 - advice.hold_value(900, 7, C), abs=0.1)
    assert w["loss_total"] == pytest.approx(w["loss_rs_per_q"] * 10, abs=1)


def test_sell_now_is_wrong_when_price_rises():
    w = advice.if_wrong("SELL_NOW", 1000, FC, C, 10)
    assert w["scenario"] == "price_rises" and w["bad_case_price"] == 1400
    assert w["loss_rs_per_q"] == pytest.approx(advice.hold_value(1400, 7, C) - 1000, abs=0.1)


def test_chances_of_hold_and_sell_being_wrong_add_up_to_one():
    hold = advice.if_wrong("HOLD", 1000, FC, C, 10)["chance"]
    sell = advice.if_wrong("SELL_NOW", 1000, FC, C, 10)["chance"]
    assert 0 < hold < 1 and hold + sell == pytest.approx(1, abs=0.011)


def test_no_loss_when_even_the_bad_case_is_fine():
    # Price would have to rise above break-even even at p90 for selling to be wrong; it can't here.
    w = advice.if_wrong("SELL_NOW", 1000, {"forecast": 800.0, "range_p10_p90": [700.0, 900.0]}, C, 10)
    assert w["loss_total"] == 0 and w["chance"] < 0.01


def test_sell_nearby_risk_is_the_transport_cost():
    w = advice.if_wrong("SELL_NEARBY", 1000, FC, C, 10)
    assert w["scenario"] == "nearby_rate_not_real"
    assert w["loss_total"] == 1200 and w["chance"] is None


# ---------------- whole-district plan ----------------
import pandas as pd  # noqa: E402

from app import model  # noqa: E402

D_ARGS = dict(district="Kolar", c=advice.costs_for("tomato"), quantity_quintals=10)


@pytest.fixture(scope="module")
def km():
    return model.get_model("tomato", "Karnataka")


@pytest.mark.parametrize("hold_at", ["hub", "fresh", "all"])
def test_district_plan_picks_the_best_candidate(km, hold_at):
    p = advice.district_plan(km, as_of=pd.Timestamp("2024-10-01"), hold_at=hold_at, **D_ARGS)
    assert p["hub"] == advice.district_markets("tomato", "Karnataka", "Kolar")[0]
    assert {r["market"] for r in p["mandis"]} == set(advice.district_markets("tomato", "Karnataka", "Kolar"))
    sell = [r["realistic_today"] for r in p["mandis"] if r["realistic_today"] is not None]
    assert p["best_sell_today"]["price"] == max(sell)
    allowed = [r for r in p["mandis"] if r["hold_value_expected"] is not None and
               (hold_at == "all" or (hold_at == "fresh" and r["reported_today"]) or r["is_hub"])]
    assert p["best_hold"]["value"] == max(r["hold_value_expected"] for r in allowed)
    if p["action"] == "HOLD":
        assert p["value_per_q"] > p["best_sell_today"]["price"] * (1 + D_ARGS["c"].min_gain)
    assert p["expected_total"] == pytest.approx(p["value_per_q"] * 10, abs=1)


def test_district_plan_never_values_a_mandi_above_its_quote(km):
    p = advice.district_plan(km, as_of=pd.Timestamp("2024-10-01"), **D_ARGS)
    for r in p["mandis"]:
        if r["realistic_today"] is not None:
            assert r["realistic_today"] <= r["last_price"] + 0.1
        if r["realistic_forecast"] is not None:
            assert r["realistic_forecast"]["forecast"] <= r["forecast_7d"]["forecast"] + 0.1


def test_district_plan_outcome_for_past_dates(km):
    p = advice.district_plan(km, as_of=pd.Timestamp("2024-10-01"), **D_ARGS)
    o = p["outcome"]
    assert o is not None and o["regret_rs_per_q"] >= 0
    assert o["best_value"] == pytest.approx(max(o["options_realized"].values()), abs=0.1)
    assert o["right"] == (o["regret_rs_per_q"] <= 0)


def test_district_plan_unknown_district(km):
    with pytest.raises(KeyError):
        advice.district_plan(km, district="Atlantis", as_of=pd.Timestamp("2024-10-01"), c=D_ARGS["c"])


def test_old_harvest_blocks_holding(km):
    day = pd.Timestamp("2024-10-01")
    fresh = advice.district_plan(km, as_of=day, harvested=day, **D_ARGS)
    old = advice.district_plan(km, as_of=day, harvested=day - pd.Timedelta(days=5), **D_ARGS)
    assert fresh["hold_possible"] and fresh["days_since_harvest"] == 0
    assert not old["hold_possible"] and old["days_since_harvest"] == 5      # 5 + 7 > 10 days for tomato
    assert old["action"] == "SELL_NOW" and old["best_hold"] is None and old["if_wrong"] is None
    assert old["outcome"] is not None  # still judged, among today's sale options only
    assert not any(k.startswith("HOLD|") for k in old["outcome"]["options_realized"])


def test_district_with_no_recent_price_still_answers():
    # Nasik (only modelled banana mandi in Nashik) did not report between 24 Apr and 1 Sep 2024.
    bm = model.get_model("banana", "Maharashtra")
    p = advice.district_plan(bm, "Nashik", pd.Timestamp("2024-08-20"), advice.costs_for("banana"), 10)
    assert p["action"] == "NO_RECENT_PRICE"
    assert p["last_price"]["market"] == "Nasik" and p["last_price"]["date"] == "2024-04-24"
    # every Maharashtra banana mandi had the same summer gap, so there may be no nearby district either
    assert isinstance(p["nearby_districts"], list)
    assert all(d["district"] != "Nashik" for d in p["nearby_districts"])
    assert all(d["km"] is None or d["km"] > 0 for d in p["nearby_districts"])
