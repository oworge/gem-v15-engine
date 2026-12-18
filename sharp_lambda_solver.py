import self_learning
import math

LEAGUE_RHO = {
    "premier league": -0.11,
    "championship": -0.11,
    "league one": -0.11,
    "league two": -0.10,
    "national league": -0.10,
    "serie a": -0.15,
    "ligue 1": -0.14,
    "la liga": -0.14,
    "ekstraklasa": -0.15,
    "super lig": -0.10,
    "bundesliga": -0.08,
    "eredivisie": -0.07,
    "superliga": -0.08,
    "saudi": -0.07,
}

LOWER_TIER_KEYS = ("league two", "national league", "saudi", "ekstraklasa", "superliga", "super lig")

def get_league_rho(comp_name=""):
    if isinstance(comp_name, dict):
        comp_name = comp_name.get("name") or comp_name.get("caption") or comp_name.get("code") or ""
    c = str(comp_name or "").lower()
    for k, v in LEAGUE_RHO.items():
        if k in c:
            return v
    return self_learning.get_evolved_rho(comp_name, -0.11)

def get_tier_weights(comp_name=""):
    if isinstance(comp_name, dict):
        comp_name = comp_name.get("name") or comp_name.get("caption") or comp_name.get("code") or ""
    c = str(comp_name or "").lower()
    if any(k in c for k in LOWER_TIER_KEYS):
        return 0.72, 0.28
    return 0.55, 0.45

def blend_market_implied_lambdas(lh_model, la_model, hd, dd_o, ad, o25_odds=None, u25_odds=None, comp_name=None, **kwargs):
    try:
        if not (hd and ad and float(hd) > 1.02 and float(ad) > 1.02):
            return lh_model, la_model
        hd, ad = float(hd), float(ad)
        ih, ia = 1.0 / hd, 1.0 / ad
        idr = (1.0 / float(dd_o)) if (dd_o and float(dd_o) > 1.02) else 0.27
        vig = ih + ia + idr
        ph, pa = ih / vig, ia / vig

        tot_g = float(lh_model) + float(la_model)
        if o25_odds and u25_odds and float(o25_odds) > 1.02 and float(u25_odds) > 1.02:
            io, iu = 1.0 / float(o25_odds), 1.0 / float(u25_odds)
            p_o25 = io / (io + iu)
            tot_g = max(1.45, min(4.20, 1.35 + 2.55 * p_o25))

        share_h = min(0.82, max(0.18, ph / max(1e-6, ph + pa)))
        lh_mkt = tot_g * share_h
        la_mkt = tot_g * (1.0 - share_h)

        w_mkt, w_mod = get_tier_weights(comp_name)
        w_mkt, w_mod = self_learning.get_evolved_tier_weights(comp_name, w_mkt, w_mod)
        return round(w_mkt * lh_mkt + w_mod * float(lh_model), 4), round(w_mkt * la_mkt + w_mod * float(la_model), 4)
    except Exception:
        return lh_model, la_model
