import math

LEAGUE_RHO = {
    "premier_league": -0.075,
    "serie_a": -0.105,
    "la_liga": -0.095,
    "bundesliga": -0.055,
    "ligue_1": -0.085,
    "cup": -0.090,
    "default": -0.080
}

def dixon_coles_tau(x, y, lam_h, lam_a, rho):
    if x == 0 and y == 0:
        return 1.0 - (lam_h * lam_a * rho)
    elif x == 0 and y == 1:
        return 1.0 + (lam_h * rho)
    elif x == 1 and y == 0:
        return 1.0 + (lam_a * rho)
    elif x == 1 and y == 1:
        return 1.0 - rho
    return 1.0

def score_matrix(lam_h, lam_a, league="default", max_goals=7):
    rho = LEAGUE_RHO.get(league.lower().replace(" ", "_"), LEAGUE_RHO["default"])
    probs = {}
    total = 0.0
    for h in range(max_goals + 1):
        for a in range(max_goals + 1):
            p = (math.exp(-lam_h) * (lam_h ** h) / math.factorial(h)) * \
                (math.exp(-lam_a) * (lam_a ** a) / math.factorial(a)) * \
                dixon_coles_tau(h, a, lam_h, lam_a, rho)
            probs[(h, a)] = max(p, 0.0)
            total += probs[(h, a)]
    for k in probs:
        probs[k] /= total
    p_home = sum(v for (h, a), v in probs.items() if h > a)
    p_draw = sum(v for (h, a), v in probs.items() if h == a)
    p_away = sum(v for (h, a), v in probs.items() if h < a)
    p_o15 = sum(v for (h, a), v in probs.items() if (h + a) >= 2)
    p_btts = sum(v for (h, a), v in probs.items() if h >= 1 and a >= 1)
    top_cs = sorted(probs.items(), key=lambda x: x[1], reverse=True)[:4]
    return {
        "league": league, "rho_used": rho,
        "1": round(p_home, 4), "X": round(p_draw, 4), "2": round(p_away, 4),
        "1X": round(p_home + p_draw, 4), "X2": round(p_away + p_draw, 4),
        "over_1_5": round(p_o15, 4), "btts_yes": round(p_btts, 4),
        "fair_odds": {
            "1": round(1 / p_home, 2), "X": round(1 / p_draw, 2), "2": round(1 / p_away, 2),
            "1X": round(1 / (p_home + p_draw), 2), "X2": round(1 / (p_away + p_draw), 2)
        },
        "top_cs": [{"score": f"{h}-{a}", "prob": f"{v*100:.1f}%", "fair_odds": round(1/v, 2)} for (h, a), v in top_cs]
    }

def fractional_kelly(bankroll, decimal_odds, true_prob, fraction=0.25, max_cap=0.05):
    b = decimal_odds - 1.0
    if b <= 0:
        return {"stake": 0.0, "ev_pct": 0.0}
    q = 1.0 - true_prob
    full_k = (b * true_prob - q) / b
    ev_pct = round(((decimal_odds * true_prob) - 1.0) * 100, 2)
    if full_k <= 0:
        return {"stake": 0.0, "kelly_pct": 0.0, "ev_pct": ev_pct, "action": "NO BET (Negative EV)"}
    rec_pct = min(full_k * fraction, max_cap)
    return {
        "stake": round(bankroll * rec_pct, 2),
        "kelly_pct": round(rec_pct * 100, 2),
        "ev_pct": ev_pct,
        "action": "EXECUTE"
    }
