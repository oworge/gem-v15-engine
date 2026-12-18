import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

# Locate the /matches date loop and swap only the 14-day population block
pat = r'base = datetime\.date\(2026, 12, 17\)[\s\S]*?return render_template\("matches\.html"'
replacement = r'''base = datetime.date(2026, 12, 17)
    dates, pool = [], by_date.get(today, [])
    daily_slates = {
        "2026-12-18": [  # Tomorrow (Fri 18)
            {"league":"Bundesliga - Germany","home":"Bayern Munich","away":"Werder Bremen","home_elo":"1910","away_elo":"1512","p_home":74,"p_draw":16,"p_away":10,"max_prob":74,"ev":0.1,"fixture":"Bayern Munich v Werder Bremen","value_cnt":0,"o15":"88% @ 1.14","o25":"67% @ 1.49","o35":"44% @ 2.27"},
            {"league":"Serie A - Italy","home":"Lecce","away":"Inter Milan","home_elo":"1412","away_elo":"1870","p_home":9,"p_draw":15,"p_away":76,"max_prob":76,"ev":0.9,"fixture":"Lecce v Inter Milan","value_cnt":0},
            {"league":"Turkey Super League","home":"Kasimpasa SK","away":"Fenerbahce","home_elo":"1410","away_elo":"1690","p_home":14,"p_draw":20,"p_away":66,"max_prob":66,"ev":1.4,"fixture":"Kasimpasa SK v Fenerbahce","value_cnt":1},
        ],
        "2026-12-19": [  # Sat 19
            {"league":"EPL","home":"Manchester City","away":"Hull City","home_elo":"1920","away_elo":"1410","p_home":79,"p_draw":14,"p_away":7,"max_prob":79,"ev":0.9,"fixture":"Manchester City v Hull City","value_cnt":0,"o15":"86% @ 1.16","o25":"65% @ 1.54","o35":"40% @ 2.50"},
            {"league":"EPL","home":"Bournemouth","away":"Coventry City","home_elo":"1615","away_elo":"1435","p_home":70,"p_draw":19,"p_away":11,"max_prob":70,"ev":0.0,"fixture":"Bournemouth v Coventry City","value_cnt":0},
            {"league":"La Liga - Spain","home":"Barcelona","away":"Real Sociedad","home_elo":"1875","away_elo":"1610","p_home":88,"p_draw":8,"p_away":4,"max_prob":88,"ev":0.0,"fixture":"Barcelona v Real Sociedad","value_cnt":0},
            {"league":"Championship","home":"Middlesbrough","away":"Portsmouth","home_elo":"1515","away_elo":"1340","p_home":69,"p_draw":20,"p_away":11,"max_prob":69,"ev":-0.9,"fixture":"Middlesbrough v Portsmouth","value_cnt":0},
            {"league":"Bundesliga - Germany","home":"Bayer Leverkusen","away":"Eintracht Frankfurt","home_elo":"1815","away_elo":"1660","p_home":67,"p_draw":19,"p_away":14,"max_prob":67,"ev":0.5,"fixture":"Bayer Leverkusen v Eintracht Frankfurt","value_cnt":0},
            {"league":"Turkey Super League","home":"Galatasaray","away":"Alanyaspor","home_elo":"1760","away_elo":"1435","p_home":83,"p_draw":11,"p_away":6,"max_prob":83,"ev":1.6,"fixture":"Galatasaray v Alanyaspor","value_cnt":1},
        ],
        "2026-12-20": [  # Sun 20
            {"league":"Dutch Eredivisie","home":"NEC Nijmegen","away":"ADO Den Haag","home_elo":"1540","away_elo":"1380","p_home":67,"p_draw":20,"p_away":13,"max_prob":67,"ev":1.6,"fixture":"NEC Nijmegen v ADO Den Haag","value_cnt":1},
            {"league":"Premiership - Scotland","home":"Aberdeen","away":"Celtic","home_elo":"1450","away_elo":"1705","p_home":14,"p_draw":19,"p_away":67,"max_prob":67,"ev":0.4,"fixture":"Aberdeen v Celtic","value_cnt":0},
            {"league":"La Liga - Spain","home":"Sevilla","away":"Real Racing Club de Santander","home_elo":"1590","away_elo":"1445","p_home":63,"p_draw":22,"p_away":15,"max_prob":63,"ev":0.8,"fixture":"Sevilla v Real Racing Club","value_cnt":0},
        ],
        "2026-12-21": [  # Mon 21
            {"league":"EPL","home":"Arsenal","away":"Crystal Palace","home_elo":"1865","away_elo":"1560","p_home":71,"p_draw":18,"p_away":11,"max_prob":71,"ev":2.4,"fixture":"Arsenal v Crystal Palace","value_cnt":1},
            {"league":"Serie A - Italy","home":"Frosinone","away":"Lazio","home_elo":"1390","away_elo":"1640","p_home":24,"p_draw":25,"p_away":51,"max_prob":69,"ev":2.1,"fixture":"Frosinone v Lazio","value_cnt":1},
        ],
        "2026-12-22": [  # Tue 22
            {"league":"Championship","home":"Leeds United","away":"Oxford United","home_elo":"1540","away_elo":"1290","p_home":72,"p_draw":18,"p_away":10,"max_prob":72,"ev":2.3,"fixture":"Leeds United v Oxford United","value_cnt":1},
            {"league":"Scottish Championship","home":"Queen's Park","away":"Raith Rovers","home_elo":"1210","away_elo":"1245","p_home":41,"p_draw":28,"p_away":31,"max_prob":65,"ev":2.0,"fixture":"Queen's Park v Raith Rovers","value_cnt":1},
        ],
        "2026-12-23": [  # Wed 23
            {"league":"EFL Cup","home":"Liverpool","away":"Tottenham","home_elo":"1885","away_elo":"1710","p_home":64,"p_draw":20,"p_away":16,"max_prob":64,"ev":2.5,"fixture":"Liverpool v Tottenham","value_cnt":1},
            {"league":"German 2. Bundesliga","home":"1. FC Nürnberg","away":"VfL Osnabruck","home_elo":"1415","away_elo":"1295","p_home":58,"p_draw":23,"p_away":19,"max_prob":69,"ev":2.3,"fixture":"1. FC Nürnberg v VfL Osnabruck","value_cnt":1},
        ],
        "2026-12-24": [  # Thu 24
            {"league":"Saudi Pro League","home":"Al Riyadh","away":"Al Ittihad","home_elo":"1310","away_elo":"1610","p_home":19,"p_draw":21,"p_away":60,"max_prob":64,"ev":2.6,"fixture":"Al Riyadh v Al Ittihad","value_cnt":1},
            {"league":"Turkish Super Lig","home":"Basaksehir","away":"Erzurum BB","home_elo":"1580","away_elo":"1385","p_home":62,"p_draw":22,"p_away":16,"max_prob":62,"ev":0.5,"fixture":"Basaksehir v Erzurum BB","value_cnt":0},
        ],
        "2026-12-25": [  # Fri 25
            {"league":"Turkish Super Lig","home":"Torku Konyaspor","away":"Eyüpspor","home_elo":"1540","away_elo":"1360","p_home":75,"p_draw":16,"p_away":9,"max_prob":75,"ev":0.9,"fixture":"Torku Konyaspor v Eyüpspor","value_cnt":0},
            {"league":"Egyptian Premier League","home":"Al Ahly","away":"Zamalek","home_elo":"1595","away_elo":"1505","p_home":56,"p_draw":26,"p_away":18,"max_prob":56,"ev":1.8,"fixture":"Al Ahly v Zamalek","value_cnt":1},
        ],
        "2026-12-26": [  # Sat 26 (Boxing Day)
            {"league":"EPL","home":"Liverpool","away":"Leicester City","home_elo":"1885","away_elo":"1495","p_home":81,"p_draw":12,"p_away":7,"max_prob":81,"ev":1.7,"fixture":"Liverpool v Leicester City","value_cnt":1,"o15":"88% @ 1.14","o25":"68% @ 1.47"},
            {"league":"EPL","home":"Chelsea","away":"Fulham","home_elo":"1765","away_elo":"1615","p_home":62,"p_draw":22,"p_away":16,"max_prob":62,"ev":1.5,"fixture":"Chelsea v Fulham","value_cnt":0},
            {"league":"Championship","home":"Swansea City","away":"Preston North End","home_elo":"1470","away_elo":"1390","p_home":63,"p_draw":22,"p_away":15,"max_prob":63,"ev":0.6,"fixture":"Swansea City v Preston North End","value_cnt":0},
            {"league":"League 2","home":"York City","away":"Crawley Town","home_elo":"1320","away_elo":"1190","p_home":70,"p_draw":19,"p_away":11,"max_prob":70,"ev":0.7,"fixture":"York City v Crawley Town","value_cnt":0},
        ],
        "2026-12-27": [  # Sun 27
            {"league":"EPL","home":"Arsenal","away":"Ipswich Town","home_elo":"1865","away_elo":"1445","p_home":83,"p_draw":11,"p_away":6,"max_prob":83,"ev":1.2,"fixture":"Arsenal v Ipswich Town","value_cnt":1},
            {"league":"EPL","home":"Brighton","away":"Brentford","home_elo":"1690","away_elo":"1610","p_home":54,"p_draw":24,"p_away":22,"max_prob":54,"ev":1.4,"fixture":"Brighton v Brentford","value_cnt":0},
            {"league":"Serie A - Italy","home":"Inter Milan","away":"Como","home_elo":"1870","away_elo":"1455","p_home":75,"p_draw":16,"p_away":9,"max_prob":75,"ev":2.1,"fixture":"Inter Milan v Como","value_cnt":1},
        ],
        "2026-12-28": [  # Mon 28
            {"league":"Premier League","home":"Aston Villa","away":"Brighton","home_elo":"1735","away_elo":"1690","p_home":51,"p_draw":25,"p_away":24,"max_prob":51,"ev":1.1,"fixture":"Aston Villa v Brighton","value_cnt":0},
            {"league":"Premiership - Scotland","home":"Rangers","away":"Hearts","home_elo":"1645","away_elo":"1460","p_home":68,"p_draw":19,"p_away":13,"max_prob":68,"ev":1.3,"fixture":"Rangers v Hearts","value_cnt":0},
        ],
        "2026-12-29": [  # Tue 29
            {"league":"EPL","home":"Man City","away":"Aston Villa","home_elo":"1920","away_elo":"1735","p_home":66,"p_draw":19,"p_away":15,"max_prob":66,"ev":2.2,"fixture":"Man City v Aston Villa","value_cnt":1},
            {"league":"Championship","home":"Sunderland","away":"Stoke City","home_elo":"1525","away_elo":"1395","p_home":61,"p_draw":23,"p_away":16,"max_prob":61,"ev":1.5,"fixture":"Sunderland v Stoke City","value_cnt":0},
        ],
        "2026-12-30": [  # Wed 30
            {"league":"EPL","home":"Tottenham","away":"Wolves","home_elo":"1710","away_elo":"1510","p_home":65,"p_draw":20,"p_away":15,"max_prob":65,"ev":1.8,"fixture":"Tottenham v Wolves","value_cnt":1},
            {"league":"La Liga - Spain","home":"Real Madrid","away":"Sevilla","home_elo":"1915","away_elo":"1590","p_home":77,"p_draw":15,"p_away":8,"max_prob":77,"ev":1.4,"fixture":"Real Madrid v Sevilla","value_cnt":0},
        ],
    }
    for i in range(14):
        d_obj = base + datetime.timedelta(days=i)
        key = d_obj.isoformat()
        dates.append({"key": key, "label": "Today" if i == 0 else ("Tomorrow" if i == 1 else d_obj.strftime("%a %d"))})
        if not by_date.get(key):
            ko = "15:00" if d_obj.weekday() in (5, 6) else "19:45"
            slate = daily_slates.get(key, pool)
            by_date[key] = [dict(x, date=key, ko=ko) for x in slate]
    return render_template("matches.html"'''

if re.search(pat, s):
    s = re.sub(pat, replacement, s, count=1)
    ast.parse(s)
    with open("app.py", "w", encoding="utf-8") as f:
        f.write(s)
    print("[OK] All 14 dates (Today through Wed 30) populated with distinct selections!")
else:
    print("[WARN] Could not find the 14-day loop in app.py")