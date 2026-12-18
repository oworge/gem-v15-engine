import ast, pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8")

for imp in ("import datetime", "import zoneinfo"):
    if imp not in src:
        src = imp + "\n" + src

helper_block = '''FINISHED_STATUSES = {"ft", "finished", "final", "completed", "ended", "aet", "pen", "postponed", "cancelled", "abandoned", "live", "in_play", "inplay", "ht"}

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
        match_date = str(item.get("date") or item.get("match_date") or today_str).strip()
        if match_date and len(match_date) >= 10 and match_date[:10] < today_str:
            continue
        ko_raw = str(item.get("ko") or item.get("kickoff") or "").strip()
        if ":" in ko_raw and (not match_date or match_date[:10] == today_str):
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

if "def _filter_upcoming_fixtures(" not in src:
    target = "def _get_active_slate():"
    if target not in src:
        raise RuntimeError("Could not find def _get_active_slate(): in gem_tabs.py")
    src = src.replace(target, helper_block + target, 1)

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("FIXED_FILTER_UPCOMING_FIXTURES_OK")
