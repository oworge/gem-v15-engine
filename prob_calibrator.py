import math

LOWER_TIER_KEYS = ("league two", "national league", "saudi", "ekstraklasa", "superliga", "super lig")

def get_tier_weights(comp_name):
    """Returns (sharp_market_weight, model_weight) adjusted for league data reliability."""
    c = (comp_name or "").lower()
    if any(k in c for k in LOWER_TIER_KEYS):
        return 0.72, 0.28  # Lean heavier on sharp market liquidity in higher-variance tiers
    return 0.55, 0.45      # Balanced 55/45 split in top European & Championship tiers

def calibrate_probability(p_raw, a=1.04, b=1.04):
    """
    Symmetric Beta calibration to eliminate tail overconfidence on longshots
    and underconfidence on high-probability Over 1.5 / Double Chance floors.
    """
    p = min(0.985, max(0.015, float(p_raw)))
    num = (p ** a)
    den = num + ((1.0 - p) ** b)
    return round(num / max(1e-9, den), 4)