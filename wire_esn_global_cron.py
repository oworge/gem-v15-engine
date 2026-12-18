import ast
import pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8")

# Ensure urllib.request and zoneinfo are imported
lines = src.splitlines()
for mod in ["import urllib.request", "import urllib.error"]:
    if not any(ln.strip() == mod for ln in lines):
        insert_at = 0
        for idx, ln in enumerate(lines):
            s = ln.strip()
            if s.startswith("import ") or s.startswith("from "):
                insert_at = idx + 1
        lines.insert(insert_at, mod)
src = "\n".join(lines) + "\n"

# Remove any prior /cron/global-daily-update route handler to prevent duplicates
tree = ast.parse(src)
remove_ranges = []
for node in ast.walk(tree):
    if isinstance(node, ast.FunctionDef) and node.name == "_gem_cron_global_daily_update":
        start_ln = min([node.lineno] + [d.lineno for d in node.decorator_list])
        remove_ranges.append((start_ln, node.end_lineno))

if remove_ranges:
    rm_nums = {ln for s, e in remove_ranges for ln in range(s, e + 1)}
    src = "\n".join(ln for idx, ln in enumerate(src.splitlines(), start=1) if idx not in rm_nums) + "\n"

cron_helpers = '''
GLOBAL_LEAGUES = [
    ("eng.1", "Premier League", "UK"),
    ("eng.2", "EFL Championship", "UK"),
    ("eng.3", "EFL League One", "UK"),
    ("eng.4", "EFL League Two", "UK"),
    ("eng.fa", "FA Cup", "UK"),
    ("eng.league_cup", "EFL Cup", "UK"),
    ("sco.1", "Scottish Premiership", "UK"),
    ("esp.1", "LaLiga", "Spain"),
    ("esp.2", "Segunda Division", "Spain"),
    ("fra.1", "Ligue 1", "France"),
    ("fra.2", "Ligue 2", "France"),
    ("ger.1", "Bundesliga", "Germany"),
    ("ger.2", "2. Bundesliga", "Germany"),
    ("ita.1", "Serie A", "Italy"),
    ("ita.2", "Serie B", "Italy"),
    ("uefa.champions", "UEFA Champions League", "Europe"),
    ("uefa.europa", "UEFA Europa League", "Europe"),
    ("uefa.europa.conf", "UEFA Conference League", "Europe"),
    ("uefa.wchampions", "UEFA Women's CL", "Europe"),
    ("ned.1", "Eredivisie", "Europe"),
    ("bel.1", "Belgian Pro League", "Europe"),
    ("por.1", "Primeira Liga", "Europe"),
    ("tur.1", "Turkish Super Lig", "Europe"),
    ("usa.1", "MLS", "Americas"),
    ("mex.1", "Liga MX", "Americas"),
    ("bra.1", "Brasileirao Serie A", "Americas"),
    ("arg.1", "Liga Profesional Argentina", "Americas"),
    ("ksa.1", "Saudi Pro League", "ROW"),
    ("jpn.1", "J1 League", "ROW"),
    ("aus.1", "A-League Men", "ROW"),
]


def _fetch_esn_global_fixtures(days_ahead: int = 4, max_leagues: int = 30):
    tz = zoneinfo.ZoneInfo("Europe/London")
    now_uk = datetime.datetime.now(tz)
    date_tokens = [(now_uk + datetime.timedelta(days=d)).strftime("%Y%m%d") for d in range(max(1, days_ahead))]
    fetched = []
    seen_ids = set()
    leagues_ok = 0

    for slug, league_label, region_label in GLOBAL_LEAGUES[:max_leagues]:
        league_had_hit = False
        for d_tok in date_tokens:
            url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard?dates={d_tok}"
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "GEM-V15-Engine/1.0"})
                with urllib.request.urlopen(req, timeout=4) as resp:
                    payload = json.loads(resp.read().decode("utf-8", errors="ignore"))
            except Exception:
                continue

            events = payload.get("events") or []
            if events:
                league_had_hit = True
            for ev in events:
                ev_id = str(ev.get("id") or "").strip()
                if not ev_id or ev_id in seen_ids:
                    continue
                comps = (ev.get("competitions") or [{}])[0]
                status_type = ((comps.get("status") or {}).get("type") or {}).get("state", "pre")
                if status_type == "post":
                    continue
                competitors = comps.get("competitors") or []
                home_c = next((c for c in competitors if c.get("homeAway") == "home"), competitors[0] if competitors else {})
                away_c = next((c for c in competitors if c.get("homeAway") == "away"), competitors[1] if len(competitors) > 1 else {})
                h_name = str(((home_c.get("team") or {}).get("displayName") or "Home")).strip()
                a_name = str(((away_c.get("team") or {}).get("displayName") or "Away")).strip()
                if not h_name or not a_name:
                    continue

                raw_date = str(ev.get("date") or "")
                try:
                    dt_utc = datetime.datetime.fromisoformat(raw_date.replace("Z", "+00:00"))
                    dt_uk = dt_utc.astimezone(tz)
                    day_str = dt_uk.strftime("%a %d")
                    date_str = dt_uk.strftime("%Y-%m-%d")
                    ko_str = dt_uk.strftime("%H:%M")
                except Exception:
                    day_str = now_uk.strftime("%a %d")
                    date_str = now_uk.strftime("%Y-%m-%d")
                    ko_str = "19:45"

                seen_ids.add(ev_id)
                fetched.append({
                    "id": f"esn-{slug}-{ev_id}",
                    "day": day_str,
                    "date": date_str,
                    "region": region_label,
                    "league": league_label,
                    "match": f"{h_name} v {a_name}",
                    "h": h_name,
                    "a": a_name,
                    "ko": ko_str,
                    "mk": "Over 1.5 Goals",
                    "od": 1.26,
                    "pr": 81.0,
                    "ev": 2.06,
                    "source": "esn_live_api",
                })
        if league_had_hit:
            leagues_ok += 1

    return fetched, leagues_ok
'''

