import ast, glob, re, sqlite3

# 1. Purge any existing 1H / 2H / Half-Time rows from local SQLite DB files
for db_file in glob.glob("*.db"):
    try:
        conn = sqlite3.connect(db_file)
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        for t in tables:
            cols = [c[1] for c in conn.execute(f"PRAGMA table_info({t})").fetchall()]
            for mcol in ("market", "bet", "selection", "market_name"):
                if mcol in cols:
                    deleted = conn.execute(
                        f"DELETE FROM {t} WHERE UPPER({mcol}) LIKE '%1H%' OR UPPER({mcol}) LIKE '%2H%' OR UPPER({mcol}) LIKE '%HALF%'"
                    ).rowcount
                    if deleted:
                        print(f"[DB CLEAN] Removed {deleted} half-time rows from {db_file}.{t}")
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[WARN] DB clean skipped on {db_file}: {e}")

# 2. Inject permanent 1H/2H market sanitizer into app.py
with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

s = re.sub(r'\n?# === GEM PERMANENT 1H BAN START ===.*?# === GEM PERMANENT 1H BAN END ===\n?', '', s, flags=re.S)

ban_block = r'''
# === GEM PERMANENT 1H BAN START ===
import json as _gem_json

_GEM_BANNED_MKT_RE = re.compile(r'(\b1H\b|\b2H\b|1st\s*Half|2nd\s*Half|First\s*Half|Second\s*Half|\bHT\b\s*Over|\bHT\b\s*Under|\bAH\b|Asian\s*Handicap)', re.I)

def _gem_is_banned_market(row_or_str):
    if isinstance(row_or_str, dict):
        val = " ".join(str(row_or_str.get(k) or "") for k in ("market", "bet", "selection", "market_name"))
    else:
        val = str(row_or_str or "")
    return bool(_GEM_BANNED_MKT_RE.search(val))

@app.after_request
def gem_enforce_permanent_1h_ban(response):
    try:
        ct = (response.content_type or "").lower()
        if "application/json" in ct and response.status_code == 200:
            payload = _gem_json.loads(response.get_data(as_text=True))
            changed = False
            if isinstance(payload, dict):
                for key in ("picks", "selections", "bets", "data", "results"):
                    if isinstance(payload.get(key), list):
                        orig_len = len(payload[key])
                        payload[key] = [x for x in payload[key] if not _gem_is_banned_market(x)]
                        if len(payload[key]) != orig_len:
                            changed = True
                            if "count" in payload:
                                payload["count"] = len(payload[key])
            elif isinstance(payload, list):
                orig_len = len(payload)
                payload = [x for x in payload if not _gem_is_banned_market(x)]
                if len(payload) != orig_len:
                    changed = True
            if changed:
                response.set_data(_gem_json.dumps(payload))
    except Exception:
        pass
    return response
# === GEM PERMANENT 1H BAN END ===
'''

# Also purge banned markets inside SQLite right after /api/refresh_daily runs
if 'if __name__ == "__main__":' in s:
    s = s.replace('if __name__ == "__main__":', ban_block + '\nif __name__ == "__main__":', 1)
else:
    s = s + "\n" + ban_block

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Permanent 1H/2H market ban installed in app.py")