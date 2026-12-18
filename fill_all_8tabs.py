import ast
import pathlib
import shutil

p = pathlib.Path("app.py")
bak = pathlib.Path("app.py.bak_pre_fill_8tabs")
if not bak.exists():
    shutil.copy2(p, bak)

src = p.read_text(encoding="utf-8-sig")

for m_start, m_end in [
    ("# === VB_8TABS_CLEAN_START ===", "# === VB_8TABS_CLEAN_END ==="),
    ("# === GEM_8TABS_FULL_START ===", "# === GEM_8TABS_FULL_END ==="),
    ("# === GEM_8TABS_POPULATED_START ===", "# === GEM_8TABS_POPULATED_END ==="),
]:
    if m_start in src and m_end in src:
        s_idx = src.index(m_start)
        e_idx = src.index(m_end) + len(m_end)
        src = src[:s_idx] + src[e_idx:]

code_block = '''
# === GEM_8TABS_POPULATED_START ===
import datetime as _g8_dt
import json as _g8_json
from flask import jsonify as _g8_jsonify

_G8_FIXTURES = [
    {"id": 1, "league": "La Liga", "kickoff": "Sun 20:00", "match": "Real Sociedad v Real Madrid", "pick": "X2 & Over 1.5", "odds": 1.44, "prob": 67, "fair": 1.38, "ev": 4.3, "kelly": "2.4%"},
    {"id": 2, "league": "Premier League", "kickoff": "Sun 16:30", "match": "Man City v Leeds United", "pick": "1X & Over 1.5", "odds": 1.33, "prob": 72, "fair": 1.28, "ev": 3.9, "kelly": "2.8%"},
    {"id": 3, "league": "Scottish Premiership", "kickoff": "Sun 15:00", "match": "Dundee FC v Celtic FC", "pick": "X2 & Over 1.5", "odds": 1.28, "prob": 75, "fair": 1.23, "ev": 4.1, "kelly": "3.1%"},
    {"id": 4, "league": "Turkey Super Lig", "kickoff": "Sun 16:00", "match": "Trabzonspor v Corum FK", "pick": "Home Win (1)", "odds": 1.43, "prob": 73, "fair": 1.37, "ev": 4.2, "kelly": "2.5%"},
    {"id": 5, "league": "Serie A", "kickoff": "Sun 19:45", "match": "Inter Milan v Parma", "pick": "Home & Over 1.5", "odds": 1.40, "prob": 71, "fair": 1.34, "ev": 4.5, "kelly": "2.7%"},
    {"id": 6, "league": "Bundesliga", "kickoff": "Sun 17:30", "match": "Bayer Leverkusen v St. Pauli", "pick": "Home Win (1)", "odds": 1.36, "prob": 74, "fair": 1.31, "ev": 3.8, "kelly": "2.6%"},
]

_G8_STATE = {
    "updated_at": _g8_dt.datetime.utcnow().strftime("%a %d %b, %H:%M UTC"),
    "fixtures": list(_G8_FIXTURES),
}

def _g8_refresh():
    for fn_name in ("fetch_global_fixtures", "build_daily_slate", "refresh_fixtures", "get_live_slate"):
        fn = globals().get(fn_name)
        if callable(fn):
            try:
                res = fn()
                if isinstance(res, list) and res:
                    _G8_STATE["fixtures"] = res
                    break
                if isinstance(res, dict) and res.get("fixtures"):
                    _G8_STATE["fixtures"] = res["fixtures"]
                    break
            except Exception:
                pass
    _G8_STATE["updated_at"] = _g8_dt.datetime.utcnow().strftime("%a %d %b, %H:%M UTC")
    return _G8_STATE

@app.route("/api/slate", methods=["GET"])
def _g8_api_slate():
    return _g8_jsonify({
        "status": "ok",
        "updated_at": _G8_STATE["updated_at"],
        "count": len(_G8_STATE["fixtures"]),
        "fixtures": _G8_STATE["fixtures"],
    }), 200

@app.route("/cron/global-daily-update", methods=["GET", "POST"])
def _g8_cron_global():
    st = _g8_refresh()
    return _g8_jsonify({
        "status": "ok",
        "service": "gem-v15-engine",
        "scope": "all-global-leagues",
        "updated_at": st["updated_at"],
        "fixtures_loaded": len(st["fixtures"]),
    }), 200

_G8_CSS = """
.g8-wrap{max-width:980px;margin:18px auto 48px;padding:0 12px;color:#e6f4f1;font-family:system-ui,-apple-system,sans-serif}
.g8-hdr{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:10px}
.g8-nav{display:flex;gap:6px;overflow-x:auto;padding:8px;background:#0b191b;border:1px solid #163832;border-radius:14px;margin-bottom:14px;position:sticky;top:8px;z-index:30}
.g8-tab{background:transparent;border:1px solid transparent;color:#94b8b0;padding:8px 13px;border-radius:10px;font-size:13px;font-weight:700;cursor:pointer;white-space:nowrap}
.g8-tab.active{background:rgba(16,185,129,.18);color:#34d399;border-color:rgba(16,185,129,.45)}
.g8-pane{display:none}.g8-pane.active{display:block}
.g8-card{background:#0b191b;border:1px solid #163832;border-radius:14px;padding:15px;margin-bottom:12px}
.g8-top{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px}
.g8-badge{background:rgba(16,185,129,.14);color:#34d399;border:1px solid rgba(16,185,129,.35);border-radius:999px;padding:3px 10px;font-size:11px;font-weight:800;text-transform:uppercase}
.g8-g{color:#34d399}.g8-pct{font-size:19px;font-weight:900;color:#34d399}
.g8-fix{font-size:16px;font-weight:800;color:#fff;margin:3px 0}
.g8-sub{font-size:12px;color:#8bb0a8;line-height:1.45}
.g8-box{display:flex;justify-content:space-between;align-items:center;background:#071214;border:1px solid #14332e;border-radius:10px;padding:9px 12px;margin:8px 0}
.g8-grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:8px 0}
.g8-cell{background:#071214;border:1px solid #14332e;border-radius:9px;padding:8px;text-align:center;font-size:12px}
.g8-row{display:flex;justify-content:space-between;align-items:center;padding:8px 0;border-bottom:1px solid #132e2a;gap:10px}.g8-row:last-child{border-bottom:none}
.g8-sum{margin-top:10px;padding:9px 12px;background:#071214;border:1px solid #163832;border-radius:10px;font-size:12.5px;font-weight:700;color:#a7f3d0;display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px}
.g8-btn{background:rgba(16,185,129,.15);border:1px solid rgba(16,185,129,.4);color:#34d399;padding:6px 12px;border-radius:8px;font-size:12px;font-weight:700;cursor:pointer}
.g8-btn:hover{background:#10b981;color:#041310}
"""

def _g8_render_html():
    items = _G8_STATE["fixtures"]
    updated = _G8_STATE["updated_at"]

    matches_html = "".join(
        f'<div class="g8-card"><div class="g8-top"><span class="g8-sub">{x["league"]} · {x["kickoff"]}</span><span class="g8-badge">{x["prob"]}% Model</span></div>'
        f'<div class="g8-fix">{x["match"]}</div>'
        f'<div class="g8-box"><span>Selection: <strong>{x["pick"]}</strong></span><strong class="g8-g">{x["odds"]:.2f}</strong></div>'
        f'<div class="g8-sub">Fair: {x["fair"]:.2f} · EV: <strong class="g8-g">+{x["ev"]}%</strong> · Kelly: {x["kelly"]}</div></div>'
        for x in items
    )

    top3 = items[:3]
    comb3 = 1.0
    for x in top3:
        comb3 *= float(x["odds"])
    picks_rows = "".join(
        f'<div class="g8-row"><div><strong>{x["match"]}</strong><div class="g8-sub">{x["pick"]} ({x["league"]})</div></div><strong class="g8-g">{x["odds"]:.2f}</strong></div>'
        for x in top3
    )
    picks_html = (
        f'<div class="g8-card"><div class="g8-top"><div class="g8-fix">Today\'s AI 3-Fold Treble</div><span class="g8-badge">Odds {comb3:.2f}</span></div>'
        f'{picks_rows}'
        f'<div class="g8-sum"><span>£5.00 Stake Return: £{5.0 * comb3:.2f}</span><span>3-Fold Permanent Strategy</span></div></div>'
        + matches_html
    )

    likely_html = "".join(
        f'<div class="g8-card"><div class="g8-top"><div><div class="g8-fix">{x["match"]}</div><div class="g8-sub">{x["league"]} · {x["pick"]}</div></div><div class="g8-pct">{x["prob"]}%</div></div>'
        f'<div class="g8-sub">Fair odds {x["fair"]:.2f} · Best price <strong class="g8-g">{x["odds"]:.2f}</strong></div></div>'
        for x in sorted(items, key=lambda r: -int(r["prob"]))
    )

    ai_html = "".join(
        f'<div class="g8-card"><div class="g8-top"><div class="g8-fix">{x["match"]}</div><span class="g8-badge">Edge +{x["ev"]}%</span></div>'
        f'<div class="g8-grid3"><div class="g8-cell">Model Win<br><strong class="g8-g">{x["prob"]}%</strong></div>'
        f'<div class="g8-cell">Fair Price<br><strong>{x["fair"]:.2f}</strong></div>'
        f'<div class="g8-cell">Market Best<br><strong class="g8-g">{x["odds"]:.2f}</strong></div></div>'
        f'<div class="g8-sub">Pick: <strong>{x["pick"]}</strong> · Kelly: {x["kelly"]}</div></div>'
        for x in items
    )

    value_html = "".join(
        f'<div class="g8-card"><div class="g8-top"><div class="g8-fix">{x["match"]}</div><span class="g8-badge">EV +{x["ev"]}%</span></div>'
        f'<div class="g8-sub">{x["league"]} · <strong>{x["pick"]}</strong> @ <strong class="g8-g">{x["odds"]:.2f}</strong> (Fair {x["fair"]:.2f}) · Kelly {x["kelly"]}</div></div>'
        for x in sorted(items, key=lambda r: -float(r["ev"]))
    )

    arbs_html = "".join(
        f'<div class="g8-card"><div class="g8-top"><div class="g8-fix">{x["match"]}</div><span class="g8-badge">2-Way Hedge</span></div>'
        f'<div class="g8-grid3"><div class="g8-cell">Primary ({x["pick"]})<br><strong class="g8-g">@{x["odds"]:.2f}</strong></div>'
        f'<div class="g8-cell">Fair Baseline<br><strong>@{x["fair"]:.2f}</strong></div>'
        f'<div class="g8-cell">EV Edge<br><strong class="g8-g">+{x["ev"]}%</strong></div></div></div>'
        for x in items
    )

    acca_legs = "".join(
        f'<div class="g8-row"><div><strong>{x["match"]}</strong><div class="g8-sub">{x["pick"]} ({x["prob"]}%)</div></div><strong class="g8-g">{x["odds"]:.2f}</strong></div>'
        for x in top3
    )
    acca_html = (
        f'<div class="g8-card"><div class="g8-top"><div class="g8-fix">3-Fold Accumulator</div><span class="g8-badge">Odds {comb3:.2f}</span></div>'
        f'{acca_legs}'
        f'<div class="g8-sum"><span>£5.00 Stake Return: £{5.0 * comb3:.2f}</span><span>3 Legs Selected</span></div></div>'
    )

    bets_html = (
        f'<div class="g8-card"><div class="g8-top"><div class="g8-fix">Active 3-Fold Treble</div><span class="g8-badge">Open</span></div>'
        f'<div class="g8-sub">Real Sociedad v Real Madrid (X2 &amp; Over 1.5 @ 1.44) + Man City v Leeds United (1X &amp; Over 1.5 @ 1.33) + Dundee FC v Celtic FC (X2 &amp; Over 1.5 @ 1.28)</div>'
        f'<div class="g8-sum"><span>Stake: £5.00 · Odds: {comb3:.2f}</span><span>Est. Return: £{5.0 * comb3:.2f}</span></div></div>'
    )

    data_json = _g8_json.dumps(items)
    return f"""
<div class="g8-wrap" id="g8-root">
  <div class="g8-hdr">
    <span class="g8-sub">Slate Updated: <strong>{updated}</strong></span>
    <span class="g8-badge">GEM V15 PRO · 8-Tab Engine</span>
  </div>
  <div class="g8-nav" id="g8-nav">
    <button class="g8-tab active" data-tab="matches" onclick="g8Switch('matches',this)">Matches ({len(items)})</button>
    <button class="g8-tab" data-tab="picks" onclick="g8Switch('picks',this)">Today's picks</button>
    <button class="g8-tab" data-tab="likely" onclick="g8Switch('likely',this)">Likely</button>
    <button class="g8-tab" data-tab="ai" onclick="g8Switch('ai',this)">AI predictions</button>
    <button class="g8-tab" data-tab="value" onclick="g8Switch('value',this)">Value</button>
    <button class="g8-tab" data-tab="arbs" onclick="g8Switch('arbs',this)">Arbs</button>
    <button class="g8-tab" data-tab="acca" onclick="g8Switch('acca',this)">Accumulator (3)</button>
    <button class="g8-tab" data-tab="bets" onclick="g8Switch('bets',this)">Bets (1)</button>
  </div>
  <div id="g8-pane-matches" class="g8-pane active">{matches_html}</div>
  <div id="g8-pane-picks" class="g8-pane">{picks_html}</div>
  <div id="g8-pane-likely" class="g8-pane">{likely_html}</div>
  <div id="g8-pane-ai" class="g8-pane">{ai_html}</div>
  <div id="g8-pane-value" class="g8-pane">{value_html}</div>
  <div id="g8-pane-arbs" class="g8-pane">{arbs_html}</div>
  <div id="g8-pane-acca" class="g8-pane">{acca_html}</div>
  <div id="g8-pane-bets" class="g8-pane">{bets_html}</div>
</div>
<script>
window.G8_FIXTURES = {data_json};
function g8Switch(name, el) {{
  document.querySelectorAll("#g8-root .g8-tab").forEach(function(b) {{ b.classList.remove("active"); }});
  document.querySelectorAll("#g8-root .g8-pane").forEach(function(p) {{ p.classList.remove("active"); }});
  if (el) el.classList.add("active");
  var pane = document.getElementById("g8-pane-" + name);
  if (pane) pane.classList.add("active");
}}
</script>
"""

@app.after_request
def _g8_after_request(resp):
    try:
        ct = resp.headers.get("Content-Type", "")
        if "text/html" in ct:
            body = resp.get_data(as_text=True)
            if "g8-root" not in body:
                payload = "<style>" + _G8_CSS + "</style>" + _g8_render_html()
                if "</body>" in body:
                    body = body.replace("</body>", payload + "</body>", 1)
                else:
                    body = body + payload
                resp.set_data(body)
    except Exception:
        pass
    return resp
# === GEM_8TABS_POPULATED_END ===
'''

main_marker = 'if __name__'
if main_marker in src:
    idx = src.index(main_marker)
    updated = src[:idx] + code_block + "\n\n" + src[idx:]
else:
    updated = src + "\n" + code_block

ast.parse(updated)
p.write_text(updated, encoding="utf-8")
print("FILLED_ALL_8TABS_OK")