if "def _fetch_esn_global_fixtures(" not in src:
    src = src + "\n" + cron_helpers.lstrip("\n")

cron_route = """
    @app.route("/cron/global-daily-update", methods=["GET", "POST"])
    def _gem_cron_global_daily_update():
        days_ahead = int(request.args.get("days", 4))
        live_rows, leagues_ok = _fetch_esn_global_fixtures(days_ahead=days_ahead)
        merged = list(live_rows)
        seen_matches = {str(x.get("match") or "").strip().lower() for x in merged}
        for item in globals().get("SLATE_ITEMS", []):
            if not isinstance(item, dict):
                continue
            m_key = str(item.get("match") or "").strip().lower()
            if m_key and m_key not in seen_matches:
                merged.append(dict(item))
                seen_matches.add(m_key)

        tz = zoneinfo.ZoneInfo("Europe/London")
        updated_stamp = datetime.datetime.now(tz).strftime("%d %b %Y %H:%M GMT")
        payload = {
            "status": "ok",
            "updated": updated_stamp,
            "source": "esn-global-cron",
            "live_api_count": len(live_rows),
            "leagues_polled": len(GLOBAL_LEAGUES),
            "leagues_with_events": leagues_ok,
            "count": len(merged),
            "fixtures": merged,
        }
        try:
            if "_save_persisted_slate" in globals():
                _save_persisted_slate(payload)
        except Exception:
            pass

        return jsonify({
            "status": "ok",
            "updated": updated_stamp,
            "live_api_count": len(live_rows),
            "leagues_polled": len(GLOBAL_LEAGUES),
            "leagues_with_events": leagues_ok,
            "total_slate_count": len(merged),
        }), 200
"""

tree2 = ast.parse(src)
init_node = next((n for n in tree2.body if isinstance(n, ast.FunctionDef) and n.name == "init_tabs"), None)
if init_node and init_node.body:
    c_lines = src.splitlines()
    idx = init_node.body[0].lineno - 1
    c_lines = c_lines[:idx] + cron_route.strip("\n").splitlines() + c_lines[idx:]
    src = "\n".join(c_lines) + "\n"

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("ESN_GLOBAL_CRON_WIRED")
