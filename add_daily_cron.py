import ast
with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

cron_route = '''
@app.route("/api/daily_refresh", methods=["POST", "GET"])
def gem_api_daily_refresh():
    import os, datetime
    secret = os.environ.get("GEM_CRON_SECRET", "gem-v15-0700-sync")
    if request.headers.get("X-Gem-Cron") != secret and request.args.get("key") != secret:
        return jsonify({"error": "unauthorized"}), 401
    today = datetime.datetime.utcnow().strftime("%Y-%m-%d")
    try:
        # Call existing internal refresh/ingest pipeline if present
        if "run_daily_pipeline" in globals():
            res = run_daily_pipeline(today)
        else:
            res = {"date": today, "note": "Hook your odds feed fetcher into run_daily_pipeline()"}
        # Persist fresh SQLite state to GCS bucket immediately
        if "gcs_backup" in globals():
            gcs_backup()
        return jsonify({"status": "refreshed", "date": today, "details": res})
    except Exception as exc:
        return jsonify({"status": "error", "detail": str(exc)}), 500
'''

if "/api/daily_refresh" not in s:
    s = s.replace('if __name__ == "__main__":', cron_route + '\nif __name__ == "__main__":', 1)
    ast.parse(s)
    with open("app.py", "w", encoding="utf-8") as f:
        f.write(s)
    print("[OK] Added /api/daily_refresh endpoint to app.py")
