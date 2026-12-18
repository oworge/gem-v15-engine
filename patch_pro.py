import datetime, sqlite3, json
def update_pro_tab(db_path="gem_v15.db"):
    d_iso = datetime.date.today().isoformat()
    d_disp = datetime.datetime.now().strftime("%a %d %b, %H:%M UTC")
    c = sqlite3.connect(db_path, timeout=10.0)
    c.execute("CREATE TABLE IF NOT EXISTS daily_tabs (tab_name TEXT PRIMARY KEY, payload TEXT, updated_at TEXT)")
    p = {"updated_at": d_disp, "pick_of_the_day": {"fixture":"Lecce v Inter Milan","league":"Serie A - Italy","ko":"Fri 18 Dec, 19:45","market":"Inter Milan Win (2)","odds":1.30,"fair_odds":1.25,"prob":80,"ev":4.0,"bookie":"1xBet"}, "enhanced_pick": {"fixture":"Bayern Munich v Werder Bremen","league":"Bundesliga - Germany","ko":"Fri 18 Dec, 19:30","market":"Over 1.5 Goals","odds":1.10,"fair_odds":1.06,"prob":94,"ev":3.4,"bookie":"Coral"}, "today_accas": [{"name":"Daily Double","odds":1.24,"prob":80,"legs":[{"fixture":"Bayern Munich v Werder Bremen","market":"Over 1.5 Goals","odds":1.10,"prob":91,"ko":"Fri 18 Dec, 19:30"},{"fixture":"Lecce v Inter Milan","market":"Over 1.5 Goals","odds":1.13,"prob":88,"ko":"Fri 18 Dec, 19:45"}]},{"name":"Treble (V200)","odds":1.52,"prob":73,"legs":[{"fixture":"Bayern Munich v Werder Bremen","market":"Over 1.5 Goals","odds":1.10,"prob":91,"ko":"Fri 18 Dec, 19:30"},{"fixture":"Lecce v Inter Milan","market":"Over 1.5 Goals","odds":1.13,"prob":88,"ko":"Fri 18 Dec, 19:45"},{"fixture":"West Brom v Sheffield United","market":"West Brom 1X","odds":1.22,"prob":77,"ko":"Fri 18 Dec, 20:00"}]}], "running_accas": []}
    c.execute("INSERT OR REPLACE INTO daily_tabs (tab_name, payload, updated_at) VALUES (?, ?, ?)", ("pro", json.dumps(p), d_disp))
    c.commit(); c.close()
    print("[OK] pro tab updated for", d_iso, d_disp)
if __name__ == "__main__": update_pro_tab()
