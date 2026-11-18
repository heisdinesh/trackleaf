"""Storage parameters per crop.

These are ASSUMPTIONS taken from general postharvest guidance (FAO small-scale postharvest manual,
UC Davis storage recommendations, Q10 literature), not fitted to measurements. Change them here when
real storage trials are available.

shelf_ref_days  sellable life at t_ref and good humidity, for produce harvested at normal maturity
q10             spoilage speed-up per +10 °C (respiration rises 2-4x per 10 °C)
chill_t         below this, chilling injury adds damage (tropical crops)
rh_low/rh_high  humidity band that keeps produce best; outside it water loss or rot speed up spoilage
climacteric     ripening is driven by its own ethylene, so a rising gas signal means ripening is under way
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Crop:
    name: str
    shelf_ref_days: float
    t_ref: float
    q10: float
    chill_t: float
    chill_rate: float     # extra spoilage per °C below chill_t (fraction)
    rh_low: float
    rh_high: float
    dry_rate: float       # extra spoilage per 10 %RH below rh_low
    wet_rate: float       # extra spoilage per 10 %RH above rh_high
    climacteric: bool
    gas_rate: float       # extra spoilage per +100% gas rise over the stored-produce baseline


CROPS = {
    "tomato": Crop("tomato", 12, 20, 2.2, 10, 0.25, 85, 95, 0.15, 0.6, True, 0.8),
    "banana": Crop("banana", 7, 20, 2.5, 13, 0.30, 85, 95, 0.15, 0.6, True, 1.0),
    "mango": Crop("mango", 10, 20, 2.5, 12, 0.30, 85, 95, 0.15, 0.6, True, 0.9),
    "onion": Crop("onion", 90, 25, 2.0, -1, 0.0, 60, 72, 0.15, 1.2, False, 0.6),
    "potato": Crop("potato", 60, 20, 2.0, 4, 0.10, 85, 95, 0.15, 0.5, False, 0.6),
}


def get(name: str) -> Crop:
    try:
        return CROPS[name.lower()]
    except KeyError:
        raise KeyError(f"Unknown crop '{name}'. Choose from {sorted(CROPS)}") from None
