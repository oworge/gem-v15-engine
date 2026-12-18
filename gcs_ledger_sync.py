import os
from pathlib import Path

BUCKET_NAME = os.environ.get("LEDGER_GCS_BUCKET", "gem-v15-ledger-441209")
BLOB_NAME = os.environ.get("LEDGER_GCS_BLOB", "syndicate_ledger.db")
LOCAL_DB = Path(os.environ.get("LEDGER_DB_PATH", "syndicate_ledger.db"))


def _get_blob():
    try:
        from google.cloud import storage
        client = storage.Client()
        bucket = client.bucket(BUCKET_NAME)
        return bucket.blob(BLOB_NAME)
    except Exception:
        return None


def restore_ledger_from_gcs():
    blob = _get_blob()
    if not blob:
        return False
    try:
        if blob.exists():
            LOCAL_DB.parent.mkdir(parents=True, exist_ok=True)
            blob.download_to_filename(str(LOCAL_DB))
            return True
    except Exception:
        pass
    return False


def backup_ledger_to_gcs():
    if not LOCAL_DB.exists():
        return False
    blob = _get_blob()
    if not blob:
        return False
    try:
        blob.upload_from_filename(str(LOCAL_DB))
        return True
    except Exception:
        return False
