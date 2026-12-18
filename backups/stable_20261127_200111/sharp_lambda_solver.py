import math

LEAGUE_RHO = {
    "serie a": -0.15,
    "ligue 1": -0.14,
    "la liga": -0.14,
    "ekstraklasa": -0.15,
    "premier league": -0.11,
    "championship": -0.11,
    "super lig": -0.10,
    "bundesliga": -0.08,
    "eredivisie": -0.07,
    "superliga": -0.08,
    "saudi": -0.07,
}

def get_league_rho(comp_name):
    if isinstance(comp_name, dict):
        comp_name = comp_name.get("name") or comp_name.get("league") or comp_name.get("code") or ""
    c = str(comp_name or "").lower()
    for k, v in LEAGUE_RHO.items():
        if k in c:
            return v
    return -0.11

def blend_market_implied_lambdas(lh_model, la_model, hd, dd_o, ad, o25_odds=None, u25_odds=None):
    """
    Infers market-implied goal expectancies from de-vigged 1X2 (and O/U 2.5 if present)
    and blends 55% sharp market / 45% Dixon-Coles xG model before score-grid generation.
    """
    if not (hd and ad and hd > 1.02 and ad > 1.02):
        return lh_model, la_model

    ih, ia = 1.0 / hd, 1.0 / ad
    idr = (1.0 / dd_o) if (dd_o and dd_o > 1.02) else 0.27
    vig = ih + ia + idr
    ph, pa = ih / vig, ia / vig

    # Infer total goals from sharp O/U 2.5 if available, otherwise retain model total
    tot_g = lh_model + la_model
    if o25_odds and u25_odds and o25_odds > 1.02 and u25_odds > 1.02:
        io, iu = 1.0 / o25_odds, 1.0 / u25_odds
        p_o25 = io / (io + iu)
        # Smooth inverse mapping from P(Over 2.5) to total expected goals
        tot_g = max(1.45, min(4.20, 1.35 + 2.55 * p_o25))

    # Split total goals proportionally to sharp win-share superiority
    share_h = min(0.82, max(0.18, ph / max(1e-6, ph + pa)))
    lh_mkt = tot_g * share_h
    la_mkt = tot_g * (1.0 - share_h)

    lh_blend = round(0.55 * lh_mkt + 0.45 * lh_model, 4)
    la_blend = round(0.55 * la_mkt + 0.45 * la_model, 4)
    return lh_blend, la_blend
