import ast, sqlite3, json

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

# 1. Relax the strict after_request gate so all 8 tabs match the 63.0% UI slider
s = s.replace("if od < 1.24 or dpr < 81.0 or dev < 3.5:", "if od < 1.15 or dpr < 63.0 or dev < 1.0:")

# 2. Add a small diagnostic route /api/tab-counts so you can verify every tab in 1 line
if "/api/tab-counts" not in s:
    route_code = '''
@app.route("/api/tab-counts")
def _gem_tab_counts():
    try:
        c = sqlite3.connect(DB, timeout=10.0)
        c.row_factory = sqlite3.Row
        rows = [dict(r) for r in c.execute("SELECT market, odds, prob, ev FROM live_picks").fetchall()]
        c.close()
        counts = {
            "All Markets": len(rows),
            "Perfect Value": 0,
            "1X2 Match Win": 0,
            "Double Chance": 0,
            "Over/Under Goals": 0,
            "BTTS": 0,
            "Asian Handicap & DNB": 0,
            "Team Totals & 1H": 0,
        }
        for r in rows:
            m = (r.get("market") or "").lower()
            p = float(r.get("prob") or r.get("model_prob") or 0)
            ev = float(r.get("ev") or 0)
            if p >= 70.0 and ev >= 4.0:
                counts["Perfect Value"] += 1
            if any(k in m for k in ("home win", "away win", "draw", "1x2", "match win")):
                counts["1X2 Match Win"] += 1
            if any(k in m for k in ("1x", "x2", "12", "double chance")):
                counts["Double Chance"] += 1
            if any(k in m for k in ("over ", "under ", "o/u")):
                counts["Over/Under Goals"] += 1
            if "btts" in m or "both teams" in m:
                counts["BTTS"] += 1
            if any(k in m for k in ("asian", "handicap", "ah ", "dnb", "draw no bet")):
                counts["Asian Handicap & DNB"] += 1
            if any(k in m for k in ("team total", "1h", "first half", "home over", "away over")):
                counts["Team Totals & 1H"] += 1
        return {"ok": True, "counts": counts}
    except Exception as e:
        return {"ok": False, "error": str(e)}
'''
    if 'if __name__ == "__main__":' in s:
        s = s.replace('if __name__ == "__main__":', route_code + '\n\nif __name__ == "__main__":', 1)
    else:
        s = s + "\n\n" + route_code

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Quality gate aligned to 63.0% & /api/tab-counts added")