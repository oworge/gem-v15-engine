import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

s = re.sub(r'#===GEM_GCS_SYNC===[\s\S]*?#===GEM_GCS_SYNC_END===', '', s)

sync_hook = r'''#===GEM_GCS_SYNC===
try:
    import gcs_sync as _gem_gcs_sync
    _GCS_BOOT = _gem_gcs_sync.restore_db_from_gcs()
except Exception as _gcs_e:
    _GCS_BOOT = {"status": "error", "error": str(_gcs_e)}

@app.route("/api/cron/backup-db", methods=["GET", "POST"])
def _gem_cron_backup_db():
    import os
    from flask import request, jsonify
    expected = os.environ.get("GEM_CRON_SECRET", "gem-v15-0700-sync")
    token = request.args.get("secret") or request.headers.get("X-Cron-Secret") or ""
    if token != expected:
        return jsonify({"error": "unauthorized"}), 401
    try:
        import gcs_sync
        return jsonify(gcs_sync.backup_db_to_gcs()), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
#===GEM_GCS_SYNC_END==='''

# Insert right after app = Flask(...) so it runs on Gunicorn startup
if 'app = Flask(' in s:
    s = re.sub(r'(app\s*=\s*Flask\([^\n]+\)\n)', r'\1\n' + sync_hook + '\n', s, count=1)
else:
    s = sync_hook + "\n\n" + s

# Automatically trigger GCS backup at the end of /api/cron/refresh-all-tabs and /api/cron/seed-today
s = s.replace(
    'res = daily_refresh.rebuild_all_tabs_from_live_picks()\n        return jsonify(res), 200',
    'res = daily_refresh.rebuild_all_tabs_from_live_picks()\n        import gcs_sync\n        res["gcs_backup"] = gcs_sync.backup_db_to_gcs()\n        return jsonify(res), 200'
)
s = s.replace(
    'return jsonify({"seeded_rows": len(today_rows), "refresh": res}), 200',
    'import gcs_sync\n        bkp = gcs_sync.backup_db_to_gcs()\n        return jsonify({"seeded_rows": len(today_rows), "refresh": res, "gcs_backup": bkp}), 200'
)

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] gcs_sync wired into app.py startup & cron endpoints!")