import pathlib

fp = pathlib.Path("v154_engine.py")
txt = fp.read_text(encoding="utf-8")

gcs_helpers = '''
def _gcs_sync(local_path, blob_name, upload=True):
    try:
        from google.cloud import storage
        bucket_name = os.environ.get("GCS_STATE_BUCKET", "gem-v15-state-165011471979")
        client = storage.Client()
        blob = client.bucket(bucket_name).blob(blob_name)
        if upload and os.path.exists(local_path):
            blob.upload_from_filename(local_path)
        elif not upload and blob.exists():
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            blob.download_to_filename(local_path)
    except Exception:
        pass
'''

if "_gcs_sync" not in txt:
    txt = txt.replace("def _load_calibration(data_dir):", gcs_helpers + "\ndef _load_calibration(data_dir):")
    txt = txt.replace(
        '    log_fp = os.path.join(data_dir, "settlement_log.json")\n    if not os.path.exists(log_fp):',
        '    log_fp = os.path.join(data_dir, "settlement_log.json")\n    _gcs_sync(log_fp, "settlement_log.json", upload=False)\n    if not os.path.exists(log_fp):'
    )
    txt = txt.replace(
        '    return payload',
        '    _gcs_sync(os.path.join(data_dir, f"archive_{today_tag}.json"), f"archive_{today_tag}.json", upload=True)\n    return payload'
    )
    txt = txt.replace(
        '    arch_fp = os.path.join(data_dir, f"archive_{y_tag}.json")\n    if not os.path.exists(arch_fp):',
        '    arch_fp = os.path.join(data_dir, f"archive_{y_tag}.json")\n    _gcs_sync(arch_fp, f"archive_{y_tag}.json", upload=False)\n    _gcs_sync(os.path.join(data_dir, "settlement_log.json"), "settlement_log.json", upload=False)\n    if not os.path.exists(arch_fp):'
    )
    txt = txt.replace(
        '        with open(log_fp, "w", encoding="utf-8") as f:\n            json.dump(log, f, indent=2)',
        '        with open(log_fp, "w", encoding="utf-8") as f:\n            json.dump(log, f, indent=2)\n        _gcs_sync(log_fp, "settlement_log.json", upload=True)'
    )
    fp.write_text(txt, encoding="utf-8")
    print("Wired GCS persistence into v154_engine.py")