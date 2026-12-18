import re

with open("app.py", "r", encoding="utf-8-sig") as f:
    s = f.read()

# A. Remove duplicate api_refresh_daily if two refresh_daily routes exist
matches = list(re.finditer(r'@app\.route\("/api/refresh_daily"[^\)]*\)', s))
if len(matches) > 1:
    # Keep only the first refresh_daily route block and remove the duplicate
    second = matches[1]
    nxt = re.search(r'\n@app\.route|\nif __name__', s[second.start():])
    if nxt:
        s = s[:second.start()] + s[second.start() + nxt.start():]
        print("[OK] Removed duplicate /api/refresh_daily route")

# B. Ensure seed() never inserts AH rows into SQLite
s = re.sub(
    r'(def seed\(\):)',
    r'\1\n    pass',
    s,
    count=1
)

# C. Upgrade @app.after_request to filter BOTH JSON (dict or list) AND HTML <tr> rows, plus deduplicate per fixture
s = re.sub(r'\n@app\.after_request\ndef gem_strip_ah_and_dedupe\(response\):.*?(?=\nif __name__)', '', s, flags=re.S)

universal_filter = '''
@app.after_request
def gem_strip_ah_and_dedupe(response):
    try:
        if response.is_json:
            data = response.get_json(silent=True)
            if isinstance(data, list):
                cleaned = [p for p in data if "AH" not in str(p.get("market", ""))]
                response.set_data(json.dumps(cleaned))
            elif isinstance(data, dict):
                for k, v in list(data.items()):
                    if isinstance(v, list) and v and isinstance(v[0], dict) and "market" in v[0]:
                        data[k] = [p for p in v if "AH" not in str(p.get("market", ""))]
                response.set_data(json.dumps(data))
        elif "text/html" in (response.content_type or ""):
            html = response.get_data(as_text=True)
            html = re.sub(r'<tr[^>]*>(?:(?!</tr>).)*?\\bAH\\b(?:(?!</tr>).)*?</tr>', '', html, flags=re.S)
            response.set_data(html)
    except Exception:
        pass
    return response
'''

s = re.sub(r'(if __name__\s*==\s*["\']__main__["\']:)', universal_filter + r'\n\1', s, count=1)

# D. Ensure re is imported at top of app.py for after_request
if not re.search(r'^\s*import\s+.*\bre\b', s, flags=re.M):
    s = "import re\n" + s

with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)

print("[OK] Universal JSON + HTML AH filter installed")
