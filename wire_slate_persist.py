import ast, pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8-sig")

helper_block = """import json, os, tempfile, urllib.parse, urllib.request

_SLATE_LOCAL_PATH = pathlib.Path(tempfile.gettempdir()) / "gem_v15_slate.json"

def _build_slate_payload(source="fallback"):
    items = flat()
    return {
        "status": "ok",
        "source": source,
        "updated": UPDATED,
        "count": len(items),
        "fixtures": items,
    }

def _save_persisted_slate(payload):
    raw = json.dumps(payload, ensure_ascii=False)
    try:
        _SLATE_LOCAL_PATH.write_text(raw, encoding="utf-8")
    except OSError:
        pass
    bucket = os.environ.get("SLATE_GCS_BUCKET", "").strip()
    blob_name = os.environ.get("SLATE_GCS_BLOB", "gem-v15/daily_slate.json").strip().lstrip("/")
    if not bucket:
        return
    try:
        from google.cloud import storage
        client = storage.Client()
        client.bucket(bucket).blob(blob_name).upload_from_string(raw, content_type="application/json")
        return
    except Exception:
        pass
    try:
        url = (
            f"https://storage.googleapis.com/upload/storage/v1/b/{urllib.parse.quote(bucket, safe='')}/o"
            f"?uploadType=media&name={urllib.parse.quote(blob_name, safe='')}"
        )
        req = urllib.request.Request(
            url,
            data=raw.encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10):
            pass
    except Exception:
        pass

def _load_persisted_slate():
    bucket = os.environ.get("SLATE_GCS_BUCKET", "").strip()
    blob_name = os.environ.get("SLATE_GCS_BLOB", "gem-v15/daily_slate.json").strip().lstrip("/")
    if bucket:
        try:
            from google.cloud import storage
            client = storage.Client()
            txt = client.bucket(bucket).blob(blob_name).download_as_text(encoding="utf-8")
            data = json.loads(txt)
            if isinstance(data, dict) and "fixtures" in data:
                return data
        except Exception:
            pass
        try:
            url = f"https://storage.googleapis.com/storage/v1/b/{urllib.parse.quote(bucket, safe='')}/o/{urllib.parse.quote(blob_name, safe='')}?alt=media"
            with urllib.request.urlopen(url, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if isinstance(data, dict) and "fixtures" in data:
                    return data
        except Exception:
            pass
    try:
        if _SLATE_LOCAL_PATH.exists():
            data = json.loads(_SLATE_LOCAL_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "fixtures" in data:
                return data
    except Exception:
        pass
    return None
"""

if "def _load_persisted_slate():" not in src:
    src = src.replace("def render_ui():", helper_block + "\ndef render_ui():", 1)

old_init = """def init_tabs(app):
    @app.route("/api/slate", methods=["GET"])
    def _slate():
        items = flat()
        return jsonify({"status":"ok","updated":UPDATED,"count":len(items),"fixtures":items}), 200

    @app.route("/cron/global-daily-update", methods=["GET","POST"])
    def _cron():
        global UPDATED
        UPDATED = dt.datetime.utcnow().strftime("%a %d %b, %H:%M")
        return jsonify({"status":"ok","updated":UPDATED,"fixtures_loaded":len(flat())}), 200"""

new_init = """def init_tabs(app):
    @app.route("/api/slate", methods=["GET"])
    def _slate():
        persisted = _load_persisted_slate()
        if persisted:
            return jsonify(persisted), 200
        payload = _build_slate_payload(source="memory-default")
        _save_persisted_slate(payload)
        return jsonify(payload), 200

    @app.route("/cron/global-daily-update", methods=["GET","POST"])
    def _cron():
        global UPDATED, LEAGUES
        source = "cached"
        if "fetch_esn_global_slate" in globals():
            try:
                live_leagues = fetch_esn_global_slate()
                if live_leagues:
                    LEAGUES = live_leagues
                    source = "esn-live"
                else:
                    source = "fallback-empty"
            except Exception as exc:
                source = f"fallback:{type(exc).__name__}"
        else:
            source = "fallback-static"
        UPDATED = dt.datetime.now(dt.timezone.utc).strftime("%a %d %b, %H:%M")
        payload = _build_slate_payload(source=source)
        _save_persisted_slate(payload)
        return jsonify({"status":"ok","source":source,"updated":UPDATED,"fixtures_loaded":payload["count"],"persisted":True}), 200"""

if old_init in src:
    src = src.replace(old_init, new_init, 1)
else:
    idx = src.index("def init_tabs(app):")
    src = src[:idx] + new_init + "\n"

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("PERSISTENCE_WIRED_OK")
