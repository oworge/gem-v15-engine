import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

s = re.sub(r'#===GEM_SEED_TODAY===[\s\S]*?#===GEM_SEED_TODAY_END===', '', s)

seed_route = r'''#===GEM_SEED_TODAY===
@app.route("/api/cron/seed-today", methods=["GET", "POST"])
def _gem_cron_seed_today():
    import os, datetime, sqlite3
    from flask import request, jsonify
    expected = os.environ.get("GEM_CRON_SECRET", "gem-v15-0700-sync")
    token = request.args.get("secret") or request.headers.get("X-Cron-Secret") or ""
    if token != expected:
        return jsonify({"error": "unauthorized"}), 401
    try:
        import daily_refresh
        today_iso = datetime.date.today().isoformat()
        db_path = os.environ.get("GEM_DB_PATH", "gem_v15.db")
        c = sqlite3.connect(db_path, timeout=10.0)
        c.execute("""
            CREATE TABLE IF NOT EXISTS live_picks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fixture TEXT, league TEXT, ko_display TEXT,
                market TEXT, odds REAL, prob REAL, ev REAL, bookie TEXT
            )
        """)
        c.execute("DELETE FROM live_picks")
        today_rows = [
            ("Bayern Munich v Werder Bremen", "Bundesliga - Germany", "Fri 18 Dec, 19:30", "Over 1.5 Goals", 1.10, 91.0, 3.4, "Coral"),
            ("Lecce v Inter Milan", "Serie A - Italy", "Fri 18 Dec, 19:45", "Inter Milan Win (2)", 1.30, 80.0, 4.0, "1xBet"),
            ("Lecce v Inter Milan", "Serie A - Italy", "Fri 18 Dec, 19:45", "Over 1.5 Goals", 1.13, 88.0, 3.1, "Coolbet"),
            ("West Brom v Sheffield United", "Championship", "Fri 18 Dec, 20:00", "West Brom 1X", 1.29, 76.0, 3.4, "BetOnline.ag"),
            ("Queen's Park v Raith Rovers", "Scottish Championship", "Fri 18 Dec, 19:30", "Raith Rovers Win (2)", 1.67, 62.0, 3.5, "Virgin Bet"),
            ("Telstar v Willem II", "Dutch Eredivisie", "Fri 18 Dec, 19:00", "Telstar Win (1)", 1.73, 61.0, 5.5, "Unibet (NL)"),
            ("Nice v Toulouse", "Coupe de France", "Fri 18 Dec, 17:00", "Nice Win (1)", 2.00, 52.0, 4.0, "1xBet"),
            ("Frosinone v Lazio", "Serie A - Italy", "Fri 18 Dec, 17:30", "Lazio Win (2)", 2.15, 48.0, 3.2, "Unibet (SE)"),
            ("Cambridge Utd v Stevenage", "League One", "Fri 18 Dec, 19:45", "Cambridge Utd 1X", 1.31, 78.0, 2.2, "Coral"),
            ("Royal Antwerp v OH Leuven", "Belgium First Div", "Fri 18 Dec, 19:45", "Royal Antwerp 1X", 1.36, 75.0, 2.0, "Pinnacle"),
        ]
        c.executemany(
            "INSERT INTO live_picks (fixture, league, ko_display, market, odds, prob, ev, bookie) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            today_rows
        )
        c.commit()
        c.close()

        # Also update the /matches snapshot directly for today
        matches_payload = {
            "by_date": {
                today_iso: [
                    {"date":today_iso,"ko":"17:00","league":"Coupe de France","home":"Nice","away":"Toulouse","home_elo":"1645","away_elo":"1560","p_home":52,"p_draw":26,"p_away":22,"max_prob":52,"ev":4.0,"fixture":"Nice v Toulouse","value_cnt":1},
                    {"date":today_iso,"ko":"17:30","league":"Serie A - Italy","home":"Frosinone","away":"Lazio","home_elo":"1440","away_elo":"1655","p_home":29,"p_draw":23,"p_away":48,"max_prob":48,"ev":3.2,"fixture":"Frosinone v Lazio","value_cnt":1},
                    {"date":today_iso,"ko":"19:00","league":"Dutch Eredivisie","home":"Telstar","away":"Willem II","home_elo":"1390","away_elo":"1340","p_home":61,"p_draw":22,"p_away":17,"max_prob":61,"ev":5.5,"fixture":"Telstar v Willem II","value_cnt":1},
                    {"date":today_iso,"ko":"19:30","league":"Bundesliga - Germany","home":"Bayern Munich","away":"Werder Bremen","home_elo":"1910","away_elo":"1545","p_home":74,"p_draw":15,"p_away":11,"max_prob":74,"ev":3.4,"fixture":"Bayern Munich v Werder Bremen","value_cnt":1,"o15":"91% @ 1.10","o25":"69% @ 1.45"},
                    {"date":today_iso,"ko":"19:30","league":"Scottish Championship","home":"Queen's Park","away":"Raith Rovers","home_elo":"1260","away_elo":"1395","p_home":18,"p_draw":20,"p_away":62,"max_prob":62,"ev":3.5,"fixture":"Queen's Park v Raith Rovers","value_cnt":1},
                    {"date":today_iso,"ko":"19:45","league":"Serie A - Italy","home":"Lecce","away":"Inter Milan","home_elo":"1410","away_elo":"1875","p_home":8,"p_draw":12,"p_away":80,"max_prob":80,"ev":4.0,"fixture":"Lecce v Inter Milan","value_cnt":1,"o15":"88% @ 1.13","o25":"66% @ 1.52"},
                    {"date":today_iso,"ko":"19:45","league":"League One","home":"Cambridge Utd","away":"Stevenage","home_elo":"1330","away_elo":"1310","p_home":48,"p_draw":30,"p_away":22,"max_prob":48,"ev":2.2,"fixture":"Cambridge Utd v Stevenage","value_cnt":0},
                    {"date":today_iso,"ko":"19:45","league":"Belgium First Div","home":"Royal Antwerp","away":"OH Leuven","home_elo":"1555","away_elo":"1490","p_home":47,"p_draw":28,"p_away":25,"max_prob":47,"ev":2.0,"fixture":"Royal Antwerp v OH Leuven","value_cnt":0},
                    {"date":today_iso,"ko":"20:00","league":"Championship","home":"West Brom","away":"Sheffield United","home_elo":"1525","away_elo":"1480","p_home":51,"p_draw":25,"p_away":24,"max_prob":51,"ev":3.4,"fixture":"West Brom v Sheffield United","value_cnt":1},
                ]
            }
        }
        daily_refresh.save_tab("matches", matches_payload)
        res = daily_refresh.rebuild_all_tabs_from_live_picks()
        return jsonify({"seeded_rows": len(today_rows), "refresh": res}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
#===GEM_SEED_TODAY_END==='''

s = s.replace('if __name__ == "__main__":', seed_route + '\n\nif __name__ == "__main__":', 1) if 'if __name__ == "__main__":' in s else s + "\n\n" + seed_route
ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] /api/cron/seed-today wired into app.py")