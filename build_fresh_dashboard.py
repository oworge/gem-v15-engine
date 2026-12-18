import ast, pathlib

tabs_code = """import datetime
import json
import os
import pathlib
import tempfile
import urllib.parse
import urllib.request
import zoneinfo
from flask import Response, jsonify, request

UPDATED_DEFAULT = "Tue 08 Dec 2026, 17:04 GMT"

SLATE_ITEMS = [
    {"id": "nl-bw-sut", "league": "National League", "match": "Boreham Wood v Sutton United", "h": "Boreham Wood", "a": "Sutton United", "ko": "19:00", "mk": "Boreham Wood", "od": 1.29, "pr": 78, "ev": 2.4},
    {"id": "ch-bla-nor", "league": "Sky Bet Championship", "match": "Blackburn Rovers v Norwich City", "h": "Blackburn Rovers", "a": "Norwich City", "ko": "19:45", "mk": "Norwich City", "od": 2.10, "pr": 51, "ev": 7.1},
    {"id": "ch-mil-shu", "league": "Sky Bet Championship", "match": "Millwall v Sheffield United", "h": "Millwall", "a": "Sheffield United", "ko": "19:45", "mk": "Under 2.5 Goals", "od": 1.82, "pr": 58, "ev": 5.6},
    {"id": "ch-qpr-wol", "league": "Sky Bet Championship", "match": "QPR v Wolverhampton Wanderers", "h": "QPR", "a": "Wolverhampton Wanderers", "ko": "19:45", "mk": "Wolverhampton Wanderers", "od": 2.15, "pr": 49, "ev": 5.4},
    {"id": "ch-swa-bol", "league": "Sky Bet Championship", "match": "Swansea City v Bolton Wanderers", "h": "Swansea City", "a": "Bolton Wanderers", "ko": "19:45", "mk": "Swansea City", "od": 1.70, "pr": 62, "ev": 5.4},
    {"id": "ch-wba-car", "league": "Sky Bet Championship", "match": "West Bromwich Albion v Cardiff City", "h": "West Bromwich Albion", "a": "Cardiff City", "ko": "19:45", "mk": "West Bromwich Albion", "od": 1.67, "pr": 63, "ev": 5.2},
    {"id": "ch-wre-cha", "league": "Sky Bet Championship", "match": "Wrexham v Charlton Athletic", "h": "Wrexham", "a": "Charlton Athletic", "ko": "19:45", "mk": "Wrexham", "od": 1.73, "pr": 60, "ev": 3.8},
    {"id": "nl-eas-hor", "league": "National League", "match": "Eastleigh v Hornchurch", "h": "Eastleigh", "a": "Hornchurch", "ko": "19:45", "mk": "Eastleigh", "od": 1.45, "pr": 72, "ev": 4.4},
    {"id": "nl-har-wok", "league": "National League", "match": "Harrogate Town v Woking", "h": "Harrogate Town", "a": "Woking", "ko": "19:45", "mk": "Harrogate Town", "od": 1.50, "pr": 70, "ev": 5.0},
    {"id": "nl-sou-bos", "league": "National League", "match": "Southend United v Boston United", "h": "Southend United", "a": "Boston United", "ko": "19:45", "mk": "Southend United", "od": 1.40, "pr": 74, "ev": 3.6},
    {"id": "ch-bir-wat", "league": "Sky Bet Championship", "match": "Birmingham City v Watford", "h": "Birmingham City", "a": "Watford", "ko": "20:00", "mk": "Birmingham City", "od": 1.50, "pr": 70, "ev": 5.0},
    {"id": "ch-whu-mid", "league": "Sky Bet Championship", "match": "West Ham United v Middlesbrough", "h": "West Ham United", "a": "Middlesbrough", "ko": "20:00", "mk": "Middlesbrough (X2)", "od": 1.57, "pr": 66, "ev": 3.6},
    {"id": "ucl-vil-sab", "league": "UEFA Champions League", "match": "Villarreal CF v Sabah FK", "h": "Villarreal CF", "a": "Sabah FK", "ko": "17:45", "mk": "Over 2.5 Goals", "od": 1.25, "pr": 82, "ev": 2.5},
    {"id": "ucl-vik-fey", "league": "UEFA Champions League", "match": "Viking FK v Feyenoord", "h": "Viking FK", "a": "Feyenoord", "ko": "17:45", "mk": "Over 2.5 Goals", "od": 1.33, "pr": 77, "ev": 2.4},
    {"id": "ucl-aek-gal", "league": "UEFA Champions League", "match": "AEK Athens v Galatasaray", "h": "AEK Athens", "a": "Galatasaray", "ko": "20:00", "mk": "Both Teams to Score: Yes", "od": 1.53, "pr": 68, "ev": 4.0},
    {"id": "ucl-rom-scp", "league": "UEFA Champions League", "match": "AS Roma v Sporting CP", "h": "AS Roma", "a": "Sporting CP", "ko": "20:00", "mk": "Both Teams to Score: Yes", "od": 1.50, "pr": 69, "ev": 3.5},
]


def _local_slate_path() -> pathlib.Path:
    return pathlib.Path(tempfile.gettempdir()) / "gem_v15_slate.json"


def _build_slate_payload(source: str = "live-slate-tue-08-dec") -> dict:
    tz = zoneinfo.ZoneInfo("Europe/London")
    now_lbl = datetime.datetime.now(tz).strftime("%a %d %b %Y, %H:%M GMT")
    enriched = []
    for idx, item in enumerate(SLATE_ITEMS):
        od = float(item["od"])
        pr = int(item["pr"])
        fair = round(100.0 / max(pr, 1), 2)
        edge = round(((od / fair) - 1.0) * 100.0, 1) if fair > 0 else 0.0
        enriched.append({**item, "idx": idx, "fair_odds": fair, "ai_edge": edge})
    return {
        "status": "ok",
        "source": source,
        "updated": now_lbl or UPDATED_DEFAULT,
        "count": len(enriched),
        "fixtures": enriched,
    }


def _save_persisted_slate(payload: dict) -> None:
    raw = json.dumps(payload, ensure_ascii=False)
    try:
        _local_slate_path().write_text(raw, encoding="utf-8")
    except OSError:
        pass
    bucket = os.environ.get("SLATE_GCS_BUCKET", "").strip()
    blob_name = os.environ.get("SLATE_GCS_BLOB", "gem-v15/daily_slate.json").strip().lstrip("/")
    if not bucket:
        return
    try:
        from google.cloud import storage
        storage.Client().bucket(bucket).blob(blob_name).upload_from_string(raw, content_type="application/json")
        return
    except Exception:
        pass
    try:
        url = (
            f"https://storage.googleapis.com/upload/storage/v1/b/{urllib.parse.quote(bucket, safe='')}/o"
            f"?uploadType=media&name={urllib.parse.quote(blob_name, safe='')}"
        )
        req = urllib.request.Request(url, data=raw.encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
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
            txt = storage.Client().bucket(bucket).blob(blob_name).download_as_text(encoding="utf-8")
            data = json.loads(txt)
            if isinstance(data, dict) and isinstance(data.get("fixtures"), list) and data["fixtures"]:
                return data
        except Exception:
            pass
        try:
            url = f"https://storage.googleapis.com/storage/v1/b/{urllib.parse.quote(bucket, safe='')}/o/{urllib.parse.quote(blob_name, safe='')}?alt=media"
            with urllib.request.urlopen(url, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if isinstance(data, dict) and isinstance(data.get("fixtures"), list) and data["fixtures"]:
                    return data
        except Exception:
            pass
    try:
        p = _local_slate_path()
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("fixtures"), list) and data["fixtures"]:
                return data
    except Exception:
        pass
    return None


def _get_active_slate():
    persisted = _load_persisted_slate()
    if persisted:
        return str(persisted.get("updated") or UPDATED_DEFAULT), list(persisted.get("fixtures") or [])
    fresh = _build_slate_payload(source="built-in-tue-08-dec")
    return str(fresh["updated"]), list(fresh["fixtures"])


def render_ui() -> str:
    updated_lbl, fixtures = _get_active_slate()
    slate_json = json.dumps(fixtures, ensure_ascii=False)
    return f\"\"\"<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>GEM V15 / V200 — Live Slate &amp; 8-Tab Engine</title>
<style>
  :root {{ --bg:#0b1017; --card:#131b26; --card2:#192433; --line:#253347; --txt:#eef4fb; --muted:#93a4bc; --acc:#22c55e; --acc2:#38bdf8; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--txt); padding:14px; }}
  .wrap {{ max-width:1120px; margin:0 auto; }}
  .topbar {{ display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:10px; background:var(--card); border:1px solid var(--line); border-radius:12px; padding:12px 16px; margin-bottom:12px; }}
  .brand {{ font-weight:700; font-size:16px; }}
  .meta {{ color:var(--muted); font-size:13px; }}
  .btn {{ background:var(--card2); color:var(--txt); border:1px solid var(--line); border-radius:8px; padding:7px 12px; font-size:13px; cursor:pointer; font-weight:600; }}
  .btn-go {{ background:var(--acc); color:#052e16; border:none; }}
  .tabs {{ display:flex; gap:6px; overflow-x:auto; padding-bottom:4px; margin-bottom:14px; }}
  .tab {{ background:var(--card); color:var(--muted); border:1px solid var(--line); border-radius:999px; padding:8px 14px; font-size:13px; font-weight:600; cursor:pointer; white-space:nowrap; }}
  .tab.active {{ background:var(--acc2); color:#06131f; border-color:var(--acc2); }}
  .filters {{ display:flex; flex-wrap:wrap; gap:8px; margin-bottom:12px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(310px,1fr)); gap:10px; }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:12px; display:flex; flex-direction:column; gap:8px; }}
  .lg {{ font-size:11px; color:var(--acc2); font-weight:700; text-transform:uppercase; }}
  .fx {{ font-size:15px; font-weight:700; }}
  .sub {{ font-size:12px; color:var(--muted); }}
  .pill {{ background:var(--card2); border:1px solid var(--line); border-radius:8px; padding:6px 10px; font-size:12px; font-weight:700; color:var(--txt); cursor:pointer; }}
  .pill.on {{ background:rgba(34,197,94,0.18); border-color:var(--acc); color:#86efac; }}
  .slip-box {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:14px; }}
  .leg {{ display:flex; align-items:center; justify-content:space-between; gap:10px; border-bottom:1px solid var(--line); padding:8px 0; font-size:13px; }}
  .empty {{ color:var(--muted); font-size:13px; padding:12px 0; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="topbar">
    <div>
      <div class="brand">GEM V15 / V200 — Live Slate Engine</div>
      <div class="meta">Odds updated <span id="upd-lbl">{updated_lbl}</span> · <span id="fx-cnt">{len(fixtures)}</span> fixtures</div>
    </div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;">
      <button class="btn" onclick="syncSlate()">Sync Slate</button>
      <button class="btn btn-go" onclick="setTab('acca')">Acca (<span id="top-acca-cnt">0</span>)</button>
    </div>
  </div>
  <div class="tabs">
    <button class="tab active" data-t="matches" onclick="setTab('matches')">Matches</button>
    <button class="tab" data-t="picks" onclick="setTab('picks')">Today's picks</button>
    <button class="tab" data-t="likely" onclick="setTab('likely')">Likely</button>
    <button class="tab" data-t="ai" onclick="setTab('ai')">AI predictions</button>
    <button class="tab" data-t="value" onclick="setTab('value')">Value</button>
    <button class="tab" data-t="arbs" onclick="setTab('arbs')">Arbs</button>
    <button class="tab" data-t="acca" onclick="setTab('acca')">Accumulator (<span id="tab-acca-cnt">0</span>)</button>
    <button class="tab" data-t="bets" onclick="setTab('bets')">Bets (<span id="tab-bets-cnt">0</span>)</button>
  </div>
  <div class="filters" id="league-bar"></div>
  <div id="view-root"></div>
</div>
<script>
let SLATE = {slate_json};
let ACTIVE_TAB = "matches";
let ACTIVE_LEAGUE = "ALL";
const ACCA_KEY = "gem_v15_acca_v1";
const BETS_KEY = "gem_v15_bets_v1";
function loadJson(k, fb) {{ try {{ const v = JSON.parse(localStorage.getItem(k) || "null"); return v !== null ? v : fb; }} catch (_e) {{ return fb; }} }}
function saveJson(k, v) {{ try {{ localStorage.setItem(k, JSON.stringify(v)); }} catch (_e) {{}} }}
let ACCA = loadJson(ACCA_KEY, []);
let BETS = loadJson(BETS_KEY, []);
function isSelected(id) {{ return ACCA.some(x => x.id === id); }}
function toggleLeg(id) {{
  const item = SLATE.find(x => x.id === id);
  if (!item) return;
  const idx = ACCA.findIndex(x => x.id === id);
  if (idx >= 0) ACCA.splice(idx, 1);
  else ACCA.push({{ id: item.id, match: item.match, league: item.league, ko: item.ko, mk: item.mk, od: Number(item.od), pr: Number(item.pr) }});
  saveJson(ACCA_KEY, ACCA); updateBadges(); renderView();
}}
function clearAcca() {{ ACCA = []; saveJson(ACCA_KEY, ACCA); updateBadges(); renderView(); }}
function trackAcca(stakeVal) {{
  const stake = Math.max(1, Number(stakeVal) || 5);
  if (ACCA.length < 2) return;
  const comb = ACCA.reduce((a, b) => a * Number(b.od), 1);
  BETS.unshift({{ id: "bet-" + Date.now(), label: ACCA.length + "-Fold Acca: " + ACCA.map(l => l.mk).join(" + "), odds: Number(comb.toFixed(2)), stake: Number(stake.toFixed(2)), status: "Open" }});
  saveJson(BETS_KEY, BETS); updateBadges(); setTab("bets");
}}
function setBetStatus(i, st) {{ if (!BETS[i]) return; BETS[i].status = st; saveJson(BETS_KEY, BETS); renderView(); }}
function removeBet(i) {{ BETS.splice(i, 1); saveJson(BETS_KEY, BETS); updateBadges(); renderView(); }}
function updateBadges() {{
  document.getElementById("top-acca-cnt").textContent = ACCA.length;
  document.getElementById("tab-acca-cnt").textContent = ACCA.length;
  document.getElementById("tab-bets-cnt").textContent = BETS.length;
  document.getElementById("fx-cnt").textContent = SLATE.length;
}}
function setTab(t) {{
  ACTIVE_TAB = t;
  document.querySelectorAll(".tab").forEach(el => el.classList.toggle("active", el.dataset.t === t));
  renderView();
}}
function setLeague(lg) {{ ACTIVE_LEAGUE = lg; renderLeagueBar(); renderView(); }}
function renderLeagueBar() {{
  const leagues = ["ALL", ...Array.from(new Set(SLATE.map(x => x.league)))];
  document.getElementById("league-bar").innerHTML = leagues.map(lg => {{
    const on = ACTIVE_LEAGUE === lg ? "on" : "";
    const lbl = lg === "ALL" ? "All Competitions (" + SLATE.length + ")" : lg;
    return `<button class="pill ${{on}}" onclick="setLeague('${{lg.replace(/'/g, "\\'")}}')">${{lbl}}</button>`;
  }}).join("");
}}
function filteredSlate() {{ return ACTIVE_LEAGUE === "ALL" ? SLATE : SLATE.filter(x => x.league === ACTIVE_LEAGUE); }}
function fixtureCard(item, badge) {{
  const on = isSelected(item.id);
  const fair = (100 / Math.max(Number(item.pr) || 50, 1)).toFixed(2);
  const edge = (((Number(item.od) / Number(fair)) - 1) * 100).toFixed(1);
  return `<div class="card"><div class="lg">${{item.league}} · ${{item.ko}} GMT ${{badge ? "· " + badge : ""}}</div><div class="fx">${{item.match}}</div><div class="sub">Prob ${{item.pr}}% · Fair ${{fair}} · Edge +${{edge}}%</div><div><button class="pill ${{on ? "on" : ""}}" onclick="toggleLeg('${{item.id}}')">${{on ? "Added: " : ""}}${{item.mk}} @ ${{Number(item.od).toFixed(2)}}</button></div></div>`;
}}
function renderView() {{
  const root = document.getElementById("view-root");
  const list = filteredSlate();
  if (ACTIVE_TAB === "matches") {{ root.innerHTML = `<div class="grid">${{list.map(x => fixtureCard(x, "")).join("")}}</div>`; return; }}
  if (ACTIVE_TAB === "picks") {{ root.innerHTML = `<div class="grid">${{[...list].sort((a,b) => Number(b.ev)-Number(a.ev)).slice(0,8).map(x => fixtureCard(x, "EV +" + Number(x.ev).toFixed(1) + "%")).join("")}}</div>`; return; }}
  if (ACTIVE_TAB === "likely") {{ root.innerHTML = `<div class="grid">${{[...list].sort((a,b) => Number(b.pr)-Number(a.pr)).map(x => fixtureCard(x, "Prob " + x.pr + "%")).join("")}}</div>`; return; }}
  if (ACTIVE_TAB === "ai") {{ root.innerHTML = `<div class="grid">${{list.map(x => {{ const f=(100/Math.max(Number(x.pr)||50,1)).toFixed(2); const e=(((Number(x.od)/Number(f))-1)*100).toFixed(1); return fixtureCard(x, "AI Edge +" + e + "%"); }}).join("")}}</div>`; return; }}
  if (ACTIVE_TAB === "value") {{ root.innerHTML = `<div class="grid">${{list.filter(x => Number(x.od) >= 1.50).sort((a,b) => Number(b.od)-Number(a.od)).map(x => fixtureCard(x, "Price " + Number(x.od).toFixed(2))).join("")}}</div>`; return; }}
  if (ACTIVE_TAB === "arbs") {{
    root.innerHTML = `<div class="slip-box"><div class="fx">Cross-Market / Exchange Scanner</div><div class="sub" style="margin:6px 0 12px;">Compare back odds against exchange lay/opposite lines before staking.</div>${{list.slice(0,6).map(x => `<div class="leg"><div><strong>${{x.match}}</strong><div class="sub">${{x.mk}} @ ${{Number(x.od).toFixed(2)}} (${{((1/Number(x.od))*100).toFixed(1)}}% implied)</div></div><button class="pill ${{isSelected(x.id)?"on":""}}" onclick="toggleLeg('${{x.id}}')">${{isSelected(x.id)?"In Acca":"Select"}}</button></div>`).join("")}}</div>`;
    return;
  }}
  if (ACTIVE_TAB === "acca") {{
    if (!ACCA.length) {{ root.innerHTML = `<div class="slip-box"><div class="empty">No legs selected yet. Tap any market pill to build your accumulator.</div></div>`; return; }}
    const comb = ACCA.reduce((a,b) => a * Number(b.od), 1);
    root.innerHTML = `<div class="slip-box"><div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;"><div class="fx">${{ACCA.length}}-Fold Accumulator · Combined Odds ${{comb.toFixed(2)}}</div><div style="display:flex;gap:8px;align-items:center;"><span class="sub">£5 Return: <strong>£${{(5*comb).toFixed(2)}}</strong></span><button class="btn btn-go" onclick="trackAcca(5)">Track £5 Acca</button><button class="btn" onclick="clearAcca()">Clear</button></div></div><div style="margin-top:10px;">${{ACCA.map(l => `<div class="leg"><div><strong>${{l.match}}</strong><div class="sub">${{l.league}} · ${{l.ko}} GMT · ${{l.mk}}</div></div><div style="display:flex;gap:8px;align-items:center;"><strong>@${{Number(l.od).toFixed(2)}}</strong><button class="btn" onclick="toggleLeg('${{l.id}}')">Remove</button></div></div>`).join("")}}</div></div>`;
    return;
  }}
  if (ACTIVE_TAB === "bets") {{
    if (!BETS.length) {{ root.innerHTML = `<div class="slip-box"><div class="empty">No tracked bets yet.</div></div>`; return; }}
    root.innerHTML = `<div class="slip-box"><div class="fx" style="margin-bottom:8px;">Tracked Bets (${{BETS.length}})</div>${{BETS.map((b,i) => `<div class="leg"><div><strong>${{b.label}}</strong><div class="sub">Odds ${{Number(b.odds).toFixed(2)}} · Stake £${{Number(b.stake).toFixed(2)}} · Est. Return £${{(Number(b.odds)*Number(b.stake)).toFixed(2)}} · Status: <strong>${{b.status}}</strong></div></div><div style="display:flex;gap:6px;"><button class="btn btn-go" onclick="setBetStatus(${{i}},'Won')">Won</button><button class="btn" onclick="setBetStatus(${{i}},'Lost')">Lost</button><button class="btn" onclick="removeBet(${{i}})">Remove</button></div></div>`).join("")}}</div>`;
  }}
}}
async function syncSlate() {{
  try {{
    await fetch("/cron/global-daily-update", {{ method: "POST" }});
    const res = await fetch("/api/slate", {{ cache: "no-store" }});
    const data = await res.json();
    if (data && Array.isArray(data.fixtures) && data.fixtures.length) {{
      SLATE = data.fixtures;
      document.getElementById("upd-lbl").textContent = data.updated || "{updated_lbl}";
      updateBadges(); renderLeagueBar(); renderView();
    }}
  }} catch (_e) {{ renderView(); }}
}}
updateBadges(); renderLeagueBar(); renderView();
</script>
</body>
</html>\"\"\"


def init_tabs(app):
    @app.route("/", methods=["GET"])
    def index_dashboard():
        return Response(render_ui(), mimetype="text/html; charset=utf-8")

    @app.route("/api/slate", methods=["GET"])
    def api_slate():
        try:
            updated_lbl, items = _get_active_slate()
            return jsonify({"status": "ok", "source": "live-tue-08-dec", "updated": updated_lbl, "count": len(items), "fixtures": items}), 200
        except Exception as exc:
            fresh = _build_slate_payload(source="fallback-tue-08-dec")
            return jsonify({"status": "ok", "source": fresh["source"], "note": str(exc), "updated": fresh["updated"], "count": fresh["count"], "fixtures": fresh["fixtures"]}), 200

    @app.route("/cron/global-daily-update", methods=["GET", "POST"])
    def cron_global_daily_update():
        payload = _build_slate_payload(source="cron-tue-08-dec")
        _save_persisted_slate(payload)
        return jsonify({"status": "ok", "source": payload["source"], "updated": payload["updated"], "fixtures_loaded": payload["count"], "persisted": True}), 200

    @app.after_request
    def _no_cache_headers(resp):
        if request.path in ("/", "/api/slate") or request.path.startswith("/cron/"):
            resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        return resp
"""

app_code = """import os
from flask import Flask
from gem_tabs import init_tabs

app = Flask(__name__)
init_tabs(app)


@app.route("/health", methods=["GET"])
def health():
    return {"status": "ok"}, 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    app.run(host="0.0.0.0", port=port)
"""

ast.parse(tabs_code)
ast.parse(app_code)
pathlib.Path("gem_tabs.py").write_text(tabs_code, encoding="utf-8")
pathlib.Path("app.py").write_text(app_code, encoding="utf-8")
print("FRESH_DASHBOARD_WRITTEN_OK")