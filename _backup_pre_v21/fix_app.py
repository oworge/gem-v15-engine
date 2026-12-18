import pathlib, re

app_py = pathlib.Path("app.py")
txt = app_py.read_text(encoding="utf-8")

# 1. Remove any top-of-file v154_engine import that might precede __future__
txt = re.sub(r'^from v154_engine import generate_v154_daily_slate\r?\n', '', txt, flags=re.MULTILINE)

# 2. Remove the before_request block and old midnight_refresh block so we can attach cleanly at the bottom
txt = re.sub(r'\n@app\.before_request\ndef _ensure_today_v154_slate\(\):.*?(?=\n@app\.|\nif __name__|$)', '\n', txt, flags=re.DOTALL)
txt = re.sub(r'\n@app\.route\("/cron/midnight-refresh".*$', '\n', txt, flags=re.DOTALL)

# 3. Append self-contained V15.4 hooks safely at the bottom of app.py (before if __name__ if present)
v154_hooks = '''

@app.before_request
def _ensure_today_v154_slate():
    import datetime, os
    from flask import request
    if request.path.startswith("/cron/"):
        return
    today_tag = datetime.datetime.now().strftime("%Y_%m_%d")
    expected = os.path.join(app.root_path, "data", f"dashboard_tabs_{today_tag}.json")
    if not os.path.exists(expected):
        try:
            from v154_engine import generate_v154_daily_slate
            generate_v154_daily_slate(app.root_path)
        except Exception:
            pass

@app.route("/cron/midnight-refresh", methods=["GET", "POST"])
def midnight_refresh():
    import os
    from flask import jsonify, request
    from v154_engine import generate_v154_daily_slate

    token = os.environ.get("CRON_SECRET", "gem-v15-midnight")
    if request.args.get("key") != token and request.headers.get("X-Cron-Key") != token:
        return jsonify({"ok": False, "error": "unauthorized"}), 401

    payload = generate_v154_daily_slate(app.root_path)
    return jsonify({
        "ok": True,
        "date": payload["date"],
        "picks": len(payload["picks"]),
        "engine": payload["engine"]
    })
'''

if 'if __name__' in txt:
    txt = re.sub(r'(\nif __name__\s*==)', v154_hooks + r'\1', txt, count=1)
else:
    txt = txt.rstrip() + "\n" + v154_hooks + "\n"

app_py.write_text(txt, encoding="utf-8")
print("Repaired app.py successfully.")