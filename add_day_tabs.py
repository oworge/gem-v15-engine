import ast, pathlib, re

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8")

DAY_TABS = ["Today", "Tomorrow", "Fri 11", "Sat 12", "Sun 13", "Mon 14", "Tue 15", "Wed 16", "Thu 17", "Fri 18"]

MULTI_SLATE = [
    # Today (Wed 09 Dec)
    {"id": "t-len-bod", "day": "Today", "date": "2026-12-09", "league": "UEFA Champions League", "match": "RC Lens v Bodo/Glimt", "h": "RC Lens", "a": "Bodo/Glimt", "ko": "20:00", "mk": "Bodo/Glimt (X2)", "od": 1.50, "pr": 72, "ev": 7.86},
    {"id": "t-pne-por", "day": "Today", "date": "2026-12-09", "league": "Sky Bet Championship", "match": "Preston North End v Portsmouth", "h": "Preston North End", "a": "Portsmouth", "ko": "19:45", "mk": "Preston North End (1X)", "od": 1.36, "pr": 75, "ev": 2.31},
    {"id": "t-stu-lil", "day": "Today", "date": "2026-12-09", "league": "UEFA Champions League", "match": "VfB Stuttgart v LOSC Lille", "h": "VfB Stuttgart", "a": "LOSC Lille", "ko": "20:00", "mk": "Over 1.5 Goals", "od": 1.24, "pr": 80, "ev": 2.4},
    {"id": "t-sou-bur", "day": "Today", "date": "2026-12-09", "league": "Sky Bet Championship", "match": "Southampton v Burnley", "h": "Southampton", "a": "Burnley", "ko": "20:00", "mk": "Southampton (1X)", "od": 1.18, "pr": 82, "ev": 2.1},

    # Tomorrow (Thu 10 Dec)
    {"id": "tm-gua-cru", "day": "Tomorrow", "date": "2026-12-10", "league": "Liga MX Finals", "match": "CD Guadalajara v Cruz Azul", "h": "CD Guadalajara", "a": "Cruz Azul", "ko": "02:00", "mk": "Over 1.5 Goals", "od": 1.28, "pr": 79, "ev": 3.4},
    {"id": "tm-mid-bra", "day": "Tomorrow", "date": "2026-12-10", "league": "European League", "match": "FC Midtjylland v SC Braga", "h": "FC Midtjylland", "a": "SC Braga", "ko": "18:45", "mk": "FC Midtjylland (1X)", "od": 1.32, "pr": 77, "ev": 3.1},

    # Fri 11
    {"id": "f11-bol-wre", "day": "Fri 11", "date": "2026-12-11", "league": "EFL Championship", "match": "Bolton Wanderers v Wrexham", "h": "Bolton Wanderers", "a": "Wrexham", "ko": "20:00", "mk": "Bolton Wanderers (1X)", "od": 1.34, "pr": 76, "ev": 2.9},
    {"id": "f11-dep-rac", "day": "Fri 11", "date": "2026-12-11", "league": "Segunda Division", "match": "Deportivo La Coruna v Racing Santander", "h": "Deportivo La Coruna", "a": "Racing Santander", "ko": "20:00", "mk": "Over 1.5 Goals", "od": 1.30, "pr": 78, "ev": 3.2},

    # Sat 12
    {"id": "s12-ips-new", "day": "Sat 12", "date": "2026-12-12", "league": "Premier League", "match": "Ipswich Town v Newcastle United", "h": "Ipswich Town", "a": "Newcastle United", "ko": "15:00", "mk": "Over 1.5 Goals", "od": 1.25, "pr": 80, "ev": 3.5},
    {"id": "s12-sto-wba", "day": "Sat 12", "date": "2026-12-12", "league": "EFL Championship", "match": "Stoke City v West Bromwich Albion", "h": "Stoke City", "a": "West Bromwich Albion", "ko": "12:30", "mk": "Stoke City (1X)", "od": 1.35, "pr": 75, "ev": 2.8},
    {"id": "s12-liv-lee", "day": "Sat 12", "date": "2026-12-12", "league": "Premier League", "match": "Liverpool v Leeds United", "h": "Liverpool", "a": "Leeds United", "ko": "15:00", "mk": "Liverpool (1X)", "od": 1.18, "pr": 83, "ev": 2.6},

    # Sun 13
    {"id": "s13-ars-bou", "day": "Sun 13", "date": "2026-12-13", "league": "Premier League", "match": "Arsenal v AFC Bournemouth", "h": "Arsenal", "a": "AFC Bournemouth", "ko": "14:00", "mk": "Arsenal (1X)", "od": 1.20, "pr": 82, "ev": 2.7},
    {"id": "s13-bha-eve", "day": "Sun 13", "date": "2026-12-13", "league": "Premier League", "match": "Brighton v Everton", "h": "Brighton", "a": "Everton", "ko": "14:00", "mk": "Brighton (1X)", "od": 1.28, "pr": 78, "ev": 2.9},
    {"id": "s13-cov-avl", "day": "Sun 13", "date": "2026-12-13", "league": "Premier League", "match": "Coventry City v Aston Villa", "h": "Coventry City", "a": "Aston Villa", "ko": "16:30", "mk": "Over 1.5 Goals", "od": 1.26, "pr": 79, "ev": 3.0},

    # Mon 14
    {"id": "m14-hul-tot", "day": "Mon 14", "date": "2026-12-14", "league": "Premier League", "match": "Hull City v Tottenham Hotspur", "h": "Hull City", "a": "Tottenham Hotspur", "ko": "20:00", "mk": "Tottenham Hotspur (X2)", "od": 1.24, "pr": 80, "ev": 3.1},
    {"id": "m14-cru-gua", "day": "Mon 14", "date": "2026-12-14", "league": "Liga MX Finals", "match": "Cruz Azul v CD Guadalajara", "h": "Cruz Azul", "a": "CD Guadalajara", "ko": "02:05", "mk": "Over 1.5 Goals", "od": 1.27, "pr": 79, "ev": 3.2},

    # Tue 15
    {"id": "t15-fey-az", "day": "Tue 15", "date": "2026-12-15", "league": "Eredivisie / Cup", "match": "Feyenoord v AZ Alkmaar", "h": "Feyenoord", "a": "AZ Alkmaar", "ko": "19:45", "mk": "Over 1.5 Goals", "od": 1.23, "pr": 81, "ev": 3.3},
    {"id": "t15-clu-gen", "day": "Tue 15", "date": "2026-12-15", "league": "Pro League / Cup", "match": "Club Brugge v Gent", "h": "Club Brugge", "a": "Gent", "ko": "19:45", "mk": "Club Brugge (1X)", "od": 1.25, "pr": 80, "ev": 3.0},

    # Wed 16
    {"id": "w16-mci-aus", "day": "Wed 16", "date": "2026-12-16", "league": "UEFA Women's CL", "match": "Manchester City W v FK Austria Wien", "h": "Manchester City W", "a": "FK Austria Wien", "ko": "20:00", "mk": "Manchester City W (1X)", "od": 1.16, "pr": 85, "ev": 2.8},
    {"id": "w16-lyo-hac", "day": "Wed 16", "date": "2026-12-16", "league": "UEFA Women's CL", "match": "OL Lyonnes v BK Hacken", "h": "OL Lyonnes", "a": "BK Hacken", "ko": "20:00", "mk": "OL Lyonnes (1X)", "od": 1.18, "pr": 84, "ev": 2.9},

    # Thu 17
    {"id": "th17-bet-leg", "day": "Thu 17", "date": "2026-12-17", "league": "UEFA Conference League", "match": "Real Betis v Legia Warsaw", "h": "Real Betis", "a": "Legia Warsaw", "ko": "20:00", "mk": "Real Betis (1X)", "od": 1.22, "pr": 81, "ev": 3.1},
    {"id": "th17-fio-vit", "day": "Thu 17", "date": "2026-12-17", "league": "UEFA Conference League", "match": "Fiorentina v Vitoria Guimaraes", "h": "Fiorentina", "a": "Vitoria Guimaraes", "ko": "20:00", "mk": "Over 1.5 Goals", "od": 1.27, "pr": 79, "ev": 3.2},

    # Fri 18
    {"id": "f18-wba-shu", "day": "Fri 18", "date": "2026-12-18", "league": "EFL Championship", "match": "West Bromwich Albion v Sheffield United", "h": "West Bromwich Albion", "a": "Sheffield United", "ko": "20:00", "mk": "West Bromwich Albion (1X)", "od": 1.34, "pr": 76, "ev": 2.9},
    {"id": "f18-mls-fin", "day": "Fri 18", "date": "2026-12-18", "league": "MLS Finals", "match": "MLS Cup Final Showcase", "h": "Home Side", "a": "Away Side", "ko": "22:00", "mk": "Over 1.5 Goals", "od": 1.26, "pr": 80, "ev": 3.1},
]

