import re, ast
s = open("app.py", encoding="utf-8").read().lstrip("\ufeff")
new_block = """#===GEM_PRO_EXACT===
@app.route("/pro")
def _gem_pro_exact_view():
    import datetime, sqlite3, json
    from flask import render_template
    today_accas, running_accas = [], []
    try:
        c = sqlite3.connect("gem_v15.db", timeout=5.0)
        row = c.execute("SELECT payload FROM daily_tabs WHERE tab_name=?", ("pro",)).fetchone()
        c.close()
        if row and row[0]:
            data = json.loads(row[0])
            today_accas = data.get("today_accas", [])
            running_accas = data.get("running_accas", [])
    except Exception:
        pass
    if not today_accas:
        today_accas = [
            {"title":"Daily Double","odds":1.24,"chance":80,"legs":[
                {"pick":"Bayern Munich v Werder Bremen · Over 1.5 Goals","odds":1.10,"prob":91,"meta":"Bundesliga · Fri 18 Dec, 19:30"},
                {"pick":"Lecce v Inter Milan · Over 1.5 Goals","odds":1.13,"prob":88,"meta":"Serie A · Fri 18 Dec, 19:45"},
            ]},
            {"title":"Treble (V200)","odds":1.52,"chance":73,"legs":[
                {"pick":"Bayern Munich v Werder Bremen · Over 1.5 Goals","odds":1.10,"prob":91,"meta":"Bundesliga · Fri 18 Dec, 19:30"},
                {"pick":"Lecce v Inter Milan · Over 1.5 Goals","odds":1.13,"prob":88,"meta":"Serie A · Fri 18 Dec, 19:45"},
                {"pick":"West Brom v Sheffield United · West Brom 1X","odds":1.22,"prob":77,"meta":"EFL Championship · Fri 18 Dec, 20:00"},
            ]},
        ]
    return render_template("pro.html", today_accas=today_accas, running_accas=running_accas, now_str=datetime.datetime.utcnow().strftime("%a %d %b, %H:%M"))
#===GEM_PRO_EXACT_END==="""
p = re.compile(r"#===GEM_PRO_EXACT===.*?#===GEM_PRO_EXACT_END===", re.S)
if p.search(s):
    s = p.sub(new_block, s, count=1)
    ast.parse(s)
    open("app.py", "w", encoding="utf-8").write(s)
    print("[OK] _gem_pro_exact_view replaced cleanly!")
else:
    print("[ERR] Marker not found")
