import ast, pathlib, re

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8")

filter_helper = '''FINISHED_STATUSES = {"ft", "finished", "final", "completed", "ended", "aet", "pen", "postponed", "cancelled", "abandoned", "live", "in_play", "inplay", "ht"}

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
                # Remove immediately once kickoff time passes (or once match window has elapsed)
                if now_uk >= ko_dt:
                    continue
            except Exception:
                pass
        active.append(item)
    return active
'''

if "def _filter_upcoming_fixtures(" not in src:
    anchor = "def _local_slate_path():"
    if anchor in src:
        src = src.replace(anchor, filter_helper + "\n\n" + anchor, 1)

# Apply filter inside _build_slate_payload
src = src.replace(
    '    return {"status": "ok", "source": source, "updated": now_lbl or UPDATED_DEFAULT, "count": len(enriched), "fixtures": enriched}',
    '    upcoming = _filter_upcoming_fixtures(enriched)\n    return {"status": "ok", "source": source, "updated": now_lbl or UPDATED_DEFAULT, "count": len(upcoming), "fixtures": upcoming}'
)

# Apply filter inside _get_active_slate so even cached/persisted items never show finished games
old_get = '''def _get_active_slate():
    tz = zoneinfo.ZoneInfo("Europe/London")
    today_tag = datetime.datetime.now(tz).strftime("%d %b %Y")
    persisted = _load_persisted_slate()
    if persisted and today_tag in str(persisted.get("updated") or ""):
        return str(persisted.get("updated") or UPDATED_DEFAULT), list(persisted.get("fixtures") or [])
    fresh = _build_slate_payload(source="live-wed-09-dec")
    _save_persisted_slate(fresh)
    return str(fresh["updated"]), list(fresh["fixtures"])'''

new_get = '''def _get_active_slate():
    tz = zoneinfo.ZoneInfo("Europe/London")
    today_tag = datetime.datetime.now(tz).strftime("%d %b %Y")
    persisted = _load_persisted_slate()
    if persisted and today_tag in str(persisted.get("updated") or ""):
        filtered = _filter_upcoming_fixtures(list(persisted.get("fixtures") or []))
        if len(filtered) != len(persisted.get("fixtures") or []):
            persisted["fixtures"] = filtered
            persisted["count"] = len(filtered)
            _save_persisted_slate(persisted)
        return str(persisted.get("updated") or UPDATED_DEFAULT), filtered
    fresh = _build_slate_payload(source="live-wed-09-dec")
    _save_persisted_slate(fresh)
    return str(fresh["updated"]), list(fresh["fixtures"])'''

if old_get in src:
    src = src.replace(old_get, new_get, 1)

# Also purge stale/finished legs from browser localStorage ACCA automatically
old_js = 'let ACCA = ld(AK, []), BETS = ld(BK, []);'
new_js = 'let ACCA = ld(AK, []).filter(l => SLATE.some(s => s.id === l.id)), BETS = ld(BK, []); sv(AK, ACCA);'
if old_js in src:
    src = src.replace(old_js, new_js, 1)

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("AUTO_PURGE_FINISHED_GAMES_OK")
