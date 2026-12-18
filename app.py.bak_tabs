from datetime import datetime, timedelta, timezone
from flask import Flask, jsonify, render_template_string, request
from clean_prediction_engine import generate_predictions

app = Flask(__name__)

PAGE = """<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GM V15 Value Board</title>
<style>
body{font-family:system-ui,sans-serif;background:#f4f6f9;margin:0;padding:16px 16px 88px;color:#111}
header{background:#0f172a;color:#fff;padding:12px 16px;border-radius:12px;margin-bottom:12px;display:flex;justify-content:space-between;align-items:center}
.bar{display:flex;gap:8px;overflow-x:auto;margin-bottom:10px}
.pill{border:1px solid #d1d5db;background:#fff;border-radius:999px;padding:6px 12px;font-weight:600;font-size:13px;cursor:pointer;white-space:nowrap}
.pill.on{background:#0f766e;color:#fff;border-color:#0f766e}
.lg{font-weight:800;font-size:12px;text-transform:uppercase;color:#374151;margin:14px 0 6px}
.card{background:#fff;border:1px solid #e5e7eb;border-radius:12px;padding:12px;margin-bottom:8px}
.top{display:flex;justify-content:space-between;align-items:center;margin-bottom:8px}
.tm{font-weight:700;font-size:15px}
.badge{background:#dcfce7;color:#166534;font-size:11px;font-weight:800;padding:2px 8px;border-radius:999px}
.g3{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin-top:6px}
.box{border:1px solid #e5e7eb;background:#f9fafb;border-radius:8px;padding:6px;text-align:center;font-size:12px;cursor:pointer}
.box.sel{background:#ccfbf1;border-color:#0f766e}
.foot{display:flex;justify-content:space-between;align-items:center;margin-top:8px;font-size:12px;color:#4b5563}
.btn{background:#111827;color:#fff;border:0;border-radius:8px;padding:6px 10px;font-weight:700;font-size:12px;cursor:pointer}
.slip{position:fixed;bottom:0;left:0;right:0;background:#0f172a;color:#fff;padding:10px 16px;display:flex;justify-content:space-between;align-items:center}
</style></head>
<body>
<header><div><strong>GM V15 VALUE &amp; ACCA</strong></div><div style="font-size:12px;color:#94a3b8">Odds updated {{ upd }}</div></header>
<div class="bar" id="tabs">
  <button class="pill on" data-m="all">Matches</button>
  <button class="pill" data-m="value">Value</button>
  <button class="pill" data-m="likely">Likely</button>
</div>
<div class="bar" id="dates">
  {% for d in dates %}<button class="pill {% if loop.first %}on{% endif %}" data-d="{{ d.ymd }}">{{ d.lbl }}</button>{% endfor %}
</div>
<div id="list"></div>
<div class="slip">
  <div><strong>3-Fold Slip:</strong> <span id="cnt">0</span> legs • Fair Odds: <strong id="od">1.00</strong></div>
  <button class="btn" onclick="slip.clear();draw()">Clear</button>
</div>
<script>
let rows = {{ rows | tojson }}, mode = "all", day = "{{ dates[0].ymd }}";
const slip = new Map();
const fOdd = p => (1 / Math.max(0.05, p / 100)).toFixed(2);
function pick(k, lbl, o) { slip.has(k) ? slip.delete(k) : slip.set(k, {lbl, o: +o}); draw(); }
function draw() {
  let h = "", p = 1, n = [];
  slip.forEach(v => { p *= v.o; n.push(`${v.lbl} @ ${v.o.toFixed(2)}`); });
  document.getElementById("cnt").textContent = slip.size;
  document.getElementById("od").textContent = slip.size ? p.toFixed(2) : "1.00";
  const vis = rows.filter(r => r.date_ymd === day && (mode !== "value" || r.ev_num > 0) && (mode !== "likely" || r.prob_num >= 55));
  const grp = {};
  vis.forEach(r => (grp[r.league] = grp[r.league] || []).push(r));
  for (const [lg, arr] of Object.entries(grp)) {
    h += `<div class="lg">${lg}</div>`;
    arr.forEach(r => {
      const k = `${r.event_id}|${r.selection}`;
      h += `<div class="card"><div class="top"><div><span style="color:#6b7280;font-size:12px;margin-right:8px">${r.ko_hm}</span><span class="tm">${r.fixture}</span> <span style="color:#6b7280;font-size:12px">xG ${r.xg}</span></div>${r.ev_num > 0 ? '<span class="badge">1 value</span>' : ""}</div>
      <div class="g3">
        <div class="box ${slip.has(r.event_id+"|H")?"sel":""}" onclick="pick('${r.event_id}|H','${r.fixture} Home','${fOdd(r.prob_num)}')">Top ${r.prob}<br>@ <strong>${fOdd(r.prob_num)}</strong> fair</div>
        <div class="box ${slip.has(r.event_id+"|O25")?"sel":""}" onclick="pick('${r.event_id}|O25','${r.fixture} Over 2.5','${r.odds}')">Pick: ${r.selection}<br>@ <strong>${r.odds}</strong></div>
        <div class="box ${slip.has(r.event_id+"|CLV")?"sel":""}" onclick="pick('${r.event_id}|CLV','${r.fixture} Value','${r.odds}')">EV ${r.ev_pct}<br>CLV <strong>${r.clv}</strong></div>
      </div>
      <div class="foot"><span>Status: <strong>${r.status}</strong></span><button class="btn" onclick="pick('${k}','${r.fixture} - ${r.selection}','${r.odds}')">${slip.has(k)?"Added ✓":"+ Add to acca"}</button></div></div>`;
    });
  }
  document.getElementById("list").innerHTML = h || "<p>No matches for this filter.</p>";
}
document.querySelectorAll("#tabs .pill").forEach(b => b.onclick = () => {
  document.querySelectorAll("#tabs .pill").forEach(x => x.classList.remove("on"));
  b.classList.add("on"); mode = b.dataset.m; draw();
});
document.querySelectorAll("#dates .pill").forEach(b => b.onclick = async () => {
  document.querySelectorAll("#dates .pill").forEach(x => x.classList.remove("on"));
  b.classList.add("on"); day = b.dataset.d;
  const res = await fetch("/api/rows?date=" + day);
  const d = await res.json();
  rows = (d.rows || []).map(x => ({...x, date_ymd: day, ko_hm: (x.kickoff_gmt||"").slice(11,16)||"15:00", prob_num: parseFloat(x.prob)||50, ev_num: parseFloat(x.ev_pct)||0}));
  draw();
});
document.querySelector("#dates .pill").click();
</script></body></html>"""

@app.route("/")
def index():
    now = datetime.now(timezone.utc)
    dates = [{"ymd": (now + timedelta(days=i)).strftime("%Y%m%d"), "lbl": "Today" if i==0 else ("Tomorrow" if i==1 else (now + timedelta(days=i)).strftime("%a %d"))} for i in range(7)]
    raw = generate_predictions(dates[0]["ymd"])
    rows = [{**r, "date_ymd": dates[0]["ymd"], "ko_hm": (r.get("kickoff_gmt") or "")[11:16] or "15:00", "prob_num": float(str(r.get("prob","50")).rstrip("%") or 50), "ev_num": float(str(r.get("ev_pct","0")).rstrip("%") or 0)} for r in raw]
    return render_template_string(PAGE, dates=dates, rows=rows, upd=now.strftime("%a %d %b, %H:%M"))

@app.route("/api/rows")
def api_rows():
    d = request.args.get("date") or datetime.now(timezone.utc).strftime("%Y%m%d")
    return jsonify({"rows": generate_predictions(d)})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=True)
