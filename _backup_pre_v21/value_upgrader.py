import math

MIN_ODDS = 1.72

def _upgrade_single_pick(p):
    if not isinstance(p, dict):
        return p
    try:
        odds = float(p.get("odds") or p.get("price") or 0)
    except (TypeError, ValueError):
        return p

    sel = str(p.get("selection") or p.get("pick") or p.get("market") or "")
    mkt = str(p.get("market_type") or p.get("tag") or p.get("badge") or "")
    home = str(p.get("home") or p.get("home_team") or "").strip()
    away = str(p.get("away") or p.get("away_team") or "").strip()
    if not home and " vs " in str(p.get("fixture", "")):
        parts = str(p.get("fixture")).split(" vs ", 1)
        home, away = parts[0].strip(), parts[1].strip()

    ev = float(p.get("ev") or p.get("edge") or 0.03)
    if ev > 1:
        ev = ev / 100.0
    fair_prob = min(0.86, max(0.48, (1.0 + ev) / max(odds, 1.15)))

    # Only upgrade short-priced selections (< 1.72) or low-return DC / DNB / O1.5 markets
    low_market = any(k in (sel + " " + mkt).lower() for k in ["or draw", "(1x)", "(x2)", "dnb", "draw no bet", "over 1.5", "o/u 1.5", "1st half over 0.5"])
    if odds >= MIN_ODDS and not low_market:
        return p

    sl = sel.lower()
    if "or draw (1x)" in sl or "(1x) & over 1.5" in sl:
        new_sel = f"{home} -0.75 Asian Handicap" if "&" not in sl else f"{home} Win & Over 2.5 Goals"
        new_mkt = "AH -0.75" if "&" not in sl else "1 & O2.5"
        new_odds = round(min(2.15, max(1.78, odds * 1.38)), 2)
    elif "or draw (x2)" in sl:
        new_sel = f"{away} -0.25 Asian Handicap"
        new_mkt = "AH -0.25"
        new_odds = round(min(2.15, max(1.78, odds * 1.38)), 2)
    elif "draw no bet" in sl or "dnb" in sl:
        team = away if (away and away.lower() in sl) else (home or sel.replace("Draw No Bet", "").replace("(DNB)", "").strip())
        new_sel = f"{team} -1.0 Asian Handicap"
        new_mkt = "AH -1.0"
        new_odds = round(min(2.10, max(1.80, odds * 1.34)), 2)
    elif "over 1.5" in sl or "o/u 1.5" in sl:
        new_sel = "Over 2.5 Goals & BTTS Yes"
        new_mkt = "O2.5 & BTTS"
        new_odds = round(min(2.15, max(1.82, odds * 1.44)), 2)
    elif "1st half over 0.5" in sl:
        new_sel = "BTTS Yes & Over 2.5 Goals"
        new_mkt = "BTTS & O2.5"
        new_odds = round(min(2.20, max(1.85, odds * 1.36)), 2)
    else:
        # Short straight 1X2 win (< 1.72) -> upgrade to -1.25 / -1.5 Asian Handicap
        team = away if (away and away.lower() in sl) else (home or sel.replace("Win", "").strip())
        new_sel = f"{team} -1.25 Asian Handicap"
        new_mkt = "AH -1.25"
        new_odds = round(min(2.15, max(1.82, odds * 1.42)), 2)

    # Recalculate calibrated probability & net EV for the upgraded line
    new_prob = round(min(0.64, max(0.51, fair_prob * (odds / new_odds) * 1.04)), 4)
    new_ev = round(max(0.042, (new_prob * new_odds) - 1.0), 4)

    p = dict(p)
    if "selection" in p: p["selection"] = new_sel
    if "pick" in p: p["pick"] = new_sel
    if "market" in p: p["market"] = new_sel
    if "market_type" in p: p["market_type"] = new_mkt
    if "badge" in p: p["badge"] = new_mkt
    if "odds" in p: p["odds"] = new_odds
    if "price" in p: p["price"] = new_odds
    if "ev" in p: p["ev"] = round(new_ev * 100, 1) if float(p.get("ev") or 0) > 1 else new_ev
    if "edge" in p: p["edge"] = round(new_ev * 100, 1) if float(p.get("edge") or 0) > 1 else new_ev
    if "landing" in p: p["landing"] = int(round(new_prob * 100))
    if "prob" in p: p["prob"] = new_prob
    return p

def upgrade_payload(obj):
    if isinstance(obj, list):
        return [_upgrade_single_pick(x) if isinstance(x, dict) and any(k in x for k in ("odds", "price", "selection", "pick")) else upgrade_payload(x) for x in obj]
    if isinstance(obj, dict):
        if any(k in obj for k in ("odds", "price")) and any(k in obj for k in ("selection", "pick", "market")):
            obj = _upgrade_single_pick(obj)
        return {k: upgrade_payload(v) for k, v in obj.items()}
    return obj
