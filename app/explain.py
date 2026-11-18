"""Farmer-friendly advice written by Gemini from the model's findings.

The rule-based recommendation (advice.recommend), the holdout scores and the advice backtest are sent to
Gemini, which writes short, plain advice and is allowed to disagree with the rule when the evidence is weak.
The actual future price is removed before sending, so advice for past dates never uses hindsight.

Needs GEMINI_API_KEY (environment or forecast/.env). Optional: GEMINI_MODEL (default gemini-flash-latest).
"""
from __future__ import annotations

import copy
import json
import os
import threading
from pathlib import Path
from typing import Optional

import requests

# forecast/.env, or forecast/app/.env
ENV_FILES = [Path(__file__).resolve().parents[1] / ".env", Path(__file__).resolve().parent / ".env"]
API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
ACTIONS = ["SELL_NOW", "HOLD", "SELL_NEARBY"]

SYSTEM = """You advise Indian farmers on when and where to sell their harvest.
You get a JSON of findings from a price-forecasting system for one crop, mandi and date. Write advice a farmer with
little schooling can follow.

Rules:
- Use ONLY numbers that appear in the findings. Never invent prices, dates or mandis. All prices are Rs per quintal.
- Plain words. No jargon: never say p10, p90, quantile, WAPE, model, baseline, regret, backtest.
- Weigh how reliable each part of the evidence is:
  * `track_record.forecast_vs_simple_rule`: if the forecast does NOT beat "price stays the same", the 7-day forecast
    is weak. Do not promise prices will rise or fall.
  * `track_record.hold_vs_sell_now`: if holding was rarely right, be very careful about advising HOLD.
  * `likely_range_in_7_days` is the range the price is likely to land in; a wide range means it is uncertain.
  * Nearby mandis: `reported_price` is what that mandi quoted. `realistic_price_for_you` is only an estimate,
    because small mandis often quote high every day (different grade, little volume; `normal_premium_pct` is their
    usual gap). Treat any nearby gain as unconfirmed: tell the farmer to phone a trader or commission agent there
    and confirm the rate before paying for transport.
- `system_recommendation` is what the rule-based system picked. Follow it when the evidence supports it. If the
  evidence is weak or risky, you may choose a safer action, and then say clearly why in `reason`.
- Money: give the total rupees for the farmer's quantity, rounded, written like Rs 18,600.
- headline: max 8 words. reason: 2-3 short sentences. caution: 1 sentence on the biggest risk, or empty string.
- Write in {language}."""

SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "action": {"type": "STRING", "enum": ACTIONS},
        "nearby_market": {"type": "STRING", "description": "Mandi to sell at if action is SELL_NEARBY, else empty"},
        "headline": {"type": "STRING"},
        "reason": {"type": "STRING"},
        "expected_total_rs": {"type": "NUMBER", "description": "Rough total for the whole quantity"},
        "caution": {"type": "STRING"},
        "confidence": {"type": "STRING", "enum": ["low", "medium", "high"]},
        "agrees_with_system": {"type": "BOOLEAN"},
    },
    "required": ["action", "nearby_market", "headline", "reason", "expected_total_rs", "caution", "confidence",
                 "agrees_with_system"],
}

_cache: dict = {}
_lock = threading.Lock()


class ExplainError(RuntimeError):
    pass


def _setting(name: str, default: Optional[str] = None) -> Optional[str]:
    val = os.getenv(name)
    for env in ENV_FILES:
        if val:
            break
        if env.exists():
            for line in env.read_text().splitlines():
                if line.strip().startswith(f"{name}="):
                    val = line.split("=", 1)[1].strip().strip('"').strip("'")
    return val or default


