import ast, math, pathlib

sharp_code = """import math

def _poisson_pmf(k: int, lam: float) -> float:
    lam = max(0.05, float(lam))
    return math.exp(-lam) * (lam ** k) / math.factorial(k)

def _dixon_coles_tau(x: int, y: int, lh: float, la: float, rho: float = -0.11) -> float:
    if x == 0 and y == 0:
        return max(0.01, 1.0 - (lh * la * rho))
    if x == 0 and y == 1:
        return max(0.01, 1.0 + (lh * rho))
    if x == 1 and y == 0:
        return max(0.01, 1.0 + (la * rho))
    if x == 1 and y == 1:
        return max(0.01, 1.0 - rho)
    return 1.0

def _devig_market(odds_list: list, target_idx: int = 0, fallback_od: float = 1.75) -> float:
    valid = [float(o) for o in (odds_list or []) if o and float(o) > 1.01]
    if len(valid) >= 2 and 0 <= target_idx < len(valid):
        implied = [1.0 / o for o in valid]
        overround = sum(implied)
        if overround > 0:
            return min(0.96, max(0.04, implied[target_idx] / overround))
    raw_imp = 1.0 / max(1.02, float(fallback_od))
    return min(0.95, max(0.05, raw_imp / 1.045))

def compute_clv_pct(placed_odds: float, closing_odds: float) -> float:
    p_od = float(placed_odds or 0.0)
    c_od = float(closing_odds or 0.0)
    if p_od <= 1.0 or c_od <= 1.0:
        return 0.0
    return round(((p_od / c_od) - 1.0) * 100.0, 2)

def brier_score_binary(prob: float, outcome: int) -> float:
    p = min(0.999, max(0.001, float(prob)))
    y = 1.0 if int(outcome) == 1 else 0.0
    return round((p - y) ** 2, 4)

def score_fixture_quant(item: dict) -> dict:
    od = max(1.02, float(item.get("od") or 1.75))
    mk = str(item.get("mk") or "").strip()
    mk_low = mk.lower()

    # 1. Independent xG attack/defence synthesis when available, else fallback baseline
    lg_avg = max(0.9, min(1.8, float(item.get("league_avg_xg") or 1.35)))
    h_gf = float(item.get("home_xg_for") or item.get("xg_h") or 0.0)
    h_ga = float(item.get("home_xg_against") or 0.0)
    a_gf = float(item.get("away_xg_for") or item.get("xg_a") or 0.0)
    a_ga = float(item.get("away_xg_against") or 0.0)

    if h_gf > 0.0 and a_gf > 0.0 and h_ga > 0.0 and a_ga > 0.0:
        # Multiplicative attack/defence rating with home-field lift (~1.08x)
        xg_h = (h_gf / lg_avg) * (a_ga / lg_avg) * lg_avg * 1.08
        xg_a = (a_gf / lg_avg) * (h_ga / lg_avg) * lg_avg * 0.94
        has_independent_xg = True
    elif h_gf > 0.0 and a_gf > 0.0:
        xg_h, xg_a = h_gf, a_gf
        has_independent_xg = True
    else:
        base_p = min(0.92, max(0.15, float(item.get("pr") or 65) / 100.0))
        if "(1x)" in mk_low:
            xg_h, xg_a = 1.72 + (base_p - 0.70), 0.96 - (base_p - 0.70) * 0.4
        elif "(x2)" in mk_low:
            xg_h, xg_a = 0.96 - (base_p - 0.70) * 0.4, 1.72 + (base_p - 0.70)
        elif "over 1.5" in mk_low or "over 2.5" in mk_low:
            xg_h, xg_a = 1.68 + (base_p - 0.75) * 0.8, 1.44 + (base_p - 0.75) * 0.8
        elif "btts" in mk_low or "both teams" in mk_low:
            xg_h, xg_a = 1.58, 1.48
        else:
            xg_h, xg_a = 1.62, 1.12
        has_independent_xg = False

    # 2. Time-decay form, rest/congestion, and squad availability adjustments
    form_h = max(0.85, min(1.15, float(item.get("form_mult_h") or 1.0)))
    form_a = max(0.85, min(1.15, float(item.get("form_mult_a") or 1.0)))
    sq_h = max(0.80, min(1.10, float(item.get("squad_mult_h") or 1.0)))
    sq_a = max(0.80, min(1.10, float(item.get("squad_mult_a") or 1.0)))

    rest_h = float(item.get("rest_hours_h") or 96.0)
    rest_a = float(item.get("rest_hours_a") or 96.0)
    rest_h_mult = 0.92 if rest_h < 72.0 else (0.97 if rest_h < 96.0 else 1.0)
    rest_a_mult = 0.92 if rest_a < 72.0 else (0.97 if rest_a < 96.0 else 1.0)

    xg_h = max(0.20, min(4.50, xg_h * form_h * sq_h * rest_h_mult))
    xg_a = max(0.20, min(4.50, xg_a * form_a * sq_a * rest_a_mult))

    # 3. Dixon-Coles bivariate Poisson scoreline matrix (0..7 goals each side)
    p_home = p_draw = p_away = p_o15 = p_o25 = p_btts = 0.0
    total_mass = 0.0
    for i in range(8):
        pi = _poisson_pmf(i, xg_h)
        for j in range(8):
            pj = _poisson_pmf(j, xg_a)
            prob = pi * pj * _dixon_coles_tau(i, j, xg_h, xg_a)
            total_mass += prob
            if i > j:
                p_home += prob
            elif i == j:
                p_draw += prob
            else:
                p_away += prob
            if (i + j) >= 2:
                p_o15 += prob
            if (i + j) >= 3:
                p_o25 += prob
            if i >= 1 and j >= 1:
                p_btts += prob

    norm = max(total_mass, 1e-6)
    p_home, p_draw, p_away = p_home / norm, p_draw / norm, p_away / norm
    p_o15, p_o25, p_btts = p_o15 / norm, p_o25 / norm, p_btts / norm

    # 4. Target market probability & market index mapping
    market_odds = item.get("market_odds") or []
    m_idx = int(item.get("market_idx") or 0)
    if "(1x)" in mk_low or "double chance: 1x" in mk_low:
        model_p = p_home + p_draw
    elif "(x2)" in mk_low or "double chance: x2" in mk_low:
        model_p = p_away + p_draw
    elif "over 1.5" in mk_low:
        model_p = p_o15
    elif "over 2.5" in mk_low:
        model_p = p_o25
    elif "under 2.5" in mk_low:
        model_p = 1.0 - p_o25
    elif "btts" in mk_low or "both teams" in mk_low:
        model_p = p_btts
    elif str(item.get("a") or "").lower() in mk_low and str(item.get("h") or "").lower() not in mk_low:
        model_p = p_away
    else:
        model_p = p_home

    # 5. Full-market de-vigged consensus & shrinkage calibration
    fair_mkt_p = _devig_market(market_odds, m_idx, fallback_od=od)
    model_weight = 0.78 if has_independent_xg else 0.65
    cal_p = min(0.95, max(0.08, (model_weight * model_p) + ((1.0 - model_weight) * fair_mkt_p)))

    fair_odds = round(1.0 / cal_p, 2)
    ev_pct = round(((cal_p * od) - 1.0) * 100.0, 2)

    # Sharpness index (0-100): combines probability conviction, xG backing, and positive EV
    conviction = abs(cal_p - 0.5) * 2.0
    xg_bonus = 0.12 if has_independent_xg else 0.0
    ev_bonus = min(0.25, max(-0.25, ev_pct / 40.0))
    sharpness = round(min(99.0, max(35.0, (0.65 + conviction * 0.25 + xg_bonus + ev_bonus) * 100.0)), 1)

    # 6. Quarter-Kelly stake capped to GEM 1.0% - 3.0% compounding band
    b = od - 1.0
    full_kelly = max(0.0, ((b * cal_p) - (1.0 - cal_p)) / max(b, 0.01))
    rec_stake_pct = round(min(3.0, max(0.0, full_kelly * 0.25 * 100.0)), 2)

    passed = (ev_pct >= 1.0) and (p_o15 >= 0.70 or "under" in mk_low or "btts" in mk_low)
    grade = "A+" if (ev_pct >= 4.0 and cal_p >= 0.72 and sharpness >= 82.0) else ("A" if passed else "WATCH")

    out = dict(item)
    out["pr"] = int(round(cal_p * 100))
    out["fair_odds"] = fair_odds
    out["fair_mkt_prob"] = round(fair_mkt_p * 100, 1)
    out["ev"] = ev_pct
    out["ai_edge"] = ev_pct
    out["sharpness"] = sharpness
    out["has_independent_xg"] = has_independent_xg
    out["kelly_pct"] = rec_stake_pct if passed else 0.0
    out["p_o15"] = round(p_o15 * 100, 1)
    out["xg_h"] = round(xg_h, 2)
    out["xg_a"] = round(xg_a, 2)
    out["grade"] = grade
    out["passed_filter"] = passed
    return out
"""

ast.parse(sharp_code)
pathlib.Path("gem_quant_predict.py").write_text(sharp_code, encoding="utf-8")
print("SHARP_9PLUS_QUANT_ENGINE_OK")
