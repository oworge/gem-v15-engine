import re

with open("app.py", "r", encoding="utf-8-sig") as f:
    s = f.read()

s = re.sub(r'\n?# === GEM ELO ENGINE START ===.*?# === GEM ELO ENGINE END ===\n?', '', s, flags=re.S)

elo_hook = r'''
# === GEM ELO ENGINE START ===
import elo_engine

@app.route("/api/elo_ratings")
def api_elo_ratings():
    elo_engine.ensure_elo_table(DB)
    c = sqlite3.connect(DB, timeout=15.0)
    c.row_factory = sqlite3.Row
    rows = [dict(r) for r in c.execute("SELECT team_name, elo, matches, updated_at FROM team_elo ORDER BY elo DESC LIMIT 200").fetchall()]
    c.close()
    return jsonify({"status": "ok", "count": len(rows), "ratings": rows})
# === GEM ELO ENGINE END ===
'''

if 'if __name__ == "__main__":' in s:
    s = s.replace('if __name__ == "__main__":', elo_hook + '\nif __name__ == "__main__":', 1)
else:
    s = s + "\n" + elo_hook

with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)

print("[OK] Wired elo_engine.py and /api/elo_ratings into app.py")