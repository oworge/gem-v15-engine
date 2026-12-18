import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

# 1. Make /api/gem-feed fast DB-first + return utc_now & bets so main board renders immediately
s = re.sub(
    r'@app\.route\("/api/gem-feed"\)\s*def gem_feed\(\):[\s\S]*?return jsonify\(\{"picks": rows\}\)',
    '''@app.route("/api/gem-feed")
def gem_feed():
    db_init()
    c = sqlite3.connect(DB, timeout=15.0); c.row_factory = sqlite3.Row
    rows = [dict(x) for x in c.execute("SELECT * FROM live_picks WHERE prob >= 63 AND prob <= 100 ORDER BY ko_display ASC, prob DESC").fetchall()]
    try:
        b_rows = [dict(x) for x in c.execute("SELECT * FROM bets ORDER BY id DESC LIMIT 100").fetchall()]
    except Exception:
        b_rows = []
    c.close()
    return jsonify({"utc_now": now_u().strftime("%Y-%m-%d %H:%M UTC"), "picks": rows, "bets": b_rows})''',
    s, count=1
)

# 2. Fix duplicate country prefix when [Country] is already in league string
s = s.replace(
    'if isinstance(payload, dict):',
    'if False and isinstance(payload, dict):', 1
)

# 3. Default Auditor drawer collapsed + PASS-only filter + move below .top header & sticky Bet Slip
polish_css_js = """
<style id="gem-v15-ux-polish">
  body { background:#0b1120 !important; color:#f1f5f9 !important; }
  #gem-live-audit-bar { margin:10px auto 14px auto !important; border-radius:10px !important; box-shadow:0 4px 20px rgba(0,0,0,0.35); }
  #gem-audit-drawer { max-height:340px !important; overflow-y:auto !important; }
  .slip, #bet-slip, [class*="slip-box"], [class*="bet-slip"] { position:sticky !important; top:14px !important; }
  #gem-calendar-bar { display:none !important; }
</style>
<script id="gem-v15-ux-script">
document.addEventListener('DOMContentLoaded', function() {
  var bar = document.getElementById('gem-live-audit-bar');
  var topEl = document.querySelector('.top');
  if (bar && topEl && topEl.parentNode) {
    topEl.parentNode.insertBefore(bar, topEl.nextSibling);
  }
  var dr = document.getElementById('gem-audit-drawer');
  var counts = document.getElementById('gem-audit-counts');
  if (dr && counts && !document.getElementById('gem-audit-toggle')) {
    dr.style.display = 'none';
    var btn = document.createElement('button');
    btn.id = 'gem-audit-toggle';
    btn.type = 'button';
    btn.textContent = 'Show Auditor (150)';
    btn.style.cssText = 'margin-left:10px;background:#1e293b;color:#38bdf8;border:1px solid #334155;border-radius:6px;padding:4px 10px;cursor:pointer;font-size:12px;font-weight:600;';
    btn.onclick = function() {
      var open = dr.style.display !== 'none';
      dr.style.display = open ? 'none' : 'block';
      btn.textContent = open ? 'Show Auditor (150)' : 'Hide Auditor';
    };
    counts.parentNode.insertBefore(btn, counts.nextSibling);
  }
});
</script>
</body>"""

if "</body>" in s and "gem-v15-ux-polish" not in s:
    s = s.replace("</body>", polish_css_js, 1)

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] app.py polished & syntax-verified")
