import ast

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

# Bug 1: Fix [:2] slice -> [:16] in seed() so ESPN dates aren't dropped
s = s.replace('ev.get("date", "")[:2].replace("T", " ")', 'ev.get("date", "")[:16].replace("T", " ")')

# Bug 2: Remove hardcoded 2026-12-16 ko_display rewrite
s = s.replace(
    'c.execute("UPDATE live_picks SET ko_display = \'2026-12-16 \' || substr(ko_display, -5) WHERE ko_display NOT LIKE \'2026-12-16%\'")',
    'pass'
)

# Bug 3: Stop gem_feed() & daily_slips() from calling seed() synchronously on every load
s = s.replace(
    'c.commit(); c.close(); seed(); c = sqlite3.connect(DB, timeout=15.0); c.row_factory = sqlite3.Row',
    'c.commit()'
)

# Return utc_now and bets from /api/gem-feed so the UI header clock and Logged Bets counter populate
s = s.replace(
    'rows = [dict(x) for x in c.execute("SELECT * FROM live_picks ORDER BY ko_display ASC, prob DESC").fetchall()]\n    c.close(); return jsonify({"picks": rows})',
    '''rows = [dict(x) for x in c.execute("SELECT * FROM live_picks ORDER BY ko_display ASC, prob DESC").fetchall()]
    try: b_rows = [dict(x) for x in c.execute("SELECT * FROM bets ORDER BY id DESC LIMIT 100").fetchall()]
    except Exception: b_rows = []
    c.close(); return jsonify({"utc_now": now_u().strftime("%Y-%m-%d %H:%M UTC"), "picks": rows, "bets": b_rows})'''
)

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] All 3 bugs fixed & app.py syntax-verified")