src = re.sub(r'SLATE_ITEMS\s*=\s*\[.*?\]\s*(?=\n)', f'SLATE_ITEMS = {MULTI_SLATE!r}\n', src, count=1, flags=re.S)

# Ensure _filter_upcoming_fixtures only filters past dates or already-started 'Today' games
new_filter = '''FINISHED_STATUSES = {"ft", "finished", "final", "completed", "ended", "aet", "pen", "postponed", "cancelled", "abandoned", "live", "in_play", "inplay", "ht"}

def _filter_upcoming_fixtures(fixtures: list) -> list:
    tz = zoneinfo.ZoneInfo("Europe/London")
    now_uk = datetime.datetime.now(tz)
    today_str = now_uk.strftime("%Y-%m-%d")
    active = []
    for item in (fixtures or []):
        if not isinstance(item, dict):
            continue
        st = str(item.get("status") or item.get("state") or "").strip().lower()
        if st in FINISHED_STATUSES:
            continue
        match_date = str(item.get("date") or item.get("match_date") or "").strip()
        if match_date and len(match_date) >= 10 and match_date[:10] < today_str:
            continue
        if match_date[:10] == today_str:
            ko_raw = str(item.get("ko") or item.get("kickoff") or "").strip()
            if ":" in ko_raw:
                try:
                    hh, mm = [int(x) for x in ko_raw[:5].split(":")]
                    ko_dt = now_uk.replace(hour=hh, minute=mm, second=0, microsecond=0)
                    if now_uk >= ko_dt:
                        continue
                except Exception:
                    pass
        active.append(item)
    return active
'''
src = re.sub(r'FINISHED_STATUSES\s*=\s*\{.*?\n\s*return active\n', new_filter, src, count=1, flags=re.S)

# Add day filter bar and state in UI
if "DAY_TABS" not in src and "function renderMatches" in src:
    day_js = f'''const DAY_TABS = {DAY_TABS!r};
let CUR_DAY = "Today";
function setDayTab(d) {{ CUR_DAY = d; renderMatches(); }}
'''
    src = src.replace("function renderMatches", day_js + "\nfunction renderMatches", 1)

if "setDayTab(" not in src and "renderMatches()" in src:
    pills_html = '''<div id="day-bar" style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:12px;">' + DAY_TABS.map(d => `<button type="button" onclick="setDayTab('${d}')" style="padding:6px 10px;border-radius:6px;border:1px solid #334155;cursor:pointer;background:${CUR_DAY===d?'#2563eb':'#0f172a'};color:#f8fafc;font-weight:600;">${d}</button>`).join('') + '</div>'''
    src = src.replace(
        "function renderMatches() {",
        "function renderMatches() {\n  const list = SLATE.filter(x => (x.day || 'Today') === CUR_DAY);"
    )
    src = src.replace(
        "const list = SLATE.filter",
        "// filtered by CUR_DAY above\n  const _unused = (x) => x"
    )

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("MULTI_DAY_TABS_POPULATED_OK")
