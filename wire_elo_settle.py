import re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read()

s = re.sub(r'\n?# === GEM ELO SETTLE HOOK START ===.*?# === GEM ELO SETTLE HOOK END ===\n?', '', s, flags=re.S)

hook_code = r'''
# === GEM ELO SETTLE HOOK START ===
@app.route("/api/elo_sync")
def api_elo_sync():
    try:
        res = elo_engine.sync_settled_elo(DB)
        return jsonify(res)
    except Exception as ex:
        return jsonify({"status": "error", "error": str(ex)}), 500

@app.after_request
def gem_auto_update_elo_on_settle(response):
    try:
        path = (request.path or "").rstrip("/")
        if path in ("/api/settle-daily", "/api/settle_daily") and response.status_code == 200:
            sync_res = elo_engine.sync_settled_elo(DB)
            if "application/json" in (response.content_type or ""):
                payload = response.get_json(silent=True)
                if isinstance(payload, dict):
                    payload["elo_sync"] = sync_res
                    response.set_data(json.dumps(payload))
    except Exception:
        pass
    return response
# === GEM ELO SETTLE HOOK END ===
'''

if 'if __name__ == "__main__":' in s:
    s = s.replace('if __name__ == "__main__":', hook_code + '\nif __name__ == "__main__":', 1)
else:
    s = s + "\n" + hook_code

with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)

print("[OK] Wired gem_auto_update_elo_on_settle() into app.py")