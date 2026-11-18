"""Turn a 7-day forecast into HOLD / SELL_NOW / SELL_NEARBY advice, and backtest it."""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from functools import lru_cache
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from . import data
from .model import FFILL_LIMIT, CropStateModel


# Rough, adjustable cost assumptions (Rs per quintal; loss as fraction of value per day).
# These are not measured from data. Every API call can override them.
@dataclass
class Costs:
    loss_per_day: float          # spoilage / weight loss while holding
    storage_per_day: float       # ₹/quintal/day storage cost
    transport_nearby: float      # ₹/quintal extra to take produce to another mandi in the district
    min_gain: float = 0.03       # only hold if it is >3% better than the best sale today
    nearby_min_gain: float = 0.10  # only travel if >10% better: nearby quotes are thin and noisy


CROP_COSTS: Dict[str, Costs] = {
    "tomato": Costs(loss_per_day=0.015, storage_per_day=0.0, transport_nearby=120),
    "onion": Costs(loss_per_day=0.002, storage_per_day=2.0, transport_nearby=100),
    "potato": Costs(loss_per_day=0.001, storage_per_day=4.0, transport_nearby=100),
    "banana": Costs(loss_per_day=0.02, storage_per_day=0.0, transport_nearby=120),
    "mango": Costs(loss_per_day=0.02, storage_per_day=0.0, transport_nearby=150),
}

NEARBY_MAX_AGE_DAYS = 1      # a nearby price older than this is not actionable today
SPREAD_WINDOW = 90           # days used to learn a nearby market's normal premium
SPREAD_MIN_OBS = 20


def costs_for(commodity: str, **overrides) -> Costs:
    c = asdict(CROP_COSTS[commodity.lower()])
    c.update({k: v for k, v in overrides.items() if v is not None})
    return Costs(**c)


def hold_value(price_at_h, h: int, c: Costs):
    return price_at_h * (1 - c.loss_per_day * h) - c.storage_per_day * h


@lru_cache(maxsize=256)
def nearby_table(commodity: str, state: str, market: str) -> Dict[str, pd.DataFrame]:
    """Per same-district market and date:
      raw        - its reported modal price (if reported within NEARBY_MAX_AGE_DAYS)
      typical    - its normal log-premium over our market (trailing 90-day median, past only)
      effective  - what our farmer can realistically expect there, in our market's terms:
                   min(reported price, own_price * exp(today's premium - normal premium))
    Persistent premiums (different grade, tiny volumes, reporting habits) are NOT treated as
    money on the table; only an unusual premium today is."""
    panel = data.state_panel(commodity, state)
    near = data.nearby_markets(commodity, state, market)
    own = panel[market].ffill(limit=FFILL_LIMIT)
    raw = panel[near].ffill(limit=NEARBY_MAX_AGE_DAYS)
    log_spread = np.log(panel[near]).sub(np.log(own), axis=0)          # only on days the nearby market reported
    typical = log_spread.shift(1).rolling(SPREAD_WINDOW, min_periods=SPREAD_MIN_OBS).median()
    typical = typical.ffill(limit=NEARBY_MAX_AGE_DAYS)
    today = np.log(raw).sub(np.log(own), axis=0)
    effective = np.exp(np.log(own).values[:, None] + (today - typical).values)
    effective = pd.DataFrame(effective, index=panel.index, columns=near)
    effective = effective.where(effective < raw, raw)  # can never get more than the market actually quoted
    return {"raw": raw, "typical": typical, "effective": effective}


def decide(now: float, hold_exp: float, nearby_net: Optional[float], c: Costs) -> str:
    nearby_ok = nearby_net is not None and not pd.isna(nearby_net) and nearby_net > now * (1 + c.nearby_min_gain)
    sell_today_best = nearby_net if nearby_ok else now
    if hold_exp > sell_today_best * (1 + c.min_gain):
        return "HOLD"
    if nearby_ok:
        return "SELL_NEARBY"
    return "SELL_NOW"


Z90 = 1.2815515655446004  # standard-normal 90th percentile


