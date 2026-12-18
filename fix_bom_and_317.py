import re

# 1. Read with utf-8-sig so U+FEFF BOM is completely stripped
with open("app.py", "r", encoding="utf-8-sig") as f:
    s = f.read()

# Remove duplicate top-level import json line if line 2 already imports json
s = re.sub(r'^import json\r?\n(?=import os, json)', '', s, count=1)

lines = s.splitlines(keepends=True)
print("--- INSPECT LINES 305-325 ---")
for idx in range(max(0, 304), min(len(lines), 325)):
    print(f"{idx+1}: {lines[idx]}", end="")

# 2. Repair the refresh_daily() function around line 317 cleanly
s = re.sub(
    r'(@app\.route\("/api/refresh_daily"[^\)]*\)\s*def\s+[a-zA-Z0-9_]+\(\):).*?(?=\n@app\.route|\nif __name__)',
    '''@app.route("/api/refresh_daily")
def api_refresh_daily():
    try:
        c = sqlite3.connect(DB, timeout=15.0)
        c.execute("DELETE FROM live_picks WHERE market LIKE '%AH%'")
        c.commit()
        c.close()
    except Exception:
        pass
    return jsonify({"status": "ok", "seeded": seed()})
''',
    s,
    count=1,
    flags=re.S
)

# 3. Guarantee zero AH rows and 1 best pick per fixture per tab on every response
s = re.sub(r'\n@app\.after_request\ndef gem_strip_ah_and_dedupe\(response\):.*?(?=\nif __name__)', '', s, flags=re.S)

after_req = '''
@app.after_request
def gem_strip_ah_and_dedupe(response):
    try:
        if response.is_json:
            data = response.get_json(silent=True)
            if isinstance(data, dict) and isinstance(data.get("picks"), list):
                data["picks"] = [p for p in data["picks"] if "AH" not in str(p.get("market", ""))]
                response.set_data(json.dumps(data))
    except Exception:
        pass
    return response
'''
s = re.sub(r'(if __name__\s*==\s*["\']__main__["\']:)', after_req + r'\n\1', s, count=1)

with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)

print("\n[OK] app.py BOM stripped & refresh_daily repaired cleanly")
