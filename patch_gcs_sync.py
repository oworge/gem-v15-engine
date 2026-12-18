import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read()

s = re.sub(r'\n?# === GEM GCS SQLITE SYNC START ===.*?# === GEM GCS SQLITE SYNC END ===\n?', '', s, flags=re.S)

gcs_block = r'''
# === GEM GCS SQLITE SYNC START ===
import shutil, tempfile

GEM_GCS_BUCKET = os.environ.get("GEM_GCS_BUCKET", "").strip()
GEM_GCS_BLOB   = os.environ.get("GEM_GCS_BLOB", "gem_v15_state.db").strip()

def gem_gcs_restore_db():
    if not GEM_GCS_BUCKET:
        return {"status": "skipped", "reason": "GEM_GCS_BUCKET not set"}
    try:
        from google.cloud import storage
        client = storage.Client()
        bucket = client.bucket(GEM_GCS_BUCKET)
        blob = bucket.blob(GEM_GCS_BLOB)
        if blob.exists():
            tmp_restore = DB + ".restore_tmp"
            blob.download_to_filename(tmp_restore)
            os.replace(tmp_restore, DB)
            return {"status": "restored", "bucket": GEM_GCS_BUCKET, "blob": GEM_GCS_BLOB}
        return {"status": "empty_remote", "bucket": GEM_GCS_BUCKET}
    except Exception as ex:
        return {"status": "error", "error": str(ex)}

def gem_gcs_backup_db():
    if not GEM_GCS_BUCKET or not os.path.exists(DB):
        return {"status": "skipped", "reason": "GEM_GCS_BUCKET not set or DB missing"}
    try:
        from google.cloud import storage
        tmp_snap = os.path.join(tempfile.gettempdir(), "gem_v15_snapshot.db")
        src_conn = sqlite3.connect(DB, timeout=15.0)
        dst_conn = sqlite3.connect(tmp_snap)
        with dst_conn:
            src_conn.backup(dst_conn)
        dst_conn.close()
        src_conn.close()

        client = storage.Client()
        bucket = client.bucket(GEM_GCS_BUCKET)
        blob = bucket.blob(GEM_GCS_BLOB)
        blob.upload_from_filename(tmp_snap)
        return {"status": "backed_up", "bucket": GEM_GCS_BUCKET, "blob": GEM_GCS_BLOB}
    except Exception as ex:
        return {"status": "error", "error": str(ex)}

# Restore persisted SQLite state automatically at worker boot if GEM_GCS_BUCKET is configured
_boot_gcs_status = gem_gcs_restore_db()

@app.route("/api/db_backup")
def api_db_backup():
    return jsonify({
        "boot_restore": _boot_gcs_status,
        "backup": gem_gcs_backup_db(),
        "bucket_configured": bool(GEM_GCS_BUCKET)
    })

@app.after_request
def gem_gcs_sync_after_settle(response):
    try:
        path = (request.path or "").rstrip("/")
        if path in ("/api/settle-daily", "/api/settle_daily", "/api/elo_sync") and response.status_code == 200:
            gem_gcs_backup_db()
    except Exception:
        pass
    return response
# === GEM GCS SQLITE SYNC END ===
'''

if 'if __name__ == "__main__":' in s:
    s = s.replace('if __name__ == "__main__":', gcs_block + '\nif __name__ == "__main__":', 1)
else:
    s = s + "\n" + gcs_block

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)

print("[OK] Wired GCS online SQLite backup/restore hook into app.py")