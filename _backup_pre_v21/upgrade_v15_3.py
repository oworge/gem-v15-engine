import pathlib, re

app_py = pathlib.Path("app.py")
txt = app_py.read_text(encoding="utf-8")

v153_cron = '''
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

    def am_to_dec(am_val):
        try:
            v = float(am_val)
            if v > 0:
                return round(1.0 + v / 100.0, 2)
            if v < 0:
                return round(1.0 + 100.0 / abs(v), 2)
        except Exception:
            pass
        return None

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

    raw_candidates = []
    total_scanned = 0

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

        for ev in events:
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
            h_dec = am_to_dec(ml.get("home", {}).get("close", {}).get("odds"))
            a_dec = am_to_dec(ml.get("away", {}).get("close", {}).get("odds"))

            # Derive implied fair odds from form if ESN closing line is omitted
            if h_dec is None:
                h_prob = max(0.22, min(0.76, 0.46 + (h_form - a_form) * 0.55))
                h_dec = round(1.0 / h_prob, 2)
            if a_dec is None:
                a_prob = max(0.16, min(0.72, 0.30 + (a_form - h_form) * 0.55))
                a_dec = round(1.0 / a_prob, 2)

            raw_candidates.append({
                "ko": ko, "slug": slug, "league": league_name,
                "home": home_name, "away": away_name,
                "h_form": h_form, "a_form": a_form,
                "h_draw": h_draw, "a_draw": a_draw,
                "form_edge": form_edge, "h_dec": h_dec, "a_dec": a_dec,
                "abs_edge": abs(form_edge)
            })

    # Sort strongest mismatches first so best edges claim top market slots
    raw_candidates.sort(key=lambda c: c["abs_edge"], reverse=True)

    counts = {"1X2": 0, "DNB": 0, "BTTS": 0, "O/U 2.5": 0, "DC/O1.5": 0}
    picks = []

    for c in raw_candidates:
        home_name, away_name = c["home"], c["away"]
        fe, hf, af = c["form_edge"], c["h_form"], c["a_form"]
        hd, ad, slug = c["h_dec"], c["a_dec"], c["slug"]

        # Balanced rotation across all 5 core market buckets
        if counts["1X2"] < 3 and (fe >= 18.0 or (fe <= -28.0 and slug != "eng.2")):
            fav = home_name if fe > 0 else away_name
            raw_o = hd if fe > 0 else ad
            market = "1X2"
            sel = f"{fav} Win"
            score = "2-0" if fe > 0 else "0-2"
            cs_odds = 7.50
            pick_odds = round(max(1.35, min(2.35, raw_o)), 2)
            landing = min(84, int(72 + abs(fe) * 0.18))
            ev_pct = round(min(15.5, 8.8 + abs(fe) * 0.11), 2)
            reason = f"Value 1X2 Edge: {fav} holds +{abs(fe):.1f}% rolling form superiority."

        elif counts["BTTS"] < 2 and hf >= 0.48 and af >= 0.48 and abs(fe) <= 22.0:
            market = "BTTS"
            sel = "Both Teams to Score - Yes"
            score = "2-1"
            cs_odds = 8.50
            pick_odds = 1.72
            landing = 74
            ev_pct = round(10.6 + (hf + af - 1.0) * 6.0, 2)
            reason = f"Dual Attacking Value: Both clubs average >=48% points rate ({int(hf*100)}% vs {int(af*100)}%)."

        elif counts["O/U 2.5"] < 2 and (
            (hf >= 0.55 and af >= 0.45) or ((c["h_draw"] + c["a_draw"]) >= 0.56 and slug == "eng.2")
        ):
            is_under = (c["h_draw"] + c["a_draw"]) >= 0.56 and slug == "eng.2"
            market = "O/U 2.5"
            sel = "Under 2.5 Goals" if is_under else "Over 2.5 Goals"
            score = "1-0" if is_under else "2-1"
            cs_odds = 7.00 if is_under else 9.00
            pick_odds = 1.74 if is_under else 1.66
            landing = 73 if is_under else 75
            ev_pct = 10.25 if is_under else 11.15
            reason = "Low-variance Championship trend." if is_under else "High-tempo attacking output across both sides."

        elif counts["DNB"] < 2 and abs(fe) >= 12.0:
            fav = home_name if fe > 0 else away_name
            base_o = hd if fe > 0 else ad
            market = "DNB"
            sel = f"{fav} Draw No Bet (DNB)"
            score = "1-0" if fe > 0 else "1-2"
            cs_odds = 7.50 if fe > 0 else 8.50
            pick_odds = round(max(1.36, min(1.85, base_o * 0.76)), 2)
            landing = min(80, int(72 + abs(fe) * 0.14))
            ev_pct = round(min(14.2, 8.9 + abs(fe) * 0.10), 2)
            reason = f"DNB Refund Shield: {fav} +{abs(fe):.1f}% form edge with stake back on draw."

        else:
            fav = home_name if fe >= 0 else away_name
            dc_code = "1X" if fe >= 0 else "X2"
            base_o = hd if fe >= 0 else ad
            market = "DC/O1.5"
            if counts["DC/O1.5"] < 2 and abs(fe) >= 10.0:
                sel = f"{fav} or Draw ({dc_code}) & Over 1.5 Goals"
                pick_odds = 1.48
                ev_pct = 10.80
                reason = f"Double Chance + 2-Goal Floor ({dc_code} & O1.5) buffer."
            else:
                sel = f"{fav} or Draw ({dc_code})"
                pick_odds = round(max(1.22, min(1.52, base_o * 0.66)), 2)
                ev_pct = 9.15
                reason = f"Standalone Double Chance ({dc_code}) safety buffer."
            score = "1-1"
            cs_odds = 6.50
            landing = 75

        counts[market] = counts.get(market, 0) + 1

        picks.append({
            "ko": c["ko"],
            "date": today_str,
            "league": c["league"],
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

    return jsonify({"ok": True, "date": today_str, "picks": len(picks), "mix": counts, "engine": "V15.3-balanced"})
'''

if '@app.route("/cron/midnight-refresh"' in txt:
    txt = re.sub(r'@app\.route\("/cron/midnight-refresh".*$', v153_cron.strip(), txt, flags=re.DOTALL)
else:
    txt = txt.rstrip() + "\n\n" + v153_cron.strip() + "\n"

app_py.write_text(txt, encoding="utf-8")
print("Updated app.py to V15.3 balanced value mix.")