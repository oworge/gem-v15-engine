import json
from pathlib import Path

def load_all_picks():
    sources = [
        Path("all_markets_value.json"),
        Path("daily_auto_slip.json"),
        Path("daily_bookie_beater_slip.json"),
        Path("dashboard_picks.json")
    ]
    all_picks = []
    seen = set()
    for src in sources:
        if not src.exists():
            continue
        try:
            with open(src, "r", encoding="utf-8") as f:
                data = json.load(f)
            picks = []
            if isinstance(data, dict):
                if "value_picks" in data: picks = data["value_picks"]
                elif "slip" in data: picks = data["slip"]
            elif isinstance(data, list):
                picks = data
            for p in picks:
                fid = p.get("fixture", "") + "|" + p.get("selection", "")
                if fid and fid not in seen:
                    seen.add(fid)
                    all_picks.append(p)
        except Exception:
            pass
    return all_picks

def standardize_pick(p):
    ev = float(p.get("ev_pct", p.get("ev", 0)) or 0)
    league_raw = str(p.get("league", p.get("lg", "Rest of World")))
    lu = league_raw.upper()
    
    # 🇬🇧 ALL UK LEAGUES — FULL COVERAGE
    england = ["PREMIER LEAGUE", "CHAMPIONSHIP", "LEAGUE ONE", "LEAGUE TWO", 
               "NATIONAL LEAGUE", "NATIONAL LEAGUE NORTH", "NATIONAL LEAGUE SOUTH",
               "CONFERENCE", "CONFERENCE NORTH", "CONFERENCE SOUTH",
               "EFL", "FA CUP", "LEAGUE CUP", "CARABAO CUP", "FA TROPHY"]
    scotland = ["SCOTTISH PREMIERSHIP", "PREMIERSHIP SCOTLAND", "SCOTTISH CHAMPIONSHIP", 
                "SCOTTISH LEAGUE ONE", "SCOTTISH LEAGUE TWO", "SCOTLAND"]
    wales = ["CYMRU PREMIER", "CYMRU NORTH", "CYMRU SOUTH", "WELSH PREMIER", "WALES"]
    ni = ["NIFL PREMIERSHIP", "NIFL CHAMPIONSHIP", "NORTHERN IRELAND", "IRISH LEAGUE"]
    
    if any(x in lu for x in england) or "ENGLAND" in lu:
        group = "🇬🇧 England"
    elif any(x in lu for x in scotland):
        group = "🏴󠁧󠁢󠁳󠁣󠁴󠁿 Scotland"
    elif any(x in lu for x in wales):
        group = "🏴󠁧󠁢󠁷󠁬󠁳󠁿 Wales"
    elif any(x in lu for x in ni):
        group = "🇬🇧 N. Ireland"
    elif "UK" in lu or "UNITED KINGDOM" in lu or "BRITAIN" in lu:
        group = "🇬🇧 All UK"
    elif any(x in lu for x in ["FRANCE", "LIGUE 1"]):
        group = "🇫🇷 France"
    elif any(x in lu for x in ["ITALY", "SERIE A"]):
        group = "🇮🇹 Italy"
    elif any(x in lu for x in ["GERMANY", "BUNDESLIGA"]):
        group = "🇩🇪 Germany"
    elif any(x in lu for x in ["SPAIN", "LA LIGA"]):
        group = "🇪🇸 Spain"
    elif any(x in lu for x in ["NETHERLANDS", "PORTUGAL", "BELGIUM", "TURKEY", "SWEDEN", "NORWAY", "DENMARK"]):
        group = "🌍 Europe"
    elif any(x in lu for x in ["BRAZIL", "ARGENTINA", "MEXICO", "USA"]):
        group = "🌎 Americas"
    elif any(x in lu for x in ["JAPAN", "KOREA", "AUSTRALIA", "SAUDI"]):
        group = "🌏 Asia / Pacific"
    else:
        group = "🌐 Rest of World"
    
    mkt = str(p.get("market_category", p.get("category", ""))).upper()
    if any(x in mkt for x in ["1X2", "HOME", "DRAW", "AWAY"]):
        mkt_group = "1X2"
    elif any(x in mkt for x in ["DOUBLE CHANCE", "DC"]):
        mkt_group = "Double Chance"
    elif any(x in mkt for x in ["OVER", "UNDER"]):
        mkt_group = "Over/Under"
    elif any(x in mkt for x in ["BTTS", "BOTH"]):
        mkt_group = "BTTS"
    elif any(x in mkt for x in ["DRAW NO BET", "DNB"]):
        mkt_group = "Draw No Bet"
    elif any(x in mkt for x in ["WIN TO NIL"]):
        mkt_group = "Win to Nil"
    elif any(x in mkt for x in ["CORRECT SCORE"]):
        mkt_group = "Correct Score"
    else:
        mkt_group = "Other Markets"
    
    return {
        "fixture": p.get("fixture", ""),
        "league": league_raw,
        "league_group": group,
        "kickoff": p.get("kickoff", p.get("ko", "")),
        "market_category": mkt_group,
        "selection": p.get("selection", p.get("market_name", "")),
        "ev_pct": ev,
        "bookie_odds": float(p.get("bookmaker_odds", p.get("odds", 0)) or 0),
        "fair_odds": float(p.get("fair_odds", 0) or 0),
        "model_prob": float(p.get("model_probability", p.get("model_prob", 0)) or 0),
    }

if __name__ == "__main__":
    print("=" * 55)
    print("   🇬🇧 ALL UK LEAGUES + GLOBAL COVERAGE")
    print("=" * 55)
    raw = load_all_picks()
    standardized = [standardize_pick(p) for p in raw if float(p.get("ev_pct", p.get("ev", 0)) or 0) > 0]
    standardized.sort(key=lambda x: -x["ev_pct"])
    out = Path("dashboard_global.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"picks": standardized}, f, indent=2)
    leagues = sorted(set(p["league_group"] for p in standardized))
    markets = sorted(set(p["market_category"] for p in standardized))
    uk_picks = [p for p in standardized if "UK" in p["league_group"] or "England" in p["league_group"] or "Scotland" in p["league_group"] or "Wales" in p["league_group"] or "Ireland" in p["league_group"]]
    print(f"✅ Total Value Picks: {len(standardized)}")
    print(f"🇬🇧 UK Picks: {len(uk_picks)}")
    print(f"📊 Leagues: {', '.join(leagues)}")
    print(f"📈 Markets: {', '.join(markets)}")
    print(f"📂 Saved: {out.name}")
