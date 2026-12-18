import ast, pathlib

quant_code = '''import math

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

def score_fixture_quant(item: dict) -> dict:
    """
    Computes calibrated market probabilities, true EV%, fractional Kelly %,
    and confluence grade from expected goals (xg_h, xg_a) + market odds.
    """
    od = max(1.02, float(item.get("od") or 1.75))
    mk = str(item.get("mk") or "").strip()
    mk_low = mk.lower()

    # 1. Estimate expected goals (xg_h, xg_a) from inputs or market-implied baseline
    xg_h = float(item.get("xg_h") or 0.0)
    xg_a = float(item.get("xg_a") or 0.0)
    if xg_h <= 0.0 or xg_a <= 0.0:
        base_p = min(0.92, max(0.15, float(item.get("pr") or 65) / 100.0))
        if "(1x)" in mk_low:
            xg_h, xg_a = 1.65 + (base_p - 0.70), 1.05 - (base_p - 0.70) * 0.5
        elif "(x2)" in mk_low:
            xg_h, xg_a = 1.05 - (base_p - 0.70) * 0.5, 1.65 + (base_p - 0.70)
        elif "over 1.5" in mk_low or "over 2.5" in mk_low:
            xg_h, xg_a = 1.60 + (base_p - 0.75) * 0.8, 1.35 + (base_p - 0.75) * 0.8
        elif "btts" in mk_low or "both teams" in mk_low:
            xg_h, xg_a = 1.55, 1.45
        else:
            xg_h, xg_a = 1.55, 1.15

    # 2. CIRF rest/congestion adjustment (< 72h turnaround dampens attack output by 8%)
    rest_h = float(item.get("rest_hours_h") or 96.0)
    rest_a = float(item.get("rest_hours_a") or 96.0)
    if rest_h < 72.0:
        xg_h *= 0.92
    if rest_a < 72.0:
        xg_a *= 0.92

    # 3. Build 0..7 Dixon-Coles bivariate Poisson scoreline matrix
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

    # 4. Map target market probability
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

    # 5. De-vigged market shrinkage blend (65% model / 35% fair market) to curb false precision
    raw_imp = 1.0 / od
    vig_factor = float(item.get("market_vig") or 1.055)
    fair_mkt_p = min(0.95, max(0.05, raw_imp / vig_factor))
    cal_p = min(0.94, max(0.08, (0.65 * model_p) + (0.35 * fair_mkt_p)))

    fair_odds = round(1.0 / cal_p, 2)
    ev_pct = round(((cal_p * od) - 1.0) * 100.0, 2)

    # 6. Quarter-Kelly stake capped to GEM 1.0% - 3.0% compounding band
    b = od - 1.0
    full_kelly = max(0.0, ((b * cal_p) - (1.0 - cal_p)) / max(b, 0.01))
    rec_stake_pct = round(min(3.0, max(0.0, full_kelly * 0.25 * 100.0)), 2)

    # 7. Confluence grade & pass flag (Over 1.5 floor >= 72% + positive EV >= 1.5%)
    passed = (ev_pct >= 1.5) and (p_o15 >= 0.72 or "under" in mk_low)
    grade = "A+" if (ev_pct >= 5.0 and cal_p >= 0.75) else ("A" if passed else "WATCH")

    out = dict(item)
    out["pr"] = int(round(cal_p * 100))
    out["fair_odds"] = fair_odds
    out["ev"] = ev_pct
    out["ai_edge"] = ev_pct
    out["kelly_pct"] = rec_stake_pct
    out["p_o15"] = round(p_o15 * 100, 1)
    out["xg_h"] = round(xg_h, 2)
    out["xg_a"] = round(xg_a, 2)
    out["grade"] = grade
    out["passed_filter"] = passed
    return out
'''

ast.parse(quant_code)
pathlib.Path("gem_quant_predict.py").write_text(quant_code, encoding="utf-8")

tabs_path = pathlib.Path("gem_tabs.py")
tabs_src = tabs_path.read_text(encoding="utf-8")

if "from gem_quant_predict import score_fixture_quant" not in tabs_src:
    tabs_src = "from gem_quant_predict import score_fixture_quant\n" + tabs_src

# Wire score_fixture_quant into _build_slate_payload
old_loop = '''    for idx, item in enumerate(SLATE_ITEMS):
        od = float(item["od"])
        pr = int(item["pr"])
        fair = round(100.0 / max(pr, 1), 2)
        edge = round(((od / fair) - 1.0) * 100.0, 1) if fair > 0 else 0.0
        enriched.append({**item, "idx": idx, "fair_odds": fair, "ai_edge": edge})'''

new_loop = '''    for idx, item in enumerate(SLATE_ITEMS):
        scored = score_fixture_quant({**item, "idx": idx})
        enriched.append(scored)'''

if old_loop in tabs_src:
    tabs_src = tabs_src.replace(old_loop, new_loop, 1)

# Wire score_fixture_quant into ESN live normalizer return if present
tabs_src = tabs_src.replace(
    '    return {\n        "id": fid,',
    '    return score_fixture_quant({\n        "id": fid,'
)
tabs_src = tabs_src.replace(
    '        "ai_edge": edge,\n    }',
    '        "ai_edge": edge,\n    })'
)

# Show Kelly %, Grade, and xG on each fixture card in the UI
tabs_src = tabs_src.replace(
    'Prob ${{it.pr}}% · Fair ${{f}} · Edge +${{edge}}%',
    'Grade ${{it.grade||"A"}} · Prob ${{it.pr}}% · Fair ${{it.fair_odds||f}} · EV ${{Number(it.ev||edge)>=0?"+":""}}${{Number(it.ev||edge).toFixed(1)}}% · Kelly ${{Number(it.kelly_pct||1.5).toFixed(1)}}%'
)

ast.parse(tabs_src)
tabs_path.write_text(tabs_src, encoding="utf-8")
print("QUANT_PREDICTION_ENGINE_WIRED_OK")
