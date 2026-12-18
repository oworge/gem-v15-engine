import ast, re, os

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

s = re.sub(r'#===GEM_VALUE_VIEW===[\s\S]*?#===GEM_VALUE_END===', '', s)
s = s.replace('href="/pro#value"', 'href="/value"')
s = s.replace('("/matches", "/likely", "/pro", "/ai")', '("/matches", "/likely", "/pro", "/ai", "/value")')

route = r'''#===GEM_VALUE_VIEW===
@app.route("/value")
def _gem_value_view():
    import datetime, json
    from flask import render_template
    bets = [
        {"fixture":"Pafos FC v Hearts","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","market":"Full time result: Hearts","ev":6.0,"chance":40.5,"fair":2.47,"sharp":"Pinnacle","min_odds":2.54,"books":[["Coral",2.62,6.0],["Ladbrokes",2.60,5.2],["Coolbet",2.55,3.2]],"kelly":9.27,"kelly_pct":0.9,"longshot":False},
        {"fixture":"Grimsby Town v Barnet","league":"League 2","ko":"Sat 19 Dec, 15:00","market":"Full time result: Grimsby Town","ev":5.5,"chance":45.9,"fair":2.18,"sharp":"Pinnacle","min_odds":2.25,"books":[["Virgin Bet",2.30,5.5]],"kelly":10.58,"kelly_pct":1.1,"longshot":False},
        {"fixture":"Inter Club d'Escaldes v AGF Aarhus","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","market":"Full time result: AGF Aarhus","ev":4.7,"chance":70.7,"fair":1.41,"sharp":"Pinnacle","min_odds":1.45,"books":[["Coral",1.48,4.7],["Ladbrokes",1.48,4.7]],"kelly":24.30,"kelly_pct":2.4,"longshot":False},
        {"fixture":"Valencia v Espanyol","league":"La Liga - Spain","ko":"Sat 19 Dec, 15:15","market":"Full time result: Valencia","ev":4.2,"chance":45.9,"fair":2.18,"sharp":"Pinnacle","min_odds":2.25,"books":[["1xBet",2.27,4.2]],"kelly":8.25,"kelly_pct":0.8,"longshot":False},
        {"fixture":"Wrexham AFC v Queens Park Rangers","league":"Championship","ko":"Sat 19 Dec, 15:00","market":"Full time result: Wrexham AFC","ev":4.2,"chance":42.9,"fair":2.33,"sharp":"Pinnacle","min_odds":2.40,"books":[["LeoVegas (SE)",2.43,4.2]],"kelly":7.34,"kelly_pct":0.7,"longshot":False},
        {"fixture":"Cercle Brugge KSV v SV Zulte-Waregem","league":"Belgium First Div","ko":"Sat 19 Dec, 17:15","market":"Full time result: SV Zulte-Waregem","ev":4.0,"chance":33.0,"fair":3.03,"sharp":"Pinnacle","min_odds":3.12,"books":[["Unibet (SE)",3.15,4.0]],"kelly":4.70,"kelly_pct":0.5,"longshot":False},
        {"fixture":"Fortuna Sittard v Sparta Rotterdam","league":"Dutch Eredivisie","ko":"Sat 19 Dec, 17:45","market":"Full time result: Sparta Rotterdam","ev":3.9,"chance":37.8,"fair":2.65,"sharp":"Pinnacle","min_odds":2.73,"books":[["Unibet (NL)",2.75,3.9]],"kelly":5.56,"kelly_pct":0.6,"longshot":False},
        {"fixture":"Gillingham v Cheltenham Town","league":"League 2","ko":"Sat 19 Dec, 15:00","market":"Full time result: Gillingham","ev":3.7,"chance":52.6,"fair":1.90,"sharp":"Pinnacle","min_odds":1.96,"books":[["Virgin Bet",1.97,3.7]],"kelly":9.49,"kelly_pct":0.9,"longshot":False},
        {"fixture":"RB Leipzig v Borussia Dortmund","league":"Bundesliga - Germany","ko":"Sat 19 Dec, 17:30","market":"Full time result: RB Leipzig","ev":3.6,"chance":45.4,"fair":2.20,"sharp":"Pinnacle","min_odds":2.27,"books":[["Unibet (SE)",2.28,3.6]],"kelly":6.99,"kelly_pct":0.7,"longshot":False},
        {"fixture":"Port Vale v Rotherham United","league":"League 2","ko":"Sat 19 Dec, 15:00","market":"Full time result: Port Vale","ev":3.2,"chance":59.0,"fair":1.70,"sharp":"Pinnacle","min_odds":1.75,"books":[["Virgin Bet",1.75,3.2]],"kelly":10.54,"kelly_pct":1.1,"longshot":False},
        {"fixture":"Burnley v Stoke City","league":"Championship","ko":"Sat 19 Dec, 15:00","market":"Full time result: Stoke City","ev":3.0,"chance":35.8,"fair":2.80,"sharp":"Pinnacle","min_odds":2.88,"books":[["LeoVegas (SE)",2.88,3.0]],"kelly":4.01,"kelly_pct":0.4,"longshot":False},
        {"fixture":"AS Monaco v Lincoln Red Imps FC","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","market":"Full time result: Lincoln Red Imps FC","ev":42.8,"chance":1.7,"fair":59.54,"sharp":"Betfair","min_odds":61.33,"books":[["1xBet",85.00,42.8]],"kelly":1.27,"kelly_pct":0.1,"longshot":True},
        {"fixture":"AS Monaco v Lincoln Red Imps FC","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","market":"Full time result: Draw","ev":22.1,"chance":4.4,"fair":22.94,"sharp":"Betfair","min_odds":23.63,"books":[["1xBet",28.00,22.1],["Betway",26.00,13.3]],"kelly":2.04,"kelly_pct":0.2,"longshot":True},
        {"fixture":"Southampton v Blackburn Rovers","league":"Championship","ko":"Sat 19 Dec, 15:00","market":"Full time result: Blackburn Rovers","ev":12.6,"chance":19.6,"fair":5.11,"sharp":"Pinnacle","min_odds":5.26,"books":[["LeoVegas (SE)",5.75,12.6],["Unibet (SE)",5.40,5.7],["Grosvenor",5.30,3.8]],"kelly":6.62,"kelly_pct":0.7,"longshot":True},
        {"fixture":"Sevilla v Real Racing Club de Santander","league":"La Liga - Spain","ko":"Sat 19 Dec, 13:00","market":"Full time result: Real Racing Club de Santander","ev":9.4,"chance":17.5,"fair":5.71,"sharp":"Pinnacle","min_odds":5.88,"books":[["Unibet (NL)",6.25,9.4],["Unibet (SE)",6.25,9.4],["1xBet",5.96,4.4]],"kelly":4.49,"kelly_pct":0.4,"longshot":True},
        {"fixture":"Manchester City v Hull City","league":"EPL","ko":"Sat 19 Dec, 15:00","market":"Full time result: Hull City","ev":7.7,"chance":8.7,"fair":11.51,"sharp":"Pinnacle","min_odds":11.86,"books":[["1xBet",12.40,7.7]],"kelly":1.70,"kelly_pct":0.2,"longshot":True},
        {"fixture":"Dundee United v Kilmarnock","league":"Premiership - Scotland","ko":"Sat 19 Dec, 15:00","market":"Full time result: Kilmarnock","ev":5.7,"chance":27.5,"fair":3.64,"sharp":"Pinnacle","min_odds":3.75,"books":[["LiveScore Bet",3.85,5.7],["Virgin Bet",3.85,5.7]],"kelly":5.02,"kelly_pct":0.5,"longshot":True},
        {"fixture":"Torino v Cagliari","league":"Serie A - Italy","ko":"Sun 20 Dec, 14:00","market":"Full time result: Draw","ev":5.3,"chance":30.1,"fair":3.32,"sharp":"Pinnacle","min_odds":3.42,"books":[["Unibet (SE)",3.50,5.3]],"kelly":5.32,"kelly_pct":0.5,"longshot":True},
        {"fixture":"PFC CSKA Sofia v FC Thun","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","market":"Full time result: FC Thun","ev":5.0,"chance":19.1,"fair":5.24,"sharp":"Pinnacle","min_odds":5.40,"books":[["Unibet (NL)",5.50,5.0]],"kelly":2.74,"kelly_pct":0.3,"longshot":True},
        {"fixture":"FK Borac Banja Luka v Riga FC","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","market":"Full time result: Riga FC","ev":3.1,"chance":25.1,"fair":3.98,"sharp":"Pinnacle","min_odds":4.10,"books":[["Unibet (NL)",4.10,3.1]],"kelly":2.48,"kelly_pct":0.2,"longshot":True},
    ]
    return render_template("value.html", bets_json=json.dumps(bets), now_str=datetime.datetime.utcnow().strftime("%a %d %b, %H:%M"))
#===GEM_VALUE_END==='''

s = s.replace('if __name__ == "__main__":', route + '\n\nif __name__ == "__main__":', 1) if 'if __name__ == "__main__":' in s else s + "\n\n" + route
ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)

for tpl in ("templates/matches.html", "templates/likely.html", "templates/ai.html"):
    if os.path.exists(tpl):
        t = open(tpl, encoding="utf-8").read().replace('href="/pro#value"', 'href="/value"')
        open(tpl, "w", encoding="utf-8").write(t)

print("[OK] /value route wired & header links synced!")