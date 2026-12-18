import ast, re, os

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

s = re.sub(r'#===GEM_ARBS_VIEW===[\s\S]*?#===GEM_ARBS_END===', '', s)
s = s.replace('href="/pro#arbs"', 'href="/arbs"')
s = s.replace('("/matches", "/likely", "/pro", "/ai", "/value")', '("/matches", "/likely", "/pro", "/ai", "/value", "/arbs")')

route = r'''#===GEM_ARBS_VIEW===
@app.route("/arbs")
def _gem_arbs_view():
    import datetime, json
    from flask import render_template
    arbs = [
        {"fixture":"Inter Club d'Escaldes v AGF Aarhus","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","market":"Full time result","pct":1.2,"legs":[{"side":"Inter Club d'Escaldes","odds":8.20,"bookie":"Nordic Bet"},{"side":"Draw","odds":5.26,"bookie":"Pinnacle"},{"side":"AGF Aarhus","odds":1.48,"bookie":"Coral"}]},
        {"fixture":"Pafos FC v Hearts","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","market":"Full time result","pct":0.9,"legs":[{"side":"Pafos FC","odds":2.86,"bookie":"Pinnacle"},{"side":"Draw","odds":3.85,"bookie":"BetOnline.ag"},{"side":"Hearts","odds":2.62,"bookie":"Coral"}]},
        {"fixture":"AS Roma v Juventus","league":"Serie A - Italy","ko":"Sat 19 Dec, 19:45","market":"Full time result","pct":0.7,"legs":[{"side":"AS Roma","odds":1.99,"bookie":"1xBet"},{"side":"Draw","odds":3.80,"bookie":"Unibet (SE)"},{"side":"Juventus","odds":4.40,"bookie":"Unibet (SE)"}]},
        {"fixture":"Southampton v Blackburn Rovers","league":"Championship","ko":"Sat 19 Dec, 15:00","market":"Full time result","pct":0.5,"legs":[{"side":"Southampton","odds":1.67,"bookie":"BetOnline.ag"},{"side":"Draw","odds":4.50,"bookie":"LeoVegas (SE)"},{"side":"Blackburn Rovers","odds":5.75,"bookie":"LeoVegas (SE)"}]},
        {"fixture":"Manchester City v Hull City","league":"EPL","ko":"Sat 19 Dec, 15:00","market":"Full time result","pct":0.5,"legs":[{"side":"Manchester City","odds":1.28,"bookie":"Coral"},{"side":"Draw","odds":7.50,"bookie":"Coolbet"},{"side":"Hull City","odds":12.40,"bookie":"1xBet"}]},
        {"fixture":"Frosinone v Lazio","league":"Serie A - Italy","ko":"Fri 18 Dec, 17:30","market":"Full time result","pct":0.5,"legs":[{"side":"Frosinone","odds":3.04,"bookie":"1xBet"},{"side":"Draw","odds":4.25,"bookie":"Unibet (SE)"},{"side":"Lazio","odds":2.32,"bookie":"1xBet"}]},
        {"fixture":"PFC CSKA Sofia v FC Thun","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","market":"Full time result","pct":0.3,"legs":[{"side":"PFC CSKA Sofia","odds":1.70,"bookie":"1xBet"},{"side":"Draw","odds":4.40,"bookie":"Unibet (NL)"},{"side":"FC Thun","odds":5.50,"bookie":"Unibet (NL)"}]},
        {"fixture":"Valencia v Espanyol","league":"La Liga - Spain","ko":"Sat 19 Dec, 15:15","market":"Full time result","pct":0.2,"legs":[{"side":"Valencia","odds":2.27,"bookie":"1xBet"},{"side":"Draw","odds":3.48,"bookie":"1xBet"},{"side":"Espanyol","odds":3.70,"bookie":"BetOnline.ag"}]},
        {"fixture":"Torino v Cagliari","league":"Serie A - Italy","ko":"Sun 20 Dec, 14:00","market":"Full time result","pct":0.2,"legs":[{"side":"Torino","odds":2.11,"bookie":"1xBet"},{"side":"Draw","odds":3.50,"bookie":"Unibet (SE)"},{"side":"Cagliari","odds":4.19,"bookie":"Pinnacle"}]},
        {"fixture":"Ajax v Getafe","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","market":"Full time result","pct":0.1,"legs":[{"side":"Ajax","odds":1.48,"bookie":"Coral"},{"side":"Draw","odds":5.25,"bookie":"Coolbet"},{"side":"Getafe","odds":7.50,"bookie":"Unibet (NL)"}]},
    ]
    return render_template("arbs.html", arbs_json=json.dumps(arbs), now_str=datetime.datetime.utcnow().strftime("%a %d %b, %H:%M"))
#===GEM_ARBS_END==='''

s = s.replace('if __name__ == "__main__":', route + '\n\nif __name__ == "__main__":', 1) if 'if __name__ == "__main__":' in s else s + "\n\n" + route
ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)

for tpl in ("templates/matches.html", "templates/likely.html", "templates/ai.html", "templates/value.html"):
    if os.path.exists(tpl):
        t = open(tpl, encoding="utf-8").read().replace('href="/pro#arbs"', 'href="/arbs"')
        open(tpl, "w", encoding="utf-8").write(t)

print("[OK] /arbs route wired & header links synced!")