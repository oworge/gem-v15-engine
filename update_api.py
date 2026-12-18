import re
with open("app.py", "r", encoding="utf-8") as f:
    content = f.read()

new_route = '''
@app.route("/api/dashboard-data")
def dashboard_data():
    """Global leagues + all markets dashboard data"""
    import json
    from pathlib import Path
    data_file = Path("dashboard_global.json")
    fallback = Path("all_markets_value.json")
    if data_file.exists():
        with open(data_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            picks = data.get("picks", [])
    elif fallback.exists():
        with open(fallback, "r", encoding="utf-8") as f:
            raw = json.load(f)
            picks = raw.get("value_picks", raw if isinstance(raw, list) else [])
    else:
        picks = []
    return jsonify({"picks": picks})
'''

if "/api/dashboard-data" in content:
    content = re.sub(r'@app\.route\("/api/dashboard-data"\)[^@]+?(?=@app\.route|$)', new_route, content, flags=re.DOTALL)
else:
    if "def home():" in content:
        content = content.replace('def home():', new_route + '\n\ndef home():')
    else:
        content += '\n' + new_route

with open("app.py", "w", encoding="utf-8") as f:
    f.write(content)

print("✅ API route updated — reads dashboard_global.json now!")
