"""Model correctness: no look-ahead, input groups, quantile ordering. Uses the real 2023-2024 data."""
import numpy as np
import pandas as pd
import pytest

from app import data, model

CROP, STATE, MARKET = "tomato", "Karnataka", "Kolar"


@pytest.fixture(scope="module")
def m():
    return model.CropStateModel(CROP, STATE)


def test_arrival_signals_only_use_the_past():
    idx = pd.date_range("2022-01-01", periods=800, freq="D")
    a = pd.Series(np.random.default_rng(0).uniform(100, 1000, len(idx)), index=idx)
    a.iloc[::9] = np.nan  # missing reporting days
    t = idx[500]
    before = data.arrival_signals(a, "x").loc[:t]
    changed = a.copy()
    changed.loc[changed.index > t] *= 50  # wildly different future
    after = data.arrival_signals(changed, "x").loc[:t]
    pd.testing.assert_frame_equal(before, after)


def test_feature_groups_are_switchable():
    base = model.CropStateModel(CROP, STATE, ()).feature_cols
    full = model.CropStateModel(CROP, STATE, ("weather", "arrivals")).feature_cols
    extra = set(full) - set(base)
    assert extra == set(model.FEATURE_GROUPS["weather"]) | set(model.FEATURE_GROUPS["arrivals"])
    assert not set(base) & model.EXCLUDED_FEATURES


def test_api_default_is_the_validated_choice():
    assert model.get_model(CROP, STATE).groups == model.ACTIVE_GROUPS


@pytest.mark.parametrize("h", model.HORIZONS)
def test_training_and_calibration_ignore_outcomes_after_cutoff(h):
    """Corrupt every outcome on/after the cutoff: the fitted model and the calibration margin
    for that cutoff must not change."""
    cutoff = pd.Timestamp("2024-06-01")
    m = model.CropStateModel(CROP, STATE)
    rows = m.frame(h)[m.frame(h)["market"] == MARKET].tail(5)
    ref_pred = m._predict_rows(rows, m.fit(h, cutoff))["p50"].values
    ref_q = m.calibration(h, cutoff)

    fr = m.frame(h)
    future = fr["target_date"] >= cutoff
    fr.loc[future, "actual"] = fr.loc[future, "actual"] * 7 + 1
    fr.loc[future, "y"] = 3.0
    m._models.clear()
    m._calib.clear()
    np.testing.assert_allclose(m._predict_rows(rows, m.fit(h, cutoff))["p50"].values, ref_pred)
    assert m.calibration(h, cutoff) == pytest.approx(ref_q)


def test_walk_forward_uses_a_model_from_before_each_origin(m):
    wf = m.walk_forward(7, MARKET, start=pd.Timestamp("2024-10-01"))
    assert len(wf) > 0
    # every origin month has a model trained on targets before that month
    for month in wf["date"].dt.to_period("M").unique():
        assert (7, month.to_timestamp()) in m._models


@pytest.mark.parametrize("h", model.HORIZONS)
def test_forecast_ranges_are_ordered(m, h):
    fc = m.predict(MARKET, pd.Timestamp("2024-07-31"), h)
    lo, hi = fc["range_p10_p90"]
    assert lo <= fc["forecast"] <= hi
    assert fc["target_date"] == str((pd.Timestamp("2024-07-31") + pd.Timedelta(days=h)).date())


def test_baselines_and_score(m):
    s = model.score(m.holdout_predictions(7, MARKET))
    assert s["n"] > 50
    assert 0 < s["wape_model"] < 1 and 0 < s["wape_naive_today"] < 1
    assert 0 <= s["p10_p90_coverage"] <= 1


def test_blend_extremes():
    p = pd.DataFrame({"naive": [100.0, 200.0], "seasonal_naive": [150.0, np.nan],
                      "p10": [80.0, 150.0], "p50": [120.0, 210.0], "p90": [160.0, 300.0]})
    same = model.apply_blend(p, 1.0, 0.0)
    pd.testing.assert_frame_equal(same, p)                       # a=1, b=0: plain model
    naive = model.apply_blend(p, 0.0, 0.0)
    np.testing.assert_allclose(naive["pred"], p["naive"])        # a=b=0: tomorrow = today
    half = model.apply_blend(p, 0.0, 1.0)
    np.testing.assert_allclose(half["pred"], [150.0, 200.0])     # b=1: last year (today if missing)
    # range keeps its shape around the moved p50
    np.testing.assert_allclose(naive["p90"] / naive["p50"], p["p90"] / p["p50"])


def test_api_model_uses_blend_and_evaluation_can_switch_it_off():
    assert model.get_model(CROP, STATE).blend is True
    raw = model.CropStateModel(CROP, STATE, blend=False)
    a, b = model.blend_weights(CROP, 30)
    if (a, b) != (1.0, 0.0):
        blended = model.get_model(CROP, STATE).holdout_predictions(30, MARKET)["pred"].values
        plain = raw.holdout_predictions(30, MARKET)["pred"].values
        assert not np.allclose(blended, plain)