def findings(rec: dict, evaluation: dict, backtest: dict) -> dict:
    """What Gemini sees. Strips anything that happened after `as_of`."""
    fc = rec["forecast"]
    ev7 = evaluation["horizons"]["7"]["holdout_this_market"]
    bt = backtest["whole_backtest"]
    nearby = copy.deepcopy(rec["nearby_quotes"])
    return {
        "crop": rec["commodity"], "mandi": rec["market"], "state": rec["state"], "date": rec["as_of"],
        "quantity_quintals": rec["quantity_quintals"],
        "price_today_at_mandi": rec["price_today"],
        "expected_price_in_7_days": fc["forecast"],
        "likely_range_in_7_days": fc["range_p10_p90"],
        "value_if_held_7_days_after_spoilage_and_storage": rec["hold_value_expected"],
        "value_if_held_range": rec["hold_value_range"],
        "nearby_mandis_today_same_district": nearby,
        "assumptions": {
            "spoilage_pct_per_day": rec["assumptions"]["loss_per_day"] * 100,
            "storage_rs_per_quintal_per_day": rec["assumptions"]["storage_per_day"],
            "transport_to_nearby_rs_per_quintal": rec["assumptions"]["transport_nearby"],
        },
        "system_recommendation": rec["action"],
        "if_recommendation_is_wrong": rec.get("if_wrong"),
        "track_record": {
            "forecast_vs_simple_rule": {
                "forecast_error_pct": round(ev7["wape_model"] * 100, 1),
                "price_stays_same_error_pct": round(ev7["wape_naive_today"] * 100, 1),
                "forecast_beats_price_stays_same": ev7["beats_naive"],
                "actual_price_inside_likely_range_pct": round(ev7["p10_p90_coverage"] * 100),
            },
            "advice_was_best_choice_pct": round(bt["advice_was_best_pct"] * 100),
            "hold_vs_sell_now": {
                "days_system_said_hold": bt["hold_vs_sell_now"]["forecast_said_hold_days"],
                "days_holding_was_actually_better": bt["hold_vs_sell_now"]["hold_actually_better_days"],
                "hold_or_sell_call_correct_pct": round(bt["hold_vs_sell_now"]["decision_correct_pct"] * 100),
            },
            "biggest_past_loss_rs_per_quintal": bt["worst_regret_rs_per_q"],
            "days_tested": bt["days"],
        },
    }


def explain(rec: dict, evaluation: dict, backtest: dict, language: str = "simple English") -> dict:
    key = _setting("GEMINI_API_KEY")
    if not key:
        raise ExplainError("GEMINI_API_KEY is not set (environment or forecast/.env)")
    model = _setting("GEMINI_MODEL", "gemini-flash-latest")
    facts = findings(rec, evaluation, backtest)
    cache_key = (model, language, json.dumps(facts, sort_keys=True))
    with _lock:
        if cache_key in _cache:
            return _cache[cache_key]

    body = {
        "systemInstruction": {"parts": [{"text": SYSTEM.replace("{language}", language)}]},
        "contents": [{"role": "user", "parts": [{"text": json.dumps(facts, indent=1)}]}],
        "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json", "responseSchema": SCHEMA},
    }
    try:
        r = requests.post(API.format(model=model), json=body, headers={"x-goog-api-key": key}, timeout=30)
    except requests.RequestException as e:
        raise ExplainError(f"Gemini request failed: {e}") from e
    if r.status_code != 200:
        raise ExplainError(f"Gemini returned {r.status_code}: {r.text[:300]}")
    try:
        text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
        out = json.loads(text)
    except (KeyError, IndexError, ValueError) as e:
        raise ExplainError(f"Unexpected Gemini response: {r.text[:300]}") from e
    if out.get("action") not in ACTIONS:
        raise ExplainError(f"Gemini gave an unknown action: {out.get('action')}")
    names = {q["market"] for q in rec["nearby_quotes"]}
    if out["action"] == "SELL_NEARBY" and out.get("nearby_market") not in names:
        raise ExplainError(f"Gemini named a mandi that is not in the findings: {out.get('nearby_market')}")

    out["system_action"] = rec["action"]
    out["model"] = model
    with _lock:
        _cache[cache_key] = out
    return out
