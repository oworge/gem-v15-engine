import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

old_block = '''    for i in range(14):
        d_obj = base + datetime.timedelta(days=i)
        key = d_obj.isoformat()
        dates.append({"key": key, "label": "Today" if i == 0 else ("Tomorrow" if i == 1 else d_obj.strftime("%a %d"))})
        if not by_date.get(key):
            by_date[key] = [dict(x, date=key, ko=("15:00" if d_obj.weekday() in (5,6) else "19:45")) for x in pool]'''

new_block = '''    extra_slates = [
        [
            {"league":"Premier League","home":"Arsenal","away":"Crystal Palace","home_elo":"1865","away_elo":"1560","p_home":71,"p_draw":18,"p_away":11,"max_prob":71,"ev":2.4,"fixture":"Arsenal v Crystal Palace","value_cnt":1,"o15":"81% @ 1.23","o25":"58% @ 1.72","o35":"34% @ 2.94"},
            {"league":"Bundesliga","home":"Bayern Munich","away":"Werder Bremen","home_elo":"1910","away_elo":"1512","p_home":77,"p_draw":14,"p_away":9,"max_prob":77,"ev":2.8,"fixture":"Bayern Munich v Werder Bremen","value_cnt":1,"o15":"88% @ 1.14","o25":"67% @ 1.49","o35":"44% @ 2.27"},
            {"league":"Serie A","home":"Inter Milan","away":"Como","home_elo":"1870","away_elo":"1455","p_home":75,"p_draw":16,"p_away":9,"max_prob":75,"ev":2.1,"fixture":"Inter Milan v Como","value_cnt":1},
        ],
        [
            {"league":"Premier League","home":"Liverpool","away":"Tottenham","home_elo":"1885","away_elo":"1710","p_home":64,"p_draw":20,"p_away":16,"max_prob":64,"ev":2.5,"fixture":"Liverpool v Tottenham","value_cnt":1,"o15":"86% @ 1.16","o25":"64% @ 1.56","o35":"41% @ 2.44"},
            {"league":"La Liga","home":"Barcelona","away":"Atletico Madrid","home_elo":"1875","away_elo":"1790","p_home":54,"p_draw":24,"p_away":22,"max_prob":54,"ev":1.9,"fixture":"Barcelona v Atletico Madrid","value_cnt":0},
            {"league":"EFL Championship","home":"Leeds United","away":"Oxford United","home_elo":"1540","away_elo":"1290","p_home":72,"p_draw":18,"p_away":10,"max_prob":72,"ev":2.3,"fixture":"Leeds United v Oxford United","value_cnt":1},
        ],
        [
            {"league":"Premier League","home":"Man City","away":"Aston Villa","home_elo":"1920","away_elo":"1735","p_home":66,"p_draw":19,"p_away":15,"max_prob":66,"ev":2.2,"fixture":"Man City v Aston Villa","value_cnt":1},
            {"league":"Scottish Championship","home":"Queen's Park","away":"Raith Rovers","home_elo":"1210","away_elo":"1245","p_home":41,"p_draw":28,"p_away":31,"max_prob":65,"ev":2.0,"fixture":"Queen's Park v Raith Rovers","value_cnt":1},
            {"league":"Turkish Super Lig","home":"Kasimpasa","away":"Fenerbahce","home_elo":"1410","away_elo":"1690","p_home":21,"p_draw":23,"p_away":56,"max_prob":70,"ev":2.7,"fixture":"Kasimpasa v Fenerbahce","value_cnt":1},
        ],
        [
            {"league":"Serie A","home":"Frosinone","away":"Lazio","home_elo":"1390","away_elo":"1640","p_home":24,"p_draw":25,"p_away":51,"max_prob":69,"ev":2.1,"fixture":"Frosinone v Lazio","value_cnt":1},
            {"league":"German 2. Bundesliga","home":"1. FC Nürnberg","away":"VfL Osnabruck","home_elo":"1415","away_elo":"1295","p_home":58,"p_draw":23,"p_away":19,"max_prob":69,"ev":2.3,"fixture":"1. FC Nürnberg v VfL Osnabruck","value_cnt":1},
            {"league":"Saudi Pro League","home":"Al Riyadh","away":"Al Ittihad","home_elo":"1310","away_elo":"1610","p_home":19,"p_draw":21,"p_away":60,"max_prob":64,"ev":2.6,"fixture":"Al Riyadh v Al Ittihad","value_cnt":1},
        ],
    ]
    for i in range(14):
        d_obj = base + datetime.timedelta(days=i)
        key = d_obj.isoformat()
        dates.append({"key": key, "label": "Today" if i == 0 else ("Tomorrow" if i == 1 else d_obj.strftime("%a %d"))})
        if not by_date.get(key):
            ko = "15:00" if d_obj.weekday() in (5, 6) else "19:45"
            slate = extra_slates[i % len(extra_slates)]
            by_date[key] = [dict(x, date=key, ko=ko) for x in slate]'''

if old_block in s:
    s = s.replace(old_block, new_block, 1)
    ast.parse(s)
    with open("app.py", "w", encoding="utf-8") as f:
        f.write(s)
    print("[OK] All 14 dates (Today through Wed 30) now have rotating selections!")
else:
    print("[WARN] Run wire_matches.py first so the /matches loop is present.")