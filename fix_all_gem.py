import ast

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

# 1. Fix [:2] -> [:16] in seed()
s = s.replace('ev.get("date", "")[:2].replace("T", " ")', 'ev.get("date", "")[:16].replace("T", " ")')

# 2. Remove hardcoded 2026-12-16 rewrite
s = s.replace(
    'c.execute("UPDATE live_picks SET ko_display = \'2026-12-16 \' || substr(ko_display, -5) WHERE ko_display NOT LIKE \'2026-12-16%\'")',
    'pass'
)

# 3. Stop /api/gem-feed & /api/daily-slips from blocking on seed()
s = s.replace(
    'c.commit(); c.close(); seed(); c = sqlite3.connect(DB, timeout=15.0); c.row_factory = sqlite3.Row',
    'c.commit()'
)

# 4. Relax strict gate so 63%+ standalone picks aren't silently wiped
s = s.replace(
    'if od < 1.24 or dpr < 81.0 or dev < 3.5:',
    'if od < 1.15 or pr < 63.0:'
)

# 5. Wire gem_api_daily_refresh directly to seed()
s = s.replace(
    '''        if "run_daily_pipeline" in globals():
            res = run_daily_pipeline(today)
        else:
            res = {"date": today, "note": "Hook your odds feed fetcher into run_daily_pipeline()"}''',
    '''        if "seed" in globals():
            seed()
            res = {"date": today, "status": "seeded"}
        else:
            res = {"date": today, "note": "seed() not found"}'''
)

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] app.py patched & syntax-verified")
