import os, json, math, urllib.request

SHARP_BOOKS = {"pinnacle", "betfair_ex_uk", "betfair", "matchbook", "smarkets", "lowvig"}

def power_devig(odds_list):
    """Removes bookmaker overround using power method (corrects favorite-longshot bias)."""
    valid = [o for o in odds_list if o and o > 1.01]
    if len(valid) < 2:
        return []
    inv = [1.0 / o for o in valid]
    if sum(inv) <= 1.0:
        return [round(x / sum(inv), 5) for x in inv]
    lo, hi = 1.0, 4.0
    for _ in range(35):
        mid = 0.5 * (lo + hi)
        s = sum(x ** mid for x in inv)
        if s > 1.0:
            lo = mid
        else:
            hi = mid
    k = 0.5 * (lo + hi)
    probs = [x ** k for x in inv]
    tot = sum(probs)
    return [round(p / tot, 5) for p in probs]

def quarter_kelly(fair_prob, decimal_odds, max_pct=3.0):
    """Calculates Quarter-Kelly bankroll stake percentage."""
    if decimal_odds <= 1.01 or fair_prob <= 0.01:
        return 0.0
    b = decimal_odds - 1.0
    q = 1.0 - fair_prob
    f = ((b * fair_prob) - q) / b
    if f <= 0:
        return 0.0
    return round(min(max_pct, (f * 0.25) * 100.0), 2)

def fetch_multibook_odds(sport_keys=("soccer_uefa_europa_league", "soccer_uefa_europa_conference_league", "soccer_epl")):
    """Pulls multi-bookmaker odds from The Odds API when ODDS_API_KEY is configured."""
    key = os.environ.get("ODDS_API_KEY", "").strip()
    if not key:
        return {}
    out = {}
    for sk in sport_keys:
        url = f"https://api.the-odds-api.com/v4/sports/{sk}/odds/?apiKey={key}&regions=uk,eu&markets=h2h,totals&oddsFormat=decimal"
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "GEM-BookieBeater"}), timeout=6) as r:
                events = json.loads(r.read().decode())
            for ev in events:
                mkey = f"{ev.get('home_team','')} vs {ev.get('away_team','')}".lower()
                out[mkey] = ev.get("bookmakers", [])
        except Exception:
            continue
    return out

def evaluate_market_edge(home_name, away_name, model_probs, fallback_odds, multibook_map=None):
    """
    Compares sharp de-vigged consensus + V20 model against best soft book price.
    Returns best +EV play, bookmaker name, arb flag, and Quarter-Kelly stake %.
    """
    bms = (multibook_map or {}).get(f"{home_name} vs {away_name}".lower(), [])
    best_px = {"H": (fallback_odds.get("H", 0), "Market"), "D": (fallback_odds.get("D", 0), "Market"), "A": (fallback_odds.get("A", 0), "Market")}
    sharp_px = None

    for bm in bms:
        bkey = bm.get("key", "").lower()
        btitle = bm.get("title", bkey)
        for mkt in bm.get("markets", []):
            if mkt.get("key") != "h2h":
                continue
            oc = {o["name"]: float(o["price"]) for o in mkt.get("outcomes", [])}
            ph, pd, pa = oc.get(home_name, 0), oc.get("Draw", 0), oc.get(away_name, 0)
            if ph > best_px["H"][0]: best_px["H"] = (ph, btitle)
            if pd > best_px["D"][0]: best_px["D"] = (pd, btitle)
            if pa > best_px["A"][0]: best_px["A"] = (pa, btitle)
            if bkey in SHARP_BOOKS and ph > 1.01 and pd > 1.01 and pa > 1.01:
                sharp_px = (ph, pd, pa)

    # Blend sharp de-vigged fair probability (65%) with calibrated V20 model (35%) when sharp line exists
    if sharp_px:
        sp = power_devig(sharp_px)
        fair = {
            "H": 0.65 * sp[0] + 0.35 * model_probs["H"],
            "D": 0.65 * sp[1] + 0.35 * model_probs["D"],
            "A": 0.65 * sp[2] + 0.35 * model_probs["A"],
        }
        src = "Sharp-DeVig+V20"
    else:
        fair = model_probs
        src = "V20-Calibrated"

    # Check 3-way Arbitrage across best available prices
    arb_sum = sum((1.0 / best_px[k][0]) for k in ("H", "D", "A") if best_px[k][0] > 1.01)
    is_arb = (0.5 < arb_sum < 0.992)
    arb_roi = round(((1.0 / arb_sum) - 1.0) * 100.0, 2) if is_arb else 0.0

    # Find highest +EV side
    best_side = None
    for side, label in (("H", f"{home_name} Win"), ("A", f"{away_name} Win"), ("D", "Match Draw (X)")):
        px, book = best_px[side]
        p = fair[side]
        if px <= 1.05:
            continue
        ev = round((p * px - 1.0) * 100.0, 2)
        kelly = quarter_kelly(p, px)
        cand = {"side": side, "selection": label, "odds": round(px, 2), "book": book, "fair_prob": round(p * 100, 1), "ev_pct": ev, "kelly_pct": kelly, "is_arb": is_arb, "arb_roi": arb_roi, "source": src}
        if not best_side or cand["ev_pct"] > best_side["ev_pct"]:
            best_side = cand

    return best_side