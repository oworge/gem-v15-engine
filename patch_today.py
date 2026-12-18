import ast, pathlib, re

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8")

new_default = "Wed 09 Dec 2026, 08:10 GMT"
new_items = [
    {"id": "ucl-bet-com", "league": "UEFA Champions League", "match": "Real Betis v Como 1907", "h": "Real Betis", "a": "Como 1907", "ko": "17:45", "mk": "Over 1.5 Goals", "od": 1.25, "pr": 80, "ev": 3.1},
    {"id": "ucl-slo-sha", "league": "UEFA Champions League", "match": "Slovan Bratislava v Shakhtar Donetsk", "h": "Slovan Bratislava", "a": "Shakhtar Donetsk", "ko": "17:45", "mk": "Shakhtar Donetsk (X2)", "od": 1.22, "pr": 82, "ev": 3.4},
    {"id": "ch-der-bri", "league": "Sky Bet Championship", "match": "Derby County v Bristol City", "h": "Derby County", "a": "Bristol City", "ko": "19:45", "mk": "Derby County (1X)", "od": 1.29, "pr": 78, "ev": 4.2},
    {"id": "ch-lin-sto", "league": "Sky Bet Championship", "match": "Lincoln City v Stoke City", "h": "Lincoln City", "a": "Stoke City", "ko": "19:45", "mk": "Stoke City (X2)", "od": 1.33, "pr": 76, "ev": 5.8},
    {"id": "ch-pne-por", "league": "Sky Bet Championship", "match": "Preston North End v Portsmouth", "h": "Preston North End", "a": "Portsmouth", "ko": "19:45", "mk": "Preston North End (1X)", "od": 1.36, "pr": 74, "ev": 4.5},
    {"id": "ucl-ars-rma", "league": "UEFA Champions League", "match": "Arsenal v Real Madrid", "h": "Arsenal", "a": "Real Madrid", "ko": "20:00", "mk": "Both Teams to Score: Yes", "od": 1.55, "pr": 65, "ev": 4.8},
    {"id": "ucl-bvb-int", "league": "UEFA Champions League", "match": "Borussia Dortmund v Inter Milan", "h": "Borussia Dortmund", "a": "Inter Milan", "ko": "20:00", "mk": "Both Teams to Score: Yes", "od": 1.53, "pr": 66, "ev": 4.4},
    {"id": "ucl-las-fen", "league": "UEFA Champions League", "match": "LASK v Fenerbahce", "h": "LASK", "a": "Fenerbahce", "ko": "20:00", "mk": "Over 1.5 Goals", "od": 1.26, "pr": 79, "ev": 3.3},
    {"id": "ucl-len-bod", "league": "UEFA Champions League", "match": "RC Lens v Bodo/Glimt", "h": "RC Lens", "a": "Bodo/Glimt", "ko": "20:00", "mk": "Bodo/Glimt (X2)", "od": 1.50, "pr": 68, "ev": 5.0},
    {"id": "ucl-liv-por", "league": "UEFA Champions League", "match": "Liverpool v FC Porto", "h": "Liverpool", "a": "FC Porto", "ko": "20:00", "mk": "Liverpool (1X)", "od": 1.15, "pr": 87, "ev": 3.8},
    {"id": "ucl-psv-atm", "league": "UEFA Champions League", "match": "PSV v Atletico Madrid", "h": "PSV", "a": "Atletico Madrid", "ko": "20:00", "mk": "Both Teams to Score: Yes", "od": 1.57, "pr": 64, "ev": 4.2},
    {"id": "ucl-stu-lil", "league": "UEFA Champions League", "match": "VfB Stuttgart v LOSC Lille", "h": "VfB Stuttgart", "a": "LOSC Lille", "ko": "20:00", "mk": "Over 1.5 Goals", "od": 1.24, "pr": 81, "ev": 5.4},
    {"id": "ch-sou-bur", "league": "Sky Bet Championship", "match": "Southampton v Burnley", "h": "Southampton", "a": "Burnley", "ko": "20:00", "mk": "Southampton (1X)", "od": 1.18, "pr": 85, "ev": 5.2},
]

src = re.sub(r'UPDATED_DEFAULT\s*=\s*.*', f'UPDATED_DEFAULT = {new_default!r}', src, count=1)
src = re.sub(r'SLATE_ITEMS\s*=\s*\[.*?\]\s*(?=\n)', f'SLATE_ITEMS = {new_items!r}\n', src, count=1, flags=re.S)

old_get_active = '''def _get_active_slate():
    persisted = _load_persisted_slate()
    if persisted:
        return str(persisted.get("updated") or UPDATED_DEFAULT), list(persisted.get("fixtures") or [])
    fresh = _build_slate_payload(source="built-in-tue-08-dec")
    return str(fresh["updated"]), list(fresh["fixtures"])'''

new_get_active = '''def _get_active_slate():
    tz = zoneinfo.ZoneInfo("Europe/London")
    today_tag = datetime.datetime.now(tz).strftime("%d %b %Y")
    persisted = _load_persisted_slate()
    if persisted and today_tag in str(persisted.get("updated") or ""):
        return str(persisted.get("updated") or UPDATED_DEFAULT), list(persisted.get("fixtures") or [])
    fresh = _build_slate_payload(source="live-wed-09-dec")
    _save_persisted_slate(fresh)
    return str(fresh["updated"]), list(fresh["fixtures"])'''

if old_get_active in src:
    src = src.replace(old_get_active, new_get_active, 1)

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("PATCHED_WED_09_DEC_OK")
