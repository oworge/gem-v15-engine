import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read()

# Remove any prior calendar patch block so this is 100% idempotent
s = re.sub(r'\n?# === GEM CALENDAR FIX START ===.*?# === GEM CALENDAR FIX END ===\n?', '', s, flags=re.S)

cal_block = r'''
# === GEM CALENDAR FIX START ===
import datetime as _gem_dt

def _gem_extract_date_and_kickoff(row_dict):
    raw_date = ""
    raw_time = ""
    for k in ("match_date", "date", "commence_time", "start_time", "kickoff", "kickoff_time", "time", "created_at"):
        val = str(row_dict.get(k) or "").strip()
        if not val:
            continue
        # Match YYYY-MM-DD
        m_iso = re.search(r'(\d{4}-\d{2}-\d{2})', val)
        if m_iso and not raw_date:
            raw_date = m_iso.group(1)
        # Match DD/MM/YYYY
        m_uk = re.search(r'(\d{2})/(\d{2})/(\d{4})', val)
        if m_uk and not raw_date:
            raw_date = f"{m_uk.group(3)}-{m_uk.group(2)}-{m_uk.group(1)}"
        # Match HH:MM
        m_tm = re.search(r'(?:T|\s|^)(\d{2}:\d{2})(?::\d{2})?', val)
        if m_tm and not raw_time:
            raw_time = m_tm.group(1)
    return raw_date, (raw_time or "TBD")

@app.route("/api/picks_by_date")
def gem_api_picks_by_date_v2():
    target_date = (request.args.get("date") or _gem_dt.datetime.utcnow().strftime("%Y-%m-%d")).strip()
    core_only = request.args.get("core", "1").strip() != "0"
    c = sqlite3.connect(DB, timeout=15.0)
    c.row_factory = sqlite3.Row
    tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    pick_table = next((t for t in ("daily_picks", "picks", "predictions", "selections", "slate") if t in tables), None)
    if not pick_table:
        pick_table = next((t for t in tables if "elo" not in t and "sqlite" not in t), None)
    if not pick_table:
        c.close()
        return jsonify({"date": target_date, "count": 0, "picks": [], "available_dates": []})

    rows = [dict(r) for r in c.execute(f"SELECT * FROM {pick_table}").fetchall()]
    c.close()

    avail_dates = set()
    matched = []
    for r in rows:
        d_str, ko_str = _gem_extract_date_and_kickoff(r)
        if d_str:
            avail_dates.add(d_str)
        if d_str != target_date:
            continue
        mkt = str(r.get("market") or r.get("bet") or r.get("selection") or "").strip()
        if not mkt or re.search(r'\bAH\b|Asian Handicap', mkt, re.I):
            continue
        if core_only and re.search(r'\b(1H|2H|Home Over|Away Over|Home Under|Away Under|Corner|Card)\b', mkt, re.I):
            continue
        r["date"] = d_str
        r["kickoff"] = ko_str
        if not r.get("fixture"):
            h = r.get("home") or r.get("home_team") or ""
            a = r.get("away") or r.get("away_team") or ""
            if h and a:
                r["fixture"] = f"{h} vs. {a}"
        matched.append(r)

    matched.sort(key=lambda x: (x.get("kickoff") == "TBD", x.get("kickoff", ""), -float(re.sub(r'[^0-9.\-]', '', str(x.get("ev") or 0)) or 0)))
    return jsonify({
        "date": target_date,
        "count": len(matched),
        "available_dates": sorted(avail_dates, reverse=True),
        "picks": matched
    })
# === GEM CALENDAR FIX END ===
'''

# Disable any older /api/picks_by_date route decorator so Flask routes cleanly to gem_api_picks_by_date_v2
s = re.sub(r'@app\.route\(\s*["\']/api/picks_by_date["\'][^\)]*\)', '# replaced old picks_by_date route', s)

# Inject resilient Calendar UI script before </body> in HTML templates if present
cal_ui_js = r'''
<script>
(function(){
  async function loadGemCalendar(dateStr){
    const d = dateStr || document.getElementById('gem-cal-date')?.value || new Date().toISOString().slice(0,10);
    const inp = document.getElementById('gem-cal-date');
    if(inp) inp.value = d;
    const res = await fetch('/api/picks_by_date?date=' + encodeURIComponent(d));
    const data = await res.json();
    const tbody = document.getElementById('gem-cal-tbody') || document.querySelector('table tbody');
    const badge = document.getElementById('gem-cal-count');
    if(badge) badge.textContent = data.count + ' core standalone picks for ' + data.date;
    if(!tbody) return;
    if(!data.picks || !data.picks.length){
      tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;padding:16px;opacity:0.75;">No standalone picks seeded for ' + d + '. Available dates: ' + (data.available_dates||[]).join(', ') + '</td></tr>';
      return;
    }
    tbody.innerHTML = data.picks.map(p => `
      <tr>
        <td>${p.kickoff || 'TBD'}</td>
        <td>${p.league || ''}</td>
        <td><strong>${p.fixture || ''}</strong></td>
        <td>${p.market || ''}</td>
        <td>${p.odds || ''}</td>
        <td>${p.prob || ''}%</td>
        <td><strong>+${String(p.ev||'').replace('+','')}%</strong></td>
      </tr>`).join('');
  }
  window.loadGemCalendar = loadGemCalendar;
  document.addEventListener('DOMContentLoaded', () => {
    const inp = document.getElementById('gem-cal-date');
    if(inp){
      if(!inp.value) inp.value = new Date().toISOString().slice(0,10);
      inp.addEventListener('change', (e) => loadGemCalendar(e.target.value));
      loadGemCalendar(inp.value);
    }
  });
})();
</script>
'''

if '</body>' in s and 'loadGemCalendar' not in s:
    s = s.replace('</body>', cal_ui_js + '\n</body>', 1)

if 'if __name__ == "__main__":' in s:
    s = s.replace('if __name__ == "__main__":', cal_block + '\nif __name__ == "__main__":', 1)
else:
    s = s + "\n" + cal_block

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)

print("[OK] Patched /api/picks_by_date & Calendar UI cleanly in app.py")