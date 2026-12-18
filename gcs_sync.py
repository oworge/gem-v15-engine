import os, sqlite3, tempfile
from google.cloud import storage

BUCKET_NAME = os.environ.get("GEM_GCS_BUCKET", "gem-v15-engine-441209-gem-v15-state")
DB_PATH = os.environ.get("GEM_DB_PATH", "gem_v15.db")
GCS_OBJECT = os.environ.get("GEM_GCS_DB_OBJECT", "gem_v15.db")

def restore_db_from_gcs():
    """Downloads gem_v15.db from GCS on container startup if it exists."""
    if not BUCKET_NAME:
        return {"status": "skipped", "reason": "GEM_GCS_BUCKET not set"}
    try:
        client = storage.Client()
        bucket = client.bucket(BUCKET_NAME)
        blob = bucket.blob(GCS_OBJECT)
        if not blob.exists():
            return {"status": "missing", "reason": f"gs://{BUCKET_NAME}/{GCS_OBJECT} not found yet"}
        tmp_path = DB_PATH + ".download.tmp"
        blob.download_to_filename(tmp_path)
        os.replace(tmp_path, DB_PATH)
        return {"status": "restored", "bucket": BUCKET_NAME, "object": GCS_OBJECT, "bytes": os.path.getsize(DB_PATH)}
    except Exception as e:
        return {"status": "error", "error": str(e)}

def backup_db_to_gcs():
    """Takes a safe online SQLite snapshot and uploads it to GCS."""
    if not BUCKET_NAME or not os.path.exists(DB_PATH):
        return {"status": "skipped", "reason": "missing bucket or local db"}
    tmp_path = None
    try:
        fd, tmp_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        src = sqlite3.connect(DB_PATH, timeout=10.0)
        dst = sqlite3.connect(tmp_path)
        src.backup(dst)
        dst.close()
        src.close()

        client = storage.Client()
        bucket = client.bucket(BUCKET_NAME)
        blob = bucket.blob(GCS_OBJECT)
        blob.upload_from_filename(tmp_path, content_type="application/x-sqlite3")
        return {"status": "backed_up", "bucket": BUCKET_NAME, "object": GCS_OBJECT, "bytes": os.path.getsize(tmp_path)}
    except Exception as e:
        return {"status": "error", "error": str(e)}
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass