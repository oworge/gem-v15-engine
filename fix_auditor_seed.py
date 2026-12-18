with open("app.py", "r", encoding="utf-8") as f:
    s = f.read()

s = s.replace(
    'c = sqlite3.connect(DB, timeout=15.0)',
    'try:\n        seed()\n    except Exception:\n        pass\n    c = sqlite3.connect(DB, timeout=15.0)',
    1
)
s = s.replace(
    'r.get("date") or r.get("match_date") or r.get("commence_time")',
    'r.get("fixture_date") or r.get("ko_display") or r.get("date") or r.get("match_date")'
)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Wired seed() + fixture_date into All-Tabs Auditor")
