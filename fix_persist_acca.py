import ast, pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8-sig")

persist_helpers = """import json, os, tempfile, urllib.parse, urllib.request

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

if "def _build_slate_payload(" not in src:
    anchor = "def _get_active_slate():" if "def _get_active_slate():" in src else "def init_tabs(app):"
    src = src.replace(anchor, persist_helpers + "\n" + anchor, 1)

acca_fn = """def build_acca_tab():
    q, dq = chr(39), chr(34)
    updated_lbl, _ = _get_active_slate()
    hdr = (
        "<div class=" + dq + "g8-s" + dq + " style=" + dq + "margin-bottom:8px" + dq + ">Odds updated " + str(updated_lbl) + "</div>"
        "<div class=" + dq + "g8-c" + dq + ">"
        "<div class=" + dq + "g8-f" + dq + ">Accumulator</div>"
        "<div id=" + dq + "g8-ab" + dq + " class=" + dq + "g8-s" + dq + " style=" + dq + "margin-top:6px" + dq + ">"
        "Nothing here yet. Tap " + dq + "Add to acca" + dq + " next to a match, on any page. Then come back and tick two or more to make an accumulator."
        "</div></div>"
    )
    js = (
        "<script>"
        "function g8RenderAcca(){"
        "var b=document.getElementById(" + q + "g8-ab" + q + ");"
        "var c=document.getElementById(" + q + "ac-n" + q + ");"
        "if(!b)return;"
        "if(!A||!A.length){b.innerHTML=" + q + "Nothing here yet. Tap Add to acca next to a match, on any page. Then come back and tick two or more to make an accumulator." + q + ";if(c)c.textContent=" + q + "0" + q + ";return;}"
        "if(c)c.textContent=String(A.length);"
        "var rows=A.map(function(x,i){var chk=x.on!==false?" + q + " checked" + q + ":" + q + q + ";return " + q + "<div class=g8-r>" + q + "+x.m+" + q + " (" + q + "+x.p+" + q + ") @ " + q + "+Number(x.o).toFixed(2)+" + q + "<input type=checkbox" + q + "+chk+" + q + " onchange=g8ToggleLeg(" + q + "+i+" + q + ",this.checked)></div>" + q + ";}).join(" + q + q + ");"
        "var pk=A.filter(function(x){return x.on!==false;});"
        "var od=pk.reduce(function(a,x){return a*Number(x.o);},1);"
        "var sm=pk.length>=2?" + q + "<div class=g8-bx>Combined (" + q + "+pk.length+" + q + " ticked): @" + q + "+od.toFixed(2)+" + q + "</div>" + q + ":" + q + "<div class=g8-s>Tick two or more to make an accumulator.</div>" + q + ";"
        "b.innerHTML=rows+sm;"
        "}"
        "function g8ToggleLeg(i,v){if(A[i]){A[i].on=v;g8RenderAcca();}}"
        "window.g8Add=function(m,p,o){A.push({m:m,p:p,o:Number(o),on:true});g8RenderAcca();};"
        "</script>"
    )
    return hdr + js
"""

if "def build_acca_tab():" in src and "def render_ui():" in src:
    a_start = src.index("def build_acca_tab():")
    a_end = src.index("def render_ui():")
    src = src[:a_start] + acca_fn + "\n" + src[a_end:]

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("FIXED_PERSIST_AND_ACCA_OK")
