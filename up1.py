import pathlib
p = pathlib.Path("app.py")
txt = p.read_text(encoding="utf-8")
s1 = txt.index("def _evaluate_fixture(fx: dict) -> dict:")
e1 = txt.index("def _fetch_from_espn(date_yyyymmdd: str) -> list[dict]:")
new_eval = """def _shin_devig_3way(oh: float, od: float, oa: float) -> tuple[float, float, float]:
    inv = [1.0 / oh, 1.0 / od, 1.0 / oa]
    s = sum(inv)
    if s <= 1.0001: return inv[0] / s, inv[1] / s, inv[2] / s
    lo, hi = 0.0, 0.35
    for _ in range(30):
        z = 0.5 * (lo + hi)
        probs = [(math.sqrt(z * z + 4.0 * (1.0 - z) * (q * q / s)) - z) / (2.0 * (1.0 - z)) for q in inv]
        if sum(probs) > 1.0: lo = z
        else: hi = z
    z = 0.5 * (lo + hi)
    probs = [(math.sqrt(z * z + 4.0 * (1.0 - z) * (q * q / s)) - z) / (2.0 * (1.0 - z)) for q in inv]
    tot = sum(probs)
    return probs[0] / tot, probs[1] / tot, probs[2] / tot

def _evaluate_fixture(fx: dict) -> dict:
    home, away = fx["home"], fx["away"]
    odds_h, odds_d, odds_a = fx.get("odds_h"), fx.get("odds_d"), fx.get("odds_a")
    odds_o25, odds_u25 = fx.get("odds_o25"), fx.get("odds_u25")
    is_real = bool(fx.get("is_real_espn_odds", False))
    fair_h, fair_d, fair_a = _shin_devig_3way(odds_h, odds_d, odds_a) if (odds_h and odds_d and odds_a and odds_h > 1.01 and odds_d > 1.01 and odds_a > 1.01) else (0.44, 0.27, 0.29)
    base_xg = float(fx.get("team_total_xg") or 2.62)
    if odds_o25 and odds_u25 and odds_o25 > 1.05 and odds_u25 > 1.05 and odds_o25 != 1.90:
        inv_o, inv_u = 1.0 / odds_o25, 1.0 / odds_u25
        total_xg = 0.60 * max(1.85, min(3.45, 1.75 + (inv_o / (inv_o + inv_u)) * 1.75)) + 0.40 * base_xg
    else:
        total_xg = base_xg
    strength_ratio = max(0.14, min(0.86, (fair_h / max(0.08, (fair_h + fair_a))) + float(fx.get("form_diff") or 0.0)))
    lam_h = round(max(0.55, min(2.75, total_xg * (0.12 + 0.78 * strength_ratio))), 2)
    lam_a = round(max(0.48, min(2.50, total_xg - lam_h)), 2)
    rho, raw_grid, norm_tot = -0.11, [], 0.0
    for gh in range(7):
        ph = _poisson_pmf(gh, lam_h)
        for ga in range(7):
            pa = _poisson_pmf(ga, lam_a)
            tau = (1.0 - lam_h * lam_a * rho) if (gh == 0 and ga == 0) else ((1.0 + lam_h * rho) if (gh == 0 and ga == 1) else ((1.0 + lam_a * rho) if (gh == 1 and ga == 0) else ((1.0 - rho) if (gh == 1 and ga == 1) else 1.0)))
            cell = max(0.0, ph * pa * tau)
            norm_tot += cell
            raw_grid.append((gh, ga, cell))
    dc_h = dc_d = dc_a = p_o25 = p_u25 = p_btts = p_h_o15 = p_a_o15 = p_h_wtn = p_a_wtn = 0.0
    for gh, ga, cell in raw_grid:
        p = cell / max(1e-9, norm_tot)
        if gh > ga:
            dc_h += p
            if (gh + ga) >= 2: p_h_o15 += p
            if ga == 0: p_h_wtn += p
        elif gh == ga: dc_d += p
        else:
            dc_a += p
            if (gh + ga) >= 2: p_a_o15 += p
            if gh == 0: p_a_wtn += p
        if (gh + ga) >= 3: p_o25 += p
        else: p_u25 += p
        if gh >= 1 and ga >= 1: p_btts += p
    p_h, p_d, p_a = (0.55 * dc_h + 0.45 * fair_h, 0.55 * dc_d + 0.45 * fair_d, 0.55 * dc_a + 0.45 * fair_a) if is_real else (dc_h, dc_d, dc_a)
    p_dnb_h, p_dnb_a = p_h / max(0.05, (1.0 - p_d)), p_a / max(0.05, (1.0 - p_d))
    candidates = []
    if odds_h: candidates.append(("1X2 Result", f"{home} Win (1X2)", p_h, odds_h, is_real))
    if odds_a: candidates.append(("1X2 Result", f"{away} Win (1X2)", p_a, odds_a, is_real))
    if odds_o25 and odds_o25 != 1.90: candidates.append(("Total Goals", "Over 2.5 Match Goals", p_o25, odds_o25, is_real))
    if odds_u25 and odds_u25 != 1.90: candidates.append(("Total Goals", "Under 2.5 Match Goals", p_u25, odds_u25, is_real))
    derived = [("Result & O1.5", f"{home} Win & Over 1.5 Goals", p_h_o15), ("Result & O1.5", f"{away} Win & Over 1.5 Goals", p_a_o15), ("Draw No Bet", f"{home} Draw No Bet", p_dnb_h), ("Draw No Bet", f"{away} Draw No Bet", p_dnb_a), ("BTTS", "Both Teams to Score (Yes)", p_btts)]
    if p_h_wtn > 0.45 and abs(lam_h - lam_a) > 1.10: derived.append(("Win to Nil", f"{home} Win to Nil", p_h_wtn))
    if p_a_wtn > 0.45 and abs(lam_h - lam_a) > 1.10: derived.append(("Win to Nil", f"{away} Win to Nil", p_a_wtn))
    for cat, sel, prob in derived:
        if 0.34 <= prob <= 0.62: candidates.append((cat, sel, prob, round((1.0 / prob) * 1.045, 2), False))
    valid_routes = []
    for cat, sel, prob, dec_odds, is_lb in candidates:
        if MIN_ODDS <= dec_odds <= MAX_ODDS:
            ev_pct = round(((prob * dec_odds) - 1.0) * 100.0, 1)
            if ev_pct > 0.0:
                valid_routes.append({"market": cat, "selection": sel, "prob_pct": round(prob * 100.0, 1), "odds": round(dec_odds, 2), "ev_pct": ev_pct, "price_source": "Live Book" if is_lb else "Poisson Model"})
    valid_routes.sort(key=lambda r: (r["price_source"] == "Live Book", r["ev_pct"]), reverse=True)
    best = valid_routes[0] if valid_routes else None
    if not best:
        status, reason = "REJECTED", "No market cleared +EV inside 1.70–3.15 odds band"
        best = {"market": "1X2 Result", "selection": f"{home} vs {away} (No Value)", "prob_pct": round(max(p_h, p_a) * 100.0, 1), "odds": odds_h or odds_a or 0.0, "ev_pct": 0.0, "price_source": "Audit Only"}
    elif _is_elite_or_derby(home, away):
        status, reason = "SINGLES ONLY", "Elite H2H / Derby Variance — Blocked from Accumulators"
    else:
        status, reason = "APPROVED", "Passes +EV & 1.70–3.15 Value Gate (Dixon-Coles + Shin)"
    return {"horizon_tag": fx.get("horizon_tag", "TODAY"), "slate_day": fx.get("slate_day", _today_str()), "kickoff_gmt": fx["kickoff_gmt"], "league": fx["league"], "fixture": f"{home} v {away}", "home": home, "away": away, "lam_h": lam_h, "lam_a": lam_a, "book_1x2": f"{odds_h or '-'} / {odds_d or '-'} / {odds_a or '-'}", "market": best["market"], "selection": best["selection"], "odds": best["odds"], "prob_pct": best["prob_pct"], "ev_pct": best["ev_pct"], "price_source": best["price_source"], "status": status, "reason": reason, "acca_eligible": status == "APPROVED"}

"""
txt = txt[:s1] + new_eval + txt[e1:]
p.write_text(txt, encoding="utf-8")
print("SHARP_EVAL_PATCH_OK")
