import ast, pathlib, re

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8-sig")

safe_slate_route = '''@app.route("/api/slate", methods=["GET"])
def api_slate():
    try:
        updated_lbl, items = _get_active_slate()
        return jsonify({
            "status": "ok",
            "updated": updated_lbl,
            "count": len(items),
            "fixtures": items,
        }), 200
    except Exception as exc:
        return jsonify({
            "status": "degraded",
            "error": str(exc),
            "count": 0,
            "fixtures": [],
        }), 200
'''

pattern = re.compile(r'@app\.route\(["\']/api/slate["\'][^\n]*\)\s*\ndef\s+\w+\([^)]*\):.*?(?=\n@|\ndef |\Z)', re.S)
if pattern.search(src):
    src = pattern.sub(safe_slate_route.strip(), src, count=1)
elif "def init_tabs(app):" in src:
    src = src.replace("def init_tabs(app):\n", "def init_tabs(app):\n" + "\n".join("    " + line if line else "" for line in safe_slate_route.splitlines()) + "\n", 1)

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("API_SLATE_HARDENED_OK")
