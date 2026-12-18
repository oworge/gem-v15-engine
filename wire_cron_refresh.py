import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

s = re.sub(r'#===GEM_CRON_REFRESH===[\s\S]*?#===GEM_CRON_REFRESH_END===', '', s)

cron_block = r'''#===GEM_CRON_REFRESH===
@app.route("/api/cron/refresh-all-tabs", methods=["GET", "POST"])
def _gem_cron_refresh_all_tabs():
    import os
    from flask import request, jsonify
    expected = os.environ.get("GEM_CRON_SECRET", "gem-v15-0700-sync")
    token = request.args.get("secret") or request.headers.get("X-Cron-Secret") or ""
    if token != expected:
        return jsonify({"error": "unauthorized"}), 401
    try:
        import daily_refresh
        res = daily_refresh.rebuild_all_tabs_from_live_picks()
        return jsonify(res), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
#===GEM_CRON_REFRESH_END==='''

s = s.replace('if __name__ == "__main__":', cron_block + '\n\nif __name__ == "__main__":', 1) if 'if __name__ == "__main__":' in s else s + "\n\n" + cron_block
ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] /api/cron/refresh-all-tabs wired into app.py")