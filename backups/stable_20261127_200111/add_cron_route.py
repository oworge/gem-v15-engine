import pathlib

app_py = pathlib.Path("app.py")
txt = app_py.read_text(encoding="utf-8")

cron_block = """

@app.route("/cron/midnight-refresh", methods=["GET", "POST"])
def midnight_refresh():
    import datetime, glob, json, os
    from flask import jsonify, request

    token = os.environ.get("CRON_SECRET", "gem-v15-midnight")
    if request.args.get("key") != token and request.headers.get("X-Cron-Key") != token:
        return jsonify({"ok": False, "error": "unauthorized"}), 401

    today_str = datetime.datetime.now().strftime("%Y-%m-%d")
    today_tag = datetime.datetime.now().strftime("%Y_%m_%d")
    data_dir = os.path.join(app.root_path, "data")
    os.makedirs(data_dir, exist_ok=True)

    # Remove prior-day dashboard_tabs_*.json files
    for fp in glob.glob(os.path.join(data_dir, "dashboard_tabs_*.json")):
        if today_tag not in os.path.basename(fp):
            try:
                os.remove(fp)
            except OSError:
                pass

    target_file = os.path.join(data_dir, f"dashboard_tabs_{today_tag}.json")
    root_file = os.path.join(app.root_path, "dashboard-data.json")

    # Run daily generator hook if present, otherwise roll date forward cleanly
    if os.path.exists(root_file):
        with open(root_file, "r", encoding="utf-8-sig") as f:
            payload = json.load(f)
    else:
        payload = {"cards": {"perfect_value": 10, "today_global_picks": 0, "four_day_matches": 855}, "picks": []}

    payload["date"] = today_str
    payload["updated_utc"] = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    payload["picks"] = [p for p in payload.get("picks", []) if p.get("date", today_str) == today_str]
    payload["cards"]["today_global_picks"] = len(payload["picks"])

    with open(target_file, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    with open(root_file, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    return jsonify({"ok": True, "date": today_str, "picks": len(payload["picks"])})
"""

if "/cron/midnight-refresh" not in txt:
    txt = txt.rstrip() + "\n" + cron_block
    app_py.write_text(txt, encoding="utf-8")
    print("Added /cron/midnight-refresh to app.py")
else:
    print("/cron/midnight-refresh already exists in app.py")