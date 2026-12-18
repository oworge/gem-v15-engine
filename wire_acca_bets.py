import ast, re, os

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

s = re.sub(r'#===GEM_ACCA_BETS===[\s\S]*?#===GEM_ACCA_BETS_END===', '', s)
s = s.replace('href="/pro#accas"', 'href="/accumulator"').replace('href="/pro#bets"', 'href="/bets"')
s = s.replace('("/matches", "/likely", "/pro", "/ai", "/value", "/arbs")', '("/matches", "/likely", "/pro", "/ai", "/value", "/arbs", "/accumulator", "/bets")')

routes = r'''#===GEM_ACCA_BETS===
@app.route("/accumulator")
def _gem_accumulator_view():
    import datetime, json
    from flask import render_template
    accas = [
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
    return render_template("accumulator.html", accas_json=json.dumps(accas), now_str=datetime.datetime.utcnow().strftime("%a %d %b, %H:%M"))

@app.route("/bets")
def _gem_bets_view():
    import datetime
    from flask import render_template
    bets = [
        {"date":"Thu 17 Dec","fixture":"FK Borac Banja Luka v Riga FC","market":"Full time result: FK Borac Banja Luka","odds":1.94,"bookie":"1xBet","stake":5.33,"status":"Pending","cls":"pend"},
        {"date":"Thu 17 Dec","fixture":"Atalanta BC v Mjällby AIF","market":"Full time result: Atalanta BC","odds":1.20,"bookie":"Coolbet","stake":12.55,"status":"Pending","cls":"pend"},
        {"date":"Thu 17 Dec","fixture":"Pafos FC v Hearts","market":"Full time result: Hearts","odds":2.62,"bookie":"Coral","stake":9.27,"status":"Pending","cls":"pend"},
        {"date":"Wed 16 Dec","fixture":"4-fold · Wed 16 Dec","market":"Accumulator (4 legs)","odds":3.76,"bookie":"Multi","stake":5.00,"status":"Running","cls":"pend"},
        {"date":"Wed 16 Dec","fixture":"5-fold · Wed 16 Dec","market":"Accumulator (5 legs)","odds":3.95,"bookie":"Multi","stake":2.50,"status":"Running","cls":"pend"},
    ]
    return render_template("bets.html", bets=bets, now_str=datetime.datetime.utcnow().strftime("%a %d %b, %H:%M"))
#===GEM_ACCA_BETS_END==='''

s = s.replace('if __name__ == "__main__":', routes + '\n\nif __name__ == "__main__":', 1) if 'if __name__ == "__main__":' in s else s + "\n\n" + routes
ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)

# Sync header links across every template
for tpl in ("templates/matches.html", "templates/pro.html", "templates/likely.html", "templates/ai.html", "templates/value.html", "templates/arbs.html"):
    if os.path.exists(tpl):
        t = open(tpl, encoding="utf-8").read().replace('href="/pro#accas"', 'href="/accumulator"').replace('href="/pro#bets"', 'href="/bets"')
        open(tpl, "w", encoding="utf-8").write(t)

print("[OK] /accumulator & /bets wired, all 8 header tabs synced & ast.parse passed!")