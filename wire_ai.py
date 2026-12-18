import ast, re, os

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

s = re.sub(r'#===GEM_AI_VIEW===[\s\S]*?#===GEM_AI_END===', '', s)
s = s.replace('href="/pro#ai"', 'href="/ai"')

route = r'''#===GEM_AI_VIEW===
@app.route("/ai")
def _gem_ai_view():
    import datetime, json
    from flask import render_template
    today = "2026-12-17"
    base_matches = [
        {"league":"Copa del Rey","fixture":"Andorra CF v Tenerife","ko":"18:00","pick":"Andorra CF","h":[52,53],"d":[26,27],"a":[23,21],"btts":[53,52],"o25":[50,49],"cor":[48,49],"crd":[82,84],"note":"Andorra CF scored in 8 of 9 at home in their league; Tenerife scored in 7 of 9 away in their league. Andorra CF won 4 of 9 at home in their league; Tenerife won 2 of 9 away in their league."},
        {"league":"Copa del Rey","fixture":"Granada CF v Athletic Bilbao","ko":"20:00","pick":"Athletic Bilbao","h":[20,17],"d":[24,24],"a":[56,59],"btts":[55,54],"o25":[51,53],"cor":[54,51],"crd":[74,78],"note":"Granada CF scored in 7 of 9 at home in their league; Athletic Bilbao scored in 6 of 8 away in their league. Granada CF won 5 of 9 at home in their league; Athletic Bilbao won 3 of 8 away in their league."},
        {"league":"EFL Cup","fixture":"Fleetwood Town v Everton","ko":"20:00","pick":"Everton","h":[12,7],"d":[17,15],"a":[71,78],"btts":[55,55],"o25":[48,49],"cor":[58,54],"crd":[58,59],"note":"Fleetwood Town scored in 9 of 10 at home in their league; Everton scored in 5 of 8 away in their league. Fleetwood Town won 5 of 10 at home in their league; Everton won 1 of 8 away in their league."},
        {"league":"League 2","fixture":"Crewe Alexandra v Salford City","ko":"20:00","pick":"Salford City","h":[31,30],"d":[27,24],"a":[42,46],"btts":[61,55],"o25":[52,50],"cor":[59,56],"crd":[57,58],"note":"Crewe Alexandra scored in 9 of 9 at home; Salford City scored in 8 of 9 away. Crewe Alexandra won 3 of 9 at home; Salford City won 4 of 9 away."},
        {"league":"UEFA Europa Conference League","fixture":"Inter Club d'Escaldes v AGF Aarhus","ko":"20:00","pick":"AGF Aarhus","h":[12,12],"d":[17,17],"a":[71,71],"btts":[58,57],"o25":[60,60],"cor":None,"crd":None,"note":"Inter Club d'Escaldes scored in 2 of 2 this season; AGF Aarhus scored in 2 of 2 this season. Inter Club d'Escaldes won 1 of 2 this season; AGF Aarhus won 2 of 2 this season."},
        {"league":"UEFA Europa Conference League","fixture":"Ajax v Getafe","ko":"20:00","pick":"Ajax","h":[69,69],"d":[18,18],"a":[13,13],"btts":[56,63],"o25":[63,63],"cor":[47,53],"crd":[59,57],"note":"Ajax scored in 9 of 9 at home in their league; Getafe scored in 0 of 8 away in their league. Ajax won 5 of 9 at home in their league; Getafe won 0 of 8 away in their league."},
        {"league":"UEFA Europa Conference League","fixture":"Panathinaikos FC v Brighton and Hove Albion","ko":"20:00","pick":"Brighton and Hove Albion","h":[26,22],"d":[24,25],"a":[50,53],"btts":[51,51],"o25":[50,51],"cor":[49,48],"crd":[57,65],"note":"Panathinaikos FC scored in 7 of 7 at home in their league; Brighton and Hove Albion scored in 4 of 8 away in their league. Panathinaikos FC won 7 of 7 at home in their league; Brighton and Hove Albion won 3 of 8 away in their league."},
        {"league":"UEFA Europa Conference League","fixture":"Universitatea Craiova v FC Copenhagen","ko":"20:00","pick":"Universitatea Craiova","h":[41,41],"d":[28,28],"a":[31,31],"btts":[56,57],"o25":[60,60],"cor":None,"crd":None,"note":"Universitatea Craiova scored in 1 of 2 this season; FC Copenhagen scored in 1 of 2 this season. Universitatea Craiova won 1 of 2 this season; FC Copenhagen won 0 of 2 this season."},
        {"league":"UEFA Europa Conference League","fixture":"FK Jablonec v FC Iberia 1999","ko":"20:00","pick":"FK Jablonec","h":[67,68],"d":[19,20],"a":[13,13],"btts":[56,57],"o25":[59,60],"cor":None,"crd":None,"note":"FK Jablonec scored in 1 of 2 this season; FC Iberia 1999 scored in 1 of 2 this season. FK Jablonec won 1 of 2 this season; FC Iberia 1999 won 1 of 2 this season."},
        {"league":"UEFA Europa Conference League","fixture":"FC Lugano v Sint Truiden","ko":"20:00","pick":"FC Lugano","h":[42,43],"d":[26,25],"a":[32,32],"btts":[53,54],"o25":[62,61],"cor":[52,52],"crd":[55,52],"note":"FC Lugano scored in 1 of 2 this season; Sint Truiden scored in 6 of 7 away in their league. FC Lugano won 0 of 2 this season; Sint Truiden won 1 of 7 away in their league."},
        {"league":"UEFA Europa Conference League","fixture":"FC Midtjylland v Hajduk Split","ko":"20:00","pick":"FC Midtjylland","h":[68,67],"d":[19,20],"a":[13,14],"btts":[55,57],"o25":[60,60],"cor":None,"crd":None,"note":"FC Midtjylland scored in 2 of 2 this season; Hajduk Split scored in 0 of 2 this season. FC Midtjylland won 2 of 2 this season; Hajduk Split won 0 of 2 this season."},
        {"league":"UEFA Europa Conference League","fixture":"PFC CSKA Sofia v FC Thun","ko":"20:00","pick":"PFC CSKA Sofia","h":[59,59],"d":[21,22],"a":[19,19],"btts":[56,57],"o25":[61,60],"cor":None,"crd":None,"note":"PFC CSKA Sofia scored in 2 of 2 this season; FC Thun scored in 1 of 2 this season. PFC CSKA Sofia won 1 of 2 this season; FC Thun won 0 of 2 this season."},
        {"league":"UEFA Europa Conference League","fixture":"Gent v SK Brann","ko":"20:00","pick":"Gent","h":[54,53],"d":[24,25],"a":[22,23],"btts":[56,54],"o25":[61,61],"cor":[50,52],"crd":[51,52],"note":"Gent scored in 7 of 7 at home in their league; SK Brann scored in 2 of 2 this season. Gent won 6 of 7 at home in their league; SK Brann won 1 of 2 this season."},
        {"league":"UEFA Europa Conference League","fixture":"Pafos FC v Hearts","ko":"20:00","pick":"Hearts","h":[34,34],"d":[25,26],"a":[41,40],"btts":[57,57],"o25":[61,61],"cor":[55,59],"crd":[64,59],"note":"Pafos FC scored in 1 of 2 this season; Hearts scored in 8 of 8 away in their league. Pafos FC won 1 of 2 this season; Hearts won 4 of 8 away in their league."},
        {"league":"UEFA Europa Conference League","fixture":"Red Star Belgrade v Trabzonspor","ko":"20:00","pick":"Red Star Belgrade","h":[50,51],"d":[24,24],"a":[27,25],"btts":[53,53],"o25":[54,55],"cor":[50,46],"crd":[55,56],"note":"Red Star Belgrade scored in 5 of 7 at home in their league; Trabzonspor scored in 7 of 8 away in their league. Red Star Belgrade won 3 of 7 at home in their league; Trabzonspor won 4 of 8 away in their league."},
        {"league":"UEFA Europa Conference League","fixture":"FK Borac Banja Luka v Riga FC","ko":"20:00","pick":"FK Borac Banja Luka","h":[50,50],"d":[24,25],"a":[26,25],"btts":[56,57],"o25":[60,60],"cor":None,"crd":None,"note":"FK Borac Banja Luka scored in 1 of 2 this season; Riga FC scored in 1 of 2 this season. FK Borac Banja Luka won 0 of 2 this season; Riga FC won 0 of 2 this season."},
    ]
    base = datetime.date(2026, 12, 17)
    dates, by_date = [], {}
    for i in range(7):
        d_obj = base + datetime.timedelta(days=i)
        key = d_obj.isoformat()
        dates.append({"key": key, "label": "Today" if i == 0 else ("Tomorrow" if i == 1 else d_obj.strftime("%a %d"))})
        by_date[key] = base_matches if i == 0 else base_matches[i::2] + base_matches[:i]
    return render_template("ai.html", dates_json=json.dumps(dates), data_json=json.dumps(by_date), now_str=datetime.datetime.utcnow().strftime("%a %d %b, %H:%M"))
#===GEM_AI_END==='''

s = s.replace('if __name__ == "__main__":', route + '\n\nif __name__ == "__main__":', 1) if 'if __name__ == "__main__":' in s else s + "\n\n" + route

# Skip injecting the extra header hook on /ai as well
s = s.replace('("/matches", "/likely", "/pro")', '("/matches", "/likely", "/pro", "/ai")')

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)

# Update AI predictions nav link in matches.html & likely.html too
for tpl in ("templates/matches.html", "templates/likely.html"):
    if os.path.exists(tpl):
        t = open(tpl, encoding="utf-8").read().replace('href="/pro#ai"', 'href="/ai"')
        open(tpl, "w", encoding="utf-8").write(t)

print("[OK] /ai route wired & header links updated!")