def _norm_cdf(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def if_wrong(action: str, now: float, fc: dict, c: Costs, q: float, h: int = 7,
             nearby_net: Optional[float] = None) -> dict:
    """Forward-looking cost of the advice being wrong, for `q` quintals.

    HOLD is wrong if the price lands below break-even (selling today would have paid more); the bad
    case is the p10 price. SELL_NOW is wrong if it lands above break-even; the bad case is p90 (money
    missed by not waiting). The chance comes from a log-normal fitted to p10/p50/p90, so it is only
    as good as those ranges (their coverage is reported by /evaluation). SELL_NEARBY is wrong if the
    nearby rate is not real; then the transport cost is lost and the chance is unknown."""
    lo, hi = fc["range_p10_p90"]
    p50 = fc["forecast"]
    breakeven = (now + c.storage_per_day * h) / (1 - c.loss_per_day * h)
    sigma = max((math.log(hi) - math.log(lo)) / (2 * Z90), 1e-6)
    p_above = 1 - _norm_cdf((math.log(breakeven) - math.log(p50)) / sigma)
    if action == "HOLD":
        per_q = max(now - hold_value(lo, h, c), 0.0)
        out = {"scenario": "price_falls", "bad_case_price": lo, "chance": 1 - p_above}
    elif action == "SELL_NEARBY":
        per_q = c.transport_nearby
        out = {"scenario": "nearby_rate_not_real", "bad_case_price": None, "chance": None}
    else:
        per_q = max(hold_value(hi, h, c) - now, 0.0)
        out = {"scenario": "price_rises", "bad_case_price": hi, "chance": p_above}
    out.update({
        "breakeven_price": round(breakeven, 1),
        "loss_rs_per_q": round(per_q, 1),
        "loss_total": round(per_q * q),
        "chance": None if out["chance"] is None else round(out["chance"], 2),
    })
    return out


def recommend(m: CropStateModel, market: str, as_of: pd.Timestamp, c: Costs,
              quantity_quintals: float = 10.0, h: int = 7) -> dict:
    fc = m.predict(market, as_of, h)
    fr = m.frame(h)
    now = float(fr[(fr["market"] == market) & (fr["date"] <= as_of)].iloc[-1]["price"])
    lo, hi = fc["range_p10_p90"]
    hold_exp = hold_value(fc["forecast"], h, c)
    hold_lo, hold_hi = hold_value(lo, h, c), hold_value(hi, h, c)

    nt = nearby_table(m.commodity, m.state, market)
    quotes = []
    if as_of in nt["raw"].index:
        for mk in nt["raw"].columns:
            raw = nt["raw"].at[as_of, mk]
            if pd.isna(raw):
                continue
            typ, eff = nt["typical"].at[as_of, mk], nt["effective"].at[as_of, mk]
            quotes.append({
                "market": mk, "reported_price": float(raw),
                "normal_premium_pct": None if pd.isna(typ) else round(float(np.expm1(typ) * 100), 1),
                "realistic_price_for_you": None if pd.isna(eff) else round(float(eff), 1),
                "net_after_transport": None if pd.isna(eff) else round(float(eff - c.transport_nearby), 1),
            })
    quotes.sort(key=lambda q: -(q["net_after_transport"] or -1e9))
    best = quotes[0] if quotes and quotes[0]["net_after_transport"] is not None else None
    nearby_net = best["net_after_transport"] if best else None
    action = decide(now, hold_exp, nearby_net, c)

    q = quantity_quintals
    if action == "HOLD":
        text = (f"HOLD for {h} days. Expected {fc['forecast']:.0f} ₹/q on {pd.Timestamp(fc['target_date']):%d %b %Y} "
                f"(range {lo:.0f}-{hi:.0f}). After ~{c.loss_per_day * h:.0%} spoilage and storage that is "
                f"~{hold_exp:.0f} vs {now:.0f} today, about ₹{(hold_exp - now) * q:,.0f} more for {q:g} q. "
                f"If prices land at the low end you lose ₹{(now - hold_lo) * q:,.0f}.")
    elif action == "SELL_NEARBY":
        text = (f"SELL at {best['market']} today. It is quoting {best['reported_price']:.0f} ₹/q, unusually high vs its normal "
                f"{best['normal_premium_pct']:+.0f}% gap to {market}; realistic net after ~{c.transport_nearby:.0f} transport "
                f"is ~{nearby_net:.0f} vs {now:.0f} here (about ₹{(nearby_net - now) * q:,.0f} more for {q:g} q). "
                f"Holding is not worth it: expected net {hold_exp:.0f} after spoilage.")
    else:
        text = (f"SELL NOW at {market}: {now:.0f} ₹/q. The {h}-day forecast is {fc['forecast']:.0f} "
                f"(range {lo:.0f}-{hi:.0f}), worth ~{hold_exp:.0f} after spoilage and storage, which is not enough "
                f"to justify waiting" + (f"; best nearby realistic net is {nearby_net:.0f}." if best else ".")
                + (f" If prices land at the high end you miss ₹{(hold_hi - now) * q:,.0f}." if hold_hi > now else ""))
    return {
        "commodity": m.commodity, "state": m.state, "market": market, "as_of": str(as_of.date()),
        "action": action, "advice": text, "price_today": now,
        "forecast": fc,
        "hold_value_expected": round(hold_exp, 1), "hold_value_range": [round(hold_lo, 1), round(hold_hi, 1)],
        "nearby_quotes": quotes, "nearby_net_best": nearby_net,
        "assumptions": asdict(c), "quantity_quintals": q,
        "if_wrong": if_wrong(action, now, fc, c, q, h, nearby_net),
        # Same, for every action, so a UI showing a different (e.g. Gemini) choice can use it.
        "if_wrong_by_action": {a: if_wrong(a, now, fc, c, q, h, nearby_net)
                               for a in ("HOLD", "SELL_NOW", "SELL_NEARBY")},
    }


# ---------------- backtest ----------------
def backtest(m: CropStateModel, market: str, preds: pd.DataFrame, c: Costs, h: int = 7) -> pd.DataFrame:
    """For every origin date with a known outcome: what the advice said, what each action
    actually paid (Rs/quintal), and the regret vs the best action in hindsight."""
    p = preds[(preds["market"] == market) & preds["actual"].notna()].copy().sort_values("date")
    p = p.reset_index(drop=True)
    eff = nearby_table(m.commodity, m.state, market)["effective"]
    if eff.shape[1]:
        p["nearby_best"] = eff.max(axis=1).reindex(p["date"]).values
    else:
        p["nearby_best"] = np.nan
    p["now"] = p["price"]
    p["nearby_net"] = p["nearby_best"] - c.transport_nearby
    p["hold_exp"] = hold_value(p["pred"], h, c)
    p["action"] = [decide(n, he, nn, c) for n, he, nn in zip(p["now"], p["hold_exp"], p["nearby_net"])]
    realized = pd.DataFrame({
        "SELL_NOW": p["now"],
        "SELL_NEARBY": p["nearby_net"],
        "HOLD": hold_value(p["actual"], h, c),
    })
    p["best_action"] = realized.fillna(-np.inf).idxmax(axis=1)
    p["best_value"] = realized.max(axis=1)
    p["value"] = realized.to_numpy()[np.arange(len(p)), realized.columns.get_indexer(p["action"])]
    p["regret"] = p["best_value"] - p["value"]
    p["regret_sell_now_always"] = p["best_value"] - p["now"]
    # Forecast-only view: just "hold 7 days vs sell here now", which isolates what the forecast adds.
    p["hold_realized"] = realized["HOLD"]
    p["fc_says_hold"] = p["hold_exp"] > p["now"] * (1 + c.min_gain)
    p["hold_was_better"] = p["hold_realized"] > p["now"]
    p["price_move"] = p["actual"] / p["now"] - 1
    return p


def summarize(bt: pd.DataFrame) -> dict:
    if bt.empty:
        return {"days": 0}
    hs_regret = np.where(bt["fc_says_hold"], np.maximum(bt["now"] - bt["hold_realized"], 0),
                         np.maximum(bt["hold_realized"] - bt["now"], 0))
    return {
        "days": int(len(bt)),
        "action_counts": bt["action"].value_counts().to_dict(),
        "advice_was_best_pct": round(float((bt["action"] == bt["best_action"]).mean()), 3),
        "avg_regret_rs_per_q": round(float(bt["regret"].mean()), 1),
        "avg_regret_if_always_sell_now": round(float(bt["regret_sell_now_always"].mean()), 1),
        "worst_regret_rs_per_q": round(float(bt["regret"].max()), 1),
        "worst_regret_date": str(bt.loc[bt["regret"].idxmax(), "date"].date()),
        "hold_vs_sell_now": {
            "forecast_said_hold_days": int(bt["fc_says_hold"].sum()),
            "hold_actually_better_days": int(bt["hold_was_better"].sum()),
            "decision_correct_pct": round(float((bt["fc_says_hold"] == bt["hold_was_better"]).mean()), 3),
            "avg_regret_rs_per_q": round(float(hs_regret.mean()), 1),
            "avg_regret_if_never_hold": round(float(np.maximum(bt["hold_realized"] - bt["now"], 0).mean()), 1),
        },
    }


def spike_windows(bt: pd.DataFrame, threshold: float = 0.3, min_days: int = 5) -> List[dict]:
    """Contiguous stretches where the actual 7-day price move exceeded +/-threshold."""
    flag = bt["price_move"].abs() > threshold
    if not flag.any():
        return []
    grp = (flag != flag.shift()).cumsum()
    out = []
    for _, g in bt[flag].groupby(grp[flag]):
        if len(g) < min_days:
            continue
        s = summarize(g)
        s.update({
            "start": str(g["date"].min().date()), "end": str(g["date"].max().date()),
            "direction": "up" if g["price_move"].mean() > 0 else "down",
            "max_move_pct": round(float(g["price_move"].abs().max() * 100), 0),
            "price_range": [float(g["now"].min()), float(g["now"].max())],
        })
        out.append(s)
    return out


# ---------------- whole-district plan: where AND when to sell ----------------
def district_markets(commodity: str, state: str, district: str) -> List[str]:
    """Modelled mandis of a district, busiest (most reporting days) first."""
    panel = data.state_panel(commodity, state)
    dist = data.district_of(commodity, state)
    mk = [m for m in panel.columns if dist.get(m) == district]
    return sorted(mk, key=lambda m: -int(panel[m].notna().sum()))


# Rough shelf life at ambient storage, days from harvest (not measured; adjust per crop/variety).
SHELF_LIFE_DAYS = {"tomato": 10, "banana": 7, "mango": 10, "onion": 120, "potato": 90}

HOLD_AT = "hub"  # which mandis may be recommended for holding; chosen by scripts/evaluate_district.py


def district_plan(m: CropStateModel, district: str, as_of: pd.Timestamp, c: Costs,
                  quantity_quintals: float = 10.0, h: int = 7, hold_at: str = None,
                  horizons: tuple = None, harvested: Optional[pd.Timestamp] = None,
                  hold_allowed: Optional[bool] = None) -> dict:
    """Compare selling today at every modelled mandi of the district with holding h days and selling
    at any of them; recommend the best. Transport to any mandi in the district is assumed equal, so
    it does not change the choice. Today's prices at mandis other than the district's busiest mandi
    (the hub) are discounted by their usual premium over the hub, like nearby_table()."""
    hold_at = hold_at or HOLD_AT
    # Produce harvested long ago may not keep another h days: then holding is not an option.
    age = None if harvested is None else max(int((as_of - harvested).days), 0)
    shelf = SHELF_LIFE_DAYS.get(m.commodity)
    can_hold = age is None or shelf is None or age + h <= shelf
    if hold_allowed is not None:  # e.g. from the shelf-life model instead of the fixed table
        can_hold = hold_allowed
    horizons = horizons or model_horizons()
    markets = district_markets(m.commodity, m.state, district)
    if not markets:
        raise KeyError(f"No modelled {m.commodity} mandi in {district}, {m.state}")
    hub = markets[0]
    panel = data.state_panel(m.commodity, m.state)
    nt = nearby_table(m.commodity, m.state, hub)
    q = quantity_quintals
    rows = []
    for mk in markets:
        obs = panel[mk].loc[:as_of].dropna()
        last_date = obs.index[-1] if len(obs) else None
        fresh = last_date is not None and (as_of - last_date).days <= NEARBY_MAX_AGE_DAYS
        row = {"market": mk, "is_hub": mk == hub,
               "last_price": None if last_date is None else float(obs.iloc[-1]),
               "last_price_date": None if last_date is None else str(last_date.date()),
               "reported_today": bool(fresh), "realistic_today": None, "normal_premium_pct": None}
        if fresh:
            if mk == hub:
                row["realistic_today"] = float(obs.iloc[-1])
            elif as_of in nt["effective"].index and mk in nt["effective"].columns:
                eff, typ = nt["effective"].at[as_of, mk], nt["typical"].at[as_of, mk]
                row["realistic_today"] = None if pd.isna(eff) else round(float(eff), 1)
                row["normal_premium_pct"] = None if pd.isna(typ) else round(float(np.expm1(typ) * 100), 1)
        # A mandi that usually quotes above the hub (grade, thin volume) is discounted by that usual
        # premium, today and in the forecast; one that usually quotes below keeps its own price.
        if mk == hub:
            factor = 1.0
        else:
            typ = nt["typical"][mk].loc[:as_of].dropna() if mk in nt["typical"].columns else pd.Series(dtype=float)
            factor = None if typ.empty else float(min(1.0, np.exp(-typ.iloc[-1])))
            if row["normal_premium_pct"] is None and not typ.empty:
                row["normal_premium_pct"] = round(float(np.expm1(typ.iloc[-1]) * 100), 1)
        row["premium_discount"] = factor
        for hz in horizons:
            try:
                row[f"forecast_{hz}d"] = m.predict(mk, as_of, hz)
            except KeyError:
                row[f"forecast_{hz}d"] = None
        fc = row[f"forecast_{h}d"]
        row["realistic_forecast"] = None if fc is None or factor is None else _scaled(fc, factor)
        row["hold_value_expected"] = (None if row["realistic_forecast"] is None
                                      else round(hold_value(row["realistic_forecast"]["forecast"], h, c), 1))
        rows.append(row)

    sell = [r for r in rows if r["realistic_today"] is not None]
    hold = [r for r in rows if can_hold and r["hold_value_expected"] is not None
            and (hold_at == "all" or (hold_at == "fresh" and r["reported_today"]) or r["is_hub"])]
    if not sell and not hold:
        # No usable price this week (Agmarknet reporting gaps): say so, with the last known price and the
        # nearest districts that do have a recent price, instead of failing.
        known = [r for r in rows if r["last_price_date"]]
        last = max(known, key=lambda r: r["last_price_date"]) if known else None
        return {
            "commodity": m.commodity, "state": m.state, "district": district, "as_of": str(as_of.date()),
            "quantity_quintals": quantity_quintals, "hub": hub,
            "action": "NO_RECENT_PRICE", "market": last["market"] if last else hub,
            "last_price": None if not last else {"market": last["market"], "price": last["last_price"],
                                                 "date": last["last_price_date"]},
            "nearby_districts": districts_with_recent_price(m.commodity, m.state, district, as_of),
            "value_per_q": None, "expected_total": None, "best_sell_today": None, "best_hold": None,
            "confirm_rate_by_phone": False, "days_since_harvest": age, "shelf_life_days": shelf,
            "hold_possible": can_hold, "if_wrong": None, "outcome": None,
            "mandis": rows, "assumptions": asdict(c),
        }
    best_sell = max(sell, key=lambda r: r["realistic_today"]) if sell else None
    best_hold = max(hold, key=lambda r: r["hold_value_expected"]) if hold else None
    sell_value = best_sell["realistic_today"] if best_sell else None

    if best_hold and (sell_value is None or best_hold["hold_value_expected"] > sell_value * (1 + c.min_gain)):
        action, where, value = "HOLD", best_hold, best_hold["hold_value_expected"]
    else:
        action, where, value = "SELL_NOW", best_sell, sell_value

    # Cost of being wrong: the alternative is the best option of the other kind.
    risk = None
    if action == "HOLD" and sell_value is not None:
        risk = if_wrong("HOLD", sell_value, where["realistic_forecast"], c, q, h)
    elif action == "SELL_NOW" and best_hold:
        risk = if_wrong("SELL_NOW", sell_value, best_hold["realistic_forecast"], c, q, h)
        risk["alternative_market"] = best_hold["market"]
    unconfirmed = action == "SELL_NOW" and not where["is_hub"] and (where["normal_premium_pct"] or 0) > 0

    # For past dates: what each option actually paid, and what this plan cost vs the best of them.
    outcome = None
    options = {f"SELL_NOW|{r['market']}": r["realistic_today"] for r in sell}
    for r in rows:
        if r["realistic_forecast"] is None or not can_hold:
            continue
        actual = r[f"forecast_{h}d"]["actual"]
        if actual is not None:
            options[f"HOLD|{r['market']}"] = hold_value(actual * r["premium_discount"], h, c)
    chosen = f"{action}|{where['market']}"
    # Judge only when the outcome is known: some hold option has an actual price, or holding was
    # not possible (then the choice is among today's sale options).
    if chosen in options and (any(k.startswith("HOLD|") for k in options) or not can_hold):
        best = max(options, key=options.get)
        regret = options[best] - options[chosen]
        outcome = {"options_realized": {k: round(v, 1) for k, v in options.items()},
                   "best_action": best.split("|")[0], "best_market": best.split("|")[1],
                   "best_value": round(options[best], 1), "chosen_value": round(options[chosen], 1),
                   "regret_rs_per_q": round(regret, 1), "regret_total": round(regret * q),
                   "right": regret <= 0}

    rows.sort(key=lambda r: -(r["realistic_today"] or r["hold_value_expected"] or 0))
    return {
        "commodity": m.commodity, "state": m.state, "district": district, "as_of": str(as_of.date()),
        "quantity_quintals": q, "hub": hub,
        "action": action, "market": where["market"],
        "value_per_q": round(value, 1), "expected_total": round(value * q),
        "best_sell_today": None if not best_sell else {"market": best_sell["market"], "price": sell_value},
        "best_hold": None if not best_hold else {
            "market": best_hold["market"], "value": best_hold["hold_value_expected"],
            "forecast": best_hold["realistic_forecast"]["forecast"],
            "range_p10_p90": best_hold["realistic_forecast"]["range_p10_p90"]},
        "confirm_rate_by_phone": unconfirmed,
        "days_since_harvest": age, "shelf_life_days": shelf, "hold_possible": can_hold,
        "if_wrong": risk, "outcome": outcome,
        "mandis": rows, "assumptions": asdict(c),
    }


def districts_with_recent_price(commodity: str, state: str, district: str, as_of: pd.Timestamp,
                                limit: int = 3, max_age_days: int = 7) -> List[dict]:
    """Nearest other districts of the state where some modelled mandi reported this crop in the last
    `max_age_days` days (by distance between district centres), with that mandi's latest price."""
    panel = data.state_panel(commodity, state).loc[:as_of]
    recent = panel[panel.index > as_of - pd.Timedelta(days=max_age_days)]
    dist = data.district_of(commodity, state)
    centres = data.district_centroids()
    here = centres.get((state, district))
    out = []
    for d in sorted({dist[mk] for mk in panel.columns if mk in dist} - {district}):
        fresh = [(mk, recent[mk].dropna()) for mk in panel.columns if dist.get(mk) == d]
        fresh = [(mk, s) for mk, s in fresh if len(s)]
        if not fresh:
            continue
        mk, s = max(fresh, key=lambda x: x[1].index[-1])
        there = centres.get((state, d))
        km = None
        if here and there:
            la1, lo1, la2, lo2 = map(math.radians, (*here, *there))
            hav = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
            km = round(2 * 6371 * math.asin(math.sqrt(hav)))
        out.append({"district": d, "km": km, "market": mk, "price": float(s.iloc[-1]),
                    "date": str(s.index[-1].date())})
    out.sort(key=lambda r: (r["km"] is None, r["km"] or 0))
    return out[:limit]


def _scaled(fc: dict, f: float) -> dict:
    lo, hi = fc["range_p10_p90"]
    return {**fc, "forecast": round(fc["forecast"] * f, 1), "range_p10_p90": [round(lo * f, 1), round(hi * f, 1)],
            "actual": None if fc["actual"] is None else round(fc["actual"] * f, 1)}


def model_horizons():
    from .model import HORIZONS
    return HORIZONS
