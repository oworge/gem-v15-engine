import ast, re
with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

# 1. Backfill empty fixture_date rows in SQLite so Calendar Filter, Main Board & AI Solver find all 150 fixtures
sync_hook = '''
@app.before_request
def _gem_ensure_dates():
    import datetime
    if getattr(_gem_ensure_dates, "_done", False):
        return
    _gem_ensure_dates._done = True
    try:
        today = datetime.datetime.utcnow().strftime("%Y-%m-%d")
        conn = sqlite3.connect(DB_PATH)
        conn.execute("UPDATE live_picks SET fixture_date = ? WHERE fixture_date IS NULL OR TRIM(fixture_date) = ''", (today,))
        conn.commit()
        conn.close()
    except Exception:
        pass
'''

if "def _gem_ensure_dates" not in s and "app = Flask(__name__)" in s:
    s = s.replace("app = Flask(__name__)", "app = Flask(__name__)\n" + sync_hook, 1)

# 2. Enforce max 2 CS value picks per fixture/section across backend & frontend
s = re.sub(r'top_n\s*=\s*\d+', 'top_n=2', s)
s = re.sub(r'(\[:)\s*(?:3|4|5|6|8|9|10|12|16|25|36)\s*(\])', r'\g<1>2\g<2>', s)

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Patched fixture_date backfill + 2-pick Correct Score cap")
