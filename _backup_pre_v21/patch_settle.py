import pathlib

app_py = pathlib.Path("app.py")
txt = app_py.read_text(encoding="utf-8")

settle_routes = '''
@app.route("/cron/settle-results", methods=["GET", "POST"])
def settle_results_cron():
    import os
    from flask import jsonify, request
    from v154_engine import settle_yesterday_results

    token = os.environ.get("CRON_SECRET", "gem-v15-midnight")
    if request.args.get("key") != token and request.headers.get("X-Cron-Key") != token:
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    return jsonify(settle_yesterday_results(app.root_path))

@app.route("/api/settlement-stats", methods=["GET"])
def settlement_stats():
    import json, os
    from flask import jsonify
    log_fp = os.path.join(app.root_path, "data", "settlement_log.json")
    if not os.path.exists(log_fp):
        return jsonify({"won": 0, "lost": 0, "void": 0, "hit_rate_pct": None, "brier_score": None})
    with open(log_fp, "r", encoding="utf-8") as f:
        return jsonify(json.load(f))
'''

if "/cron/settle-results" not in txt:
    txt = txt.rstrip() + "\n" + settle_routes
    app_py.write_text(txt, encoding="utf-8")
    print("Added /cron/settle-results and /api/settlement-stats to app.py")