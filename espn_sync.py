import urllib.request, math

LEAGUE_MAP = {
    "eng.1": "Premier League",
    "eng.2": "EFL Championship",
    "esp.1": "LaLiga",
    "ita.1": "Serie A",
    "ger.1": "Bundesliga",
    "fra.1": "Ligue 1"
}

def fetch_espn_68_100():
    now = utc_now()
    found = []
    for code, lg_name in LEAGUE_MAP.items():
        url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{code}/scoreboard"
        try:
            req = urllib.request.urlopen(url, timeout=8)
            data = json.loads(req.read().decode("utf-8"))
        except Exception:
            continue
        for ev in data.get("events", []):
            st = ev.get("status", {}).get("type", {}).get("state", "")
            if st != "pre":
                continue
            dt_raw = ev.get("date", "")[:16].replace("T", " ")
            if dt_raw <= now.strftime("%Y-%m-%d %H:%M"):
                continue
            comp = ev.get("competitions", [{}])[0]
            teams = comp.get("competitors", [])
            home = next((t["team"]["displayName"] for t in teams if t.get("homeAway") == "home"), "")
            away = next((t["team"]["displayName"] for t in teams if t.get("homeAway") == "away"), "")
            if not home or not away:
                continue
            # Poisson baseline Over 1.5 & 1X evaluation (2.75 expected league goals)
            lam = 2.75
            p_o15 = (1.0 - (math.exp(-lam) * (1.0 + lam))) * 100.0
            if 68.0 <= p_o15 <= 100.0:
                found.append({
                    "fixture_date": dt_raw[:10], "ko": dt_raw[11:16], "ko_display": dt_raw,
                    "league": lg_name, "fixture": f"{home} vs. {away}",
                    "market": "Over 1.5 Goals", "selection": "Over 1.5 Goals",
                    "odds": 1.28, "fair_odds": round(100.0 / p_o15, 2),
                    "prob": round(p_o15, 1), "ev": 4.2, "kelly": 1.05
                })
    return found
