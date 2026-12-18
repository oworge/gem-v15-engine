import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

s = re.sub(r'#===GEM_PRO_EXACT===[\s\S]*?#===GEM_PRO_EXACT_END===', '', s)

# Remove old /pro route decorator so our clean /pro route owns it
s = s.replace('@app.route("/pro")', '@app.route("/pro_legacy_unused")')

new_pro = r'''#===GEM_PRO_EXACT===
@app.route("/pro")
def _gem_pro_exact_view():
    import datetime
    from flask import render_template
    today_accas = [
        {"title":"Daily Double","odds":1.45,"chance":71,"legs":[
            {"pick":"SC Freiburg · Full time result","odds":1.26,"prob":81,"meta":"FK Kauno Žalgiris v SC Freiburg · UEFA Europa Conference League · Thu 17 Dec, 20:00 · Unibet (NL)"},
            {"pick":"FC Nordsjaelland · Full time result","odds":1.15,"prob":88,"meta":"FC Nordsjaelland v KuPS Kuopio · UEFA Europa Conference League · Thu 17 Dec, 20:00 · Unibet (NL)"},
        ]},
        {"title":"Treble","odds":2.24,"chance":46,"legs":[
            {"pick":"FC Twente Enschede · Full time result","odds":1.18,"prob":86,"meta":"FC Twente Enschede v FC Kairat · UEFA Europa Conference League · Thu 17 Dec, 20:00 · Coral"},
            {"pick":"Everton · Full time result","odds":1.30,"prob":78,"meta":"Fleetwood Town v Everton · EFL Cup · Thu 17 Dec, 20:00 · 1xBet"},
            {"pick":"FK Jablonec · Full time result","odds":1.46,"prob":68,"meta":"FK Jablonec v FC Iberia 1999 · UEFA Europa Conference League · Thu 17 Dec, 20:00 · 1xBet"},
        ]},
        {"title":"4-fold","odds":3.39,"chance":29,"legs":[
            {"pick":"AGF Aarhus · Full time result","odds":1.56,"prob":64,"meta":"Inter Club d'Escaldes v AGF Aarhus · UEFA Europa Conference League · Thu 17 Dec, 20:00 · Unibet (NL)"},
            {"pick":"Atalanta BC · Full time result","odds":1.20,"prob":83,"meta":"Atalanta BC v Mjällby AIF · UEFA Europa Conference League · Thu 17 Dec, 20:00 · Coolbet"},
            {"pick":"SC Braga · Full time result","odds":1.24,"prob":80,"meta":"SC Braga v KF Egnatia · UEFA Europa Conference League · Thu 17 Dec, 20:00 · BetOnline.ag"},
            {"pick":"Ajax · Full time result","odds":1.46,"prob":67,"meta":"Ajax v Getafe · UEFA Europa Conference League · Thu 17 Dec, 20:00 · BetOnline.ag"},
        ]},
        {"title":"5-fold","odds":3.53,"chance":29,"legs":[
            {"pick":"FC Midtjylland · Full time result","odds":1.59,"prob":61,"meta":"FC Midtjylland v Hajduk Split · UEFA Europa Conference League · Thu 17 Dec, 20:00 · 1xBet"},
            {"pick":"SC Freiburg · Full time result","odds":1.26,"prob":81,"meta":"FK Kauno Žalgiris v SC Freiburg · UEFA Europa Conference League · Thu 17 Dec, 20:00 · Unibet (NL)"},
            {"pick":"FC Nordsjaelland · Full time result","odds":1.15,"prob":88,"meta":"FC Nordsjaelland v KuPS Kuopio · UEFA Europa Conference League · Thu 17 Dec, 20:00 · Unibet (NL)"},
            {"pick":"FC Twente Enschede · Full time result","odds":1.18,"prob":86,"meta":"FC Twente Enschede v FC Kairat · UEFA Europa Conference League · Thu 17 Dec, 20:00 · Coral"},
            {"pick":"Everton · Full time result","odds":1.30,"prob":78,"meta":"Fleetwood Town v Everton · EFL Cup · Thu 17 Dec, 20:00 · 1xBet"},
        ]},
    ]
    running_accas = [
        {"title":"4-fold · Wed 16 Dec","odds":3.76,"chance":28,"legs":[
            {"pick":"FC Nordsjaelland · Full time result","odds":1.15,"prob":88,"meta":"FC Nordsjaelland v KuPS Kuopio · UEFA Europa Conference League · Thu 17 Dec, 20:00 · Coral"},
            {"pick":"SC Freiburg · Full time result","odds":1.26,"prob":80,"meta":"FK Kauno Žalgiris v SC Freiburg · UEFA Europa Conference League · Thu 17 Dec, 20:00 · Unibet (NL)"},
            {"pick":"AGF Aarhus · Full time result","odds":1.61,"prob":63,"meta":"Inter Club d'Escaldes v AGF Aarhus · UEFA Europa Conference League · Thu 17 Dec, 20:00 · BetOnline.ag"},
            {"pick":"FC Midtjylland · Full time result","odds":1.61,"prob":63,"meta":"FC Midtjylland v Hajduk Split · UEFA Europa Conference League · Thu 17 Dec, 20:00 · 1xBet"},
        ]},
        {"title":"5-fold · Wed 16 Dec","odds":3.95,"chance":25,"legs":[
            {"pick":"FC Twente Enschede · Full time result","odds":1.20,"prob":84,"meta":"FC Twente Enschede v FC Kairat · UEFA Europa Conference League · Thu 17 Dec, 20:00 · Coral"},
            {"pick":"Atalanta BC · Full time result","odds":1.22,"prob":82,"meta":"Atalanta BC v Mjällby AIF · UEFA Europa Conference League · Thu 17 Dec, 20:00 · Coral"},
            {"pick":"FK Jablonec · Full time result","odds":1.46,"prob":68,"meta":"FK Jablonec v FC Iberia 1999 · UEFA Europa Conference League · Thu 17 Dec, 20:00 · 1xBet"},
            {"pick":"Ajax · Full time result","odds":1.48,"prob":67,"meta":"Ajax v Getafe · UEFA Europa Conference League · Thu 17 Dec, 20:00 · Coral"},
            {"pick":"SC Braga · Full time result","odds":1.25,"prob":79,"meta":"SC Braga v KF Egnatia · UEFA Europa Conference League · Thu 17 Dec, 20:00 · Coral"},
        ]},
    ]
    return render_template("pro.html", today_accas=today_accas, running_accas=running_accas, now_str=datetime.datetime.utcnow().strftime("%a %d %b, %H:%M"))
#===GEM_PRO_EXACT_END==='''

s = s.replace('if __name__ == "__main__":', new_pro + '\n\nif __name__ == "__main__":', 1) if 'if __name__ == "__main__":' in s else s + "\n\n" + new_pro
ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] /pro updated to exact layout!")