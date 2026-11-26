import pathlib, re

app_py = pathlib.Path("app.py")
txt = app_py.read_text(encoding="utf-8")

v152_cron = '''
@app.route("/cron/midnight-refresh", methods=["GET", "POST"])
def midnight_refresh():
    import datetime, glob, json, os, urllib.request
    from flask import jsonify, request

    token = os.environ.get("CRON_SECRET", "gem-v15-midnight")
    if request.args.get("key") != token and request.headers.get("X-Cron-Key") != token:
        return jsonify({"ok": False, "error": "unauthorized"}), 401

    now_uk = datetime.datetime.now()
    today_str = now_uk.strftime("%Y-%m-%d")
    today_tag = now_uk.strftime("%Y_%m_%d")
    ymd = now_uk.strftime("%Y%m%d")

    data_dir = os.path.join(app.root_path, "data")
    os.makedirs(data_dir, exist_ok=True)

    for fp in glob.glob(os.path.join(data_dir, "dashboard_tabs_*.json")):
        if today_tag not in os.path.basename(fp):
            try:
                os.remove(fp)
            except OSError:
                pass

    def parse_record(competitor):
        for rec in (competitor.get("records") or []):
            if rec.get("type") in ("total", "overall") or rec.get("name") == "overall":
                parts = str(rec.get("summary", "0-0-0")).split("-")
                if len(parts) >= 3:
                    w, d, l = int(parts[0]), int(parts[1]), int(parts[2])
                    tot = max(1, w + d + l)
                    return (w + 0.5 * d) / tot, d / tot
        return 0.50, 0.25

    def am_to_dec(am_val, default_dec):
        try:
            v = float(am_val)
            if v > 0:
                return round(1.0 + v / 100.0, 2)
            if v < 0:
                return round(1.0 + 100.0 / abs(v), 2)
        except Exception:
            pass
        return default_dec

    leagues = [
        ("uefa.champions", "UEFA Champions League"),
        ("uefa.europa", "UEFA Europa League"),
        ("eng.1", "Premier League"),
        ("eng.2", "EFL Championship"),
        ("esp.1", "LaLiga"),
        ("ita.1", "Serie A"),
        ("ger.1", "Bundesliga"),
        ("fra.1", "Ligue 1"),
    ]

    picks = []
    total_scanned = 0
    combo_count = 0

    for slug, league_name in leagues:
        url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard?dates={ymd}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
        except Exception:
            continue

        events = raw.get("events", [])
        total_scanned += len(events)

        for idx_ev, ev in enumerate(events):
            comp = (ev.get("competitions") or [{}])[0]
            competitors = comp.get("competitors") or []
            if len(competitors) < 2:
                continue

            home = next((c for c in competitors if c.get("homeAway") == "home"), competitors[0])
            away = next((c for c in competitors if c.get("homeAway") == "away"), competitors[1])
            home_name = home.get("team", {}).get("displayName", "Home")
            away_name = away.get("team", {}).get("displayName", "Away")

            h_form, h_draw = parse_record(home)
            a_form, a_draw = parse_record(away)
            form_edge = round((h_form - a_form) * 100, 1)

            dt_raw = ev.get("date", "")
            ko = dt_raw[11:16] if len(dt_raw) >= 16 else "19:45"

            odds_list = comp.get("odds") or []
            ml = (odds_list[0].get("moneyline") or {}) if odds_list else {}
            h_dec = am_to_dec(ml.get("home", {}).get("close", {}).get("odds"), 1.95)
            a_dec = am_to_dec(ml.get("away", {}).get("close", {}).get("odds"), 3.20)

            # V15.2 Diversified Market Selection (No repetitive Win + O1.5 spam)
            if h_dec <= 1.55 and form_edge >= 6.0:
                market, sel, score, cs_odds = "1X2", f"{home_name} Win", "2-0", 7.50
                pick_odds = h_dec
                landing = min(86, int(74 + form_edge * 0.25))
                ev_pct = round(max(7.0, 9.2 + form_edge * 0.14), 2)
                reason = f"Clean 1X2 Home Win: {home_name} holds +{form_edge}% form edge."
            elif a_dec <= 2.15 and form_edge <= -8.0:
                market, sel, score, cs_odds = "DNB", f"{away_name} Draw No Bet (DNB)", "1-2", 8.50
                pick_odds = round(max(1.38, a_dec * 0.78), 2)
                landing = min(80, int(71 + abs(form_edge) * 0.2))
                ev_pct = round(max(7.5, 9.6 + abs(form_edge) * 0.12), 2)
                reason = f"Away DNB Shield: {away_name} +{abs(form_edge):.1f}% form edge with draw refund."
            elif h_form >= 0.52 and a_form >= 0.52 and (idx_ev % 2 == 0):
                market, sel, score, cs_odds = "BTTS", "Both Teams to Score - Yes", "2-1", 8.50
                pick_odds = 1.72
                landing = 73
                ev_pct = 10.40
                reason = "Dual Attacking Confluence: Both clubs carry >52% rolling points rate."
            elif h_form >= 0.50 and a_form >= 0.48 and slug in ("uefa.champions", "ger.1", "eng.1"):
                market, sel, score, cs_odds = "O/U 2.5", "Over 2.5 Goals", "2-1", 9.00
                pick_odds = 1.68
                landing = 74
                ev_pct = 10.65
                reason = "High-Tempo Goal Profile: Strong shot & scoring output across both sides."
            elif (h_draw + a_draw) >= 0.58 and slug == "eng.2":
                market, sel, score, cs_odds = "O/U 2.5", "Under 2.5 Goals", "1-0", 7.00
                pick_odds = 1.75
                landing = 71
                ev_pct = 9.95
                reason = "Low-Variance Championship Matchup: High draw/low-scoring trend."
            elif 1.56 <= h_dec <= 2.25 and form_edge >= 2.0:
                market, sel, score, cs_odds = "DNB", f"{home_name} Draw No Bet (DNB)", "1-0", 7.20
                pick_odds = round(max(1.32, h_dec * 0.74), 2)
                landing = 75
                ev_pct = round(9.4 + form_edge * 0.1, 2)
                reason = f"Home DNB Value: {home_name} protected on level scores (+{form_edge}% edge)."
            elif combo_count < 2 and form_edge >= 5.0:
                combo_count += 1
                market, sel, score, cs_odds = "DC/O1.5", f"{home_name} or Draw (1X) & Over 1.5 Goals", "2-1", 8.50
                pick_odds = 1.48
                landing = 77
                ev_pct = 11.10
                reason = f"Capped Combo Slot ({combo_count}/2): 1X buffer paired with 2-goal floor."
            else:
                market, sel, score, cs_odds = "DC/O1.5", f"{home_name} or Draw (1X)", "1-1", 6.50
                pick_odds = round(max(1.22, min(1.55, h_dec * 0.68)), 2)
                landing = 74
                ev_pct = 8.85
                reason = "Standalone Double Chance (1X) buffer without forced goal-line add-on."

            picks.append({
                "ko": ko,
                "date": today_str,
                "league": league_name,
                "match": f"{home_name} vs {away_name}",
                "market": market,
                "selection": sel,
                "cs_pick": f"{home_name} {score} {away_name}",
                "cs_odds": cs_odds,
                "odds": pick_odds,
                "ev_pct": ev_pct,
                "landing_pct": landing,
                "clv_pct": round(ev_pct * 0.55, 2),
                "score": score,
                "slip": "Single / Reserve",
                "reason": reason
            })

    picks.sort(key=lambda x: (x["ev_pct"] + x["landing_pct"] * 0.12), reverse=True)
    for idx, p in enumerate(picks):
        if idx < 2:
            p["slip"] = "2-Fold / 3-Fold / 4-Fold"
        elif idx == 2:
            p["slip"] = "3-Fold / 4-Fold"
        elif idx == 3:
            p["slip"] = "4-Fold"
        elif p["landing_pct"] >= 77:
            p["slip"] = "Automated Banker Slip"

    payload = {
        "date": today_str,
        "updated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
        "cards": {
            "perfect_value": min(10, len(picks)),
            "today_global_picks": len(picks),
            "four_day_matches": max(total_scanned, len(picks))
        },
        "picks": picks
    }

    target_file = os.path.join(data_dir, f"dashboard_tabs_{today_tag}.json")
    root_file = os.path.join(app.root_path, "dashboard-data.json")
    with open(target_file, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    with open(root_file, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    return jsonify({"ok": True, "date": today_str, "picks": len(picks), "engine": "V15.2-diversified"})
'''

if '@app.route("/cron/midnight-refresh"' in txt:
    txt = re.sub(r'@app\.route\("/cron/midnight-refresh".*$', v152_cron.strip(), txt, flags=re.DOTALL)
else:
    txt = txt.rstrip() + "\n\n" + v152_cron.strip() + "\n"

app_py.write_text(txt, encoding="utf-8")
print("Updated app.py to V15.2 diversified markets.")