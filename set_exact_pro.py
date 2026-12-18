import sqlite3, json, datetime
now_str = datetime.datetime.utcnow().strftime("%a %d %b, %H:%M UTC")
s = open("templates/pro.html", encoding="utf-8").read()
s = s.replace("Lecce v Inter Milan", "Bayern Munich v Werder Bremen")
s = s.replace("Serie A - Italy &middot; Fri 18 Dec, 19:45", "Bundesliga - Germany &middot; Fri 18 Dec, 19:30")
s = s.replace("Over 1.5 Goals (V200)", "Full time result: Bayern Munich")
s = s.replace("Bayern Munich v Werder Bremen", "Bayern Munich v Werder Bremen", 1)
s = s.replace("record 35–13", "Record 35–14").replace("35–13", "35–14")
s = s.replace("+3.18 units", "+2.18 units")
s = s.replace("Record 30–12", "Record 31–12").replace("30–12", "31–12")
s = s.replace("+3.79 units", "+3.99 units")
s = s.replace("Daily Double 28–13 · Treble 14–27 · 4-fold 9–28 · 5-fold 3–30", "Daily Double 29–13 · Treble 15–27 · 4-fold 9–30 · 5-fold 3–32")
open("templates/pro.html", "w", encoding="utf-8").write(s)
today_accas = [
    {"title":"Daily Double","odds":2.11,"chance":48,"legs":[
        {"pick":"Bayern Munich · Full time result","odds":1.41,"prob":73,"meta":"Bayern Munich v Werder Bremen · Bundesliga - Germany · Fri 18 Dec, 19:30 · 1xBet"},
        {"pick":"Fenerbahce · Full time result","odds":1.50,"prob":67,"meta":"Kasimpasa SK v Fenerbahce · Turkey Super League · Fri 18 Dec, 17:00 · 1xBet"},
    ]},
    {"title":"Treble","odds":2.77,"chance":37,"legs":[
        {"pick":"Inter Milan · Full time result","odds":1.31,"prob":76,"meta":"Lecce v Inter Milan · Serie A - Italy · Fri 18 Dec, 19:45 · 1xBet"},
        {"pick":"Bayern Munich · Full time result","odds":1.41,"prob":73,"meta":"Bayern Munich v Werder Bremen · Bundesliga - Germany · Fri 18 Dec, 19:30 · 1xBet"},
        {"pick":"Fenerbahce · Full time result","odds":1.50,"prob":67,"meta":"Kasimpasa SK v Fenerbahce · Turkey Super League · Fri 18 Dec, 17:00 · 1xBet"},
    ]},
    {"title":"4-fold","odds":3.44,"chance":31,"legs":[
        {"pick":"Basaksehir · Full time result","odds":1.63,"prob":63,"meta":"Basaksehir v Erzurum BB · Turkey Super League · Sat 19 Dec, 13:00 · GTbets"},
        {"pick":"Galatasaray · Full time result","odds":1.22,"prob":83,"meta":"Galatasaray v Alanyaspor · Turkey Super League · Sat 19 Dec, 16:00 · Coral"},
        {"pick":"Torku Konyaspor · Full time result","odds":1.35,"prob":75,"meta":"Torku Konyaspor v Eyüpspor · Turkey Super League · Sat 19 Dec, 10:30 · Coral"},
        {"pick":"Manchester City · Full time result","odds":1.28,"prob":79,"meta":"Manchester City v Hull City · EPL · Sat 19 Dec, 15:00 · Coral"},
    ]},
    {"title":"5-fold","odds":7.16,"chance":14,"legs":[
        {"pick":"York City · Full time result","odds":1.44,"prob":70,"meta":"York City v Crawley Town · League 2 · Sat 19 Dec, 15:00 · Coral"},
        {"pick":"Swansea City · Full time result","odds":1.60,"prob":63,"meta":"Swansea City v Preston North End · Championship · Sat 19 Dec, 12:30 · LeoVegas (SE)"},
        {"pick":"Bournemouth · Full time result","odds":1.43,"prob":70,"meta":"Bournemouth v Coventry City · EPL · Sat 19 Dec, 15:00 · 1xBet"},
        {"pick":"Bayer Leverkusen · Full time result","odds":1.51,"prob":67,"meta":"Bayer Leverkusen v Eintracht Frankfurt · Bundesliga - Germany · Sat 19 Dec, 14:30 · GTbets"},
        {"pick":"Middlesbrough · Full time result","odds":1.44,"prob":69,"meta":"Middlesbrough v Portsmouth · Championship · Sat 19 Dec, 15:00 · 888sport"},
    ]},
]
c = sqlite3.connect("gem_v15.db", timeout=10.0)
c.execute("CREATE TABLE IF NOT EXISTS daily_tabs (tab_name TEXT PRIMARY KEY, payload TEXT, updated_at TEXT)")
c.execute("INSERT OR REPLACE INTO daily_tabs (tab_name, payload, updated_at) VALUES (?, ?, ?)", ("pro", json.dumps({"updated_at": now_str, "today_accas": today_accas, "running_accas": []}), now_str))
c.commit(); c.close()
print("[OK] /pro updated to exact Fri 18 Dec / Sat 19 Dec layout!")
