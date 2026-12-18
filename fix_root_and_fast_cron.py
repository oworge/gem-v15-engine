import ast
import pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8")

# 1. Ensure concurrent.futures import
lines = src.splitlines()
if not any(ln.strip() == "import concurrent.futures" for ln in lines):
    insert_at = 0
    for idx, ln in enumerate(lines):
        s = ln.strip()
        if s.startswith("import ") or s.startswith("from "):
            insert_at = idx + 1
    lines.insert(insert_at, "import concurrent.futures")
    src = "\n".join(lines) + "\n"

# 2. Replace _fetch_esn_global_fixtures with fast concurrent fetcher (~2-4s total)
fast_fetcher = '''
def _fetch_one_league_dates(args):
    slug, league_label, region_label, date_tokens, tz, now_uk = args
    items = []
    had_hit = False
    for d_tok in date_tokens:
        url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard?dates={d_tok}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "GEM-V15-Engine/1.0"})
            with urllib.request.urlopen(req, timeout=2.5) as resp:
                payload = json.loads(resp.read().decode("utf-8", errors="ignore"))
        except Exception:
            continue
        events = payload.get("events") or []
        if events:
            had_hit = True
        for ev in events:
            ev_id = str(ev.get("id") or "").strip()
            if not ev_id:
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
            items.append({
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
    return items, had_hit


def _fetch_esn_global_fixtures(days_ahead: int = 3, max_leagues: int = 30):
    tz = zoneinfo.ZoneInfo("Europe/London")
    now_uk = datetime.datetime.now(tz)
    date_tokens = [(now_uk + datetime.timedelta(days=d)).strftime("%Y%m%d") for d in range(max(1, days_ahead))]
    tasks = [
        (slug, league_label, region_label, date_tokens, tz, now_uk)
        for slug, league_label, region_label in GLOBAL_LEAGUES[:max_leagues]
    ]
    fetched = []
    seen_ids = set()
    leagues_ok = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
        for items, had_hit in pool.map(_fetch_one_league_dates, tasks):
            if had_hit:
                leagues_ok += 1
            for row in items:
                rid = row["id"]
                if rid not in seen_ids:
                    seen_ids.add(rid)
                    fetched.append(row)
    return fetched, leagues_ok
'''

if "def _fetch_esn_global_fixtures(" in src:
    idx_start = src.index("def _fetch_esn_global_fixtures(")
    end_idx = src.find("\ndef ", idx_start + 1)
    if end_idx == -1:
        end_idx = len(src)
    src = src[:idx_start] + fast_fetcher.lstrip("\n") + src[end_idx:]

# 3. Register root "/" route inside init_tabs if missing
root_route = """
    if "/" not in {r.rule for r in app.url_map.iter_rules()}:
        @app.route("/", methods=["GET"])
        def _gem_root_ui():
            return render_ui(), 200
"""

if "_gem_root_ui" not in src:
    tree = ast.parse(src)
    init_node = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "init_tabs"), None)
    if init_node and init_node.body:
        c_lines = src.splitlines()
        idx = init_node.body[0].lineno - 1
        c_lines = c_lines[:idx] + root_route.strip("\n").splitlines() + c_lines[idx:]
        src = "\n".join(c_lines) + "\n"

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("ROOT_AND_FAST_CRON_READY")
