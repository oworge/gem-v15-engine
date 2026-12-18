import re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read()

# Remove previous calendar patch if re-running
s = re.sub(r'\n# === GEM CALENDAR TAB START ===.*?# === GEM CALENDAR TAB END ===\n', '', s, flags=re.S)

calendar_block = '''
# === GEM CALENDAR TAB START ===
from datetime import datetime, timezone

@app.route("/api/picks_by_date")
def api_picks_by_date():
    target = (request.args.get("date") or datetime.now(timezone.utc).strftime("%Y-%m-%d")).strip()
    rows_out = []
    dates_found = set()
    try:
        c = sqlite3.connect(DB, timeout=15.0)
        c.row_factory = sqlite3.Row
        cur = c.cursor()
        tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        for tbl in tables:
            cols = [r[1] for r in cur.execute(f"PRAGMA table_info({tbl})").fetchall()]
            if not any(k in cols for k in ("fixture", "match", "home")):
                continue
            date_col = next((k for k in ("match_date", "date", "kickoff", "ko", "created_at") if k in cols), None)
            all_rows = cur.execute(f"SELECT * FROM {tbl} LIMIT 1000").fetchall()
            for r in all_rows:
                d = dict(r)
                mkt = str(d.get("market", ""))
                if "AH" in mkt:
                    continue
                raw_dt = str(d.get(date_col, "")) if date_col else ""
                m_dt = re.search(r"(\\d{4}-\\d{2}-\\d{2})", raw_dt)
                iso_day = m_dt.group(1) if m_dt else datetime.now(timezone.utc).strftime("%Y-%m-%d")
                dates_found.add(iso_day)
                if target == "ALL" or iso_day == target:
                    d["_iso_date"] = iso_day
                    d["_table"] = tbl
                    rows_out.append(d)
        c.close()
    except Exception as ex:
        return jsonify({"status": "error", "error": str(ex), "picks": [], "dates": []})
    return jsonify({
        "status": "ok",
        "selected_date": target,
        "dates": sorted(dates_found, reverse=True),
        "count": len(rows_out),
        "picks": rows_out
    })

@app.after_request
def gem_inject_calendar_tab(response):
    try:
        if "text/html" in (response.content_type or ""):
            html = response.get_data(as_text=True)
            cal_widget = """
<div id="gem-calendar-bar" style="background:#0f172a;border:1px solid #1e293b;border-radius:10px;padding:12px 16px;margin:12px auto;max-width:1280px;font-family:system-ui,-apple-system,sans-serif;color:#f8fafc;">
  <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;">
    <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
      <span style="font-weight:700;color:#38bdf8;font-size:14px;">&#128197; Calendar Filter:</span>
      <button type="button" onclick="gemLoadDateOffset(-1)" style="background:#1e293b;color:#e2e8f0;border:1px solid #334155;border-radius:6px;padding:5px 10px;cursor:pointer;font-size:12px;">Yesterday</button>
      <button type="button" onclick="gemLoadDateOffset(0)" style="background:#0284c7;color:#fff;border:none;border-radius:6px;padding:5px 10px;cursor:pointer;font-size:12px;font-weight:600;">Today</button>
      <button type="button" onclick="gemLoadDateOffset(1)" style="background:#1e293b;color:#e2e8f0;border:1px solid #334155;border-radius:6px;padding:5px 10px;cursor:pointer;font-size:12px;">Tomorrow</button>
      <input type="date" id="gem-cal-picker" onchange="gemLoadDate(this.value)" style="background:#1e293b;color:#f8fafc;border:1px solid #334155;border-radius:6px;padding:4px 8px;font-size:12px;" />
      <button type="button" onclick="gemCloseCalendar()" id="gem-cal-close" style="display:none;background:#334155;color:#cbd5e1;border:none;border-radius:6px;padding:5px 10px;cursor:pointer;font-size:12px;">Close Calendar View</button>
    </div>
    <div id="gem-cal-chips" style="display:flex;gap:6px;flex-wrap:wrap;"></div>
  </div>
  <div id="gem-cal-panel" style="display:none;margin-top:12px;overflow-x:auto;">
    <div id="gem-cal-summary" style="font-size:12px;color:#94a3b8;margin-bottom:8px;"></div>
    <table style="width:100%;border-collapse:collapse;font-size:13px;text-align:left;">
      <thead>
        <tr style="border-bottom:1px solid #334155;color:#94a3b8;">
          <th style="padding:6px 8px;">Date / KO</th>
          <th style="padding:6px 8px;">League</th>
          <th style="padding:6px 8px;">Fixture</th>
          <th style="padding:6px 8px;">Market</th>
          <th style="padding:6px 8px;">Odds</th>
          <th style="padding:6px 8px;">Prob</th>
          <th style="padding:6px 8px;">+EV</th>
          <th style="padding:6px 8px;">Status</th>
        </tr>
      </thead>
      <tbody id="gem-cal-tbody"></tbody>
    </table>
  </div>
</div>
<script>
(function(){
  function isoOffset(days){
    const d = new Date();
    d.setUTCDate(d.getUTCDate() + days);
    return d.toISOString().slice(0,10);
  }
  window.gemLoadDateOffset = function(offset){
    const iso = isoOffset(offset);
    const picker = document.getElementById('gem-cal-picker');
    if(picker) picker.value = iso;
    gemLoadDate(iso);
  };
  window.gemCloseCalendar = function(){
    document.getElementById('gem-cal-panel').style.display = 'none';
    document.getElementById('gem-cal-close').style.display = 'none';
  };
  window.gemLoadDate = async function(isoDate){
    if(!isoDate) return;
    const panel = document.getElementById('gem-cal-panel');
    const tbody = document.getElementById('gem-cal-tbody');
    const summary = document.getElementById('gem-cal-summary');
    const closeBtn = document.getElementById('gem-cal-close');
    panel.style.display = 'block';
    closeBtn.style.display = 'inline-block';
    summary.textContent = 'Loading fixtures for ' + isoDate + '...';
    tbody.innerHTML = '';
    try {
      const res = await fetch('/api/picks_by_date?date=' + encodeURIComponent(isoDate));
      const data = await res.json();
      const chips = document.getElementById('gem-cal-chips');
      if(chips && Array.isArray(data.dates)){
        chips.innerHTML = data.dates.slice(0,7).map(dt =>
          '<button type="button" onclick="document.getElementById(\\'gem-cal-picker\\').value=\\''+dt+'\\';gemLoadDate(\\''+dt+'\\')" style="background:'+(dt===isoDate?'#0284c7':'#1e293b')+';color:#e2e8f0;border:1px solid #334155;border-radius:999px;padding:3px 9px;font-size:11px;cursor:pointer;">'+dt+'</button>'
        ).join('');
      }
      const picks = data.picks || [];
      summary.textContent = 'Showing ' + picks.length + ' non-AH game(s) for ' + isoDate;
      if(!picks.length){
        tbody.innerHTML = '<tr><td colspan="8" style="padding:10px;color:#94a3b8;">No stored games found for ' + isoDate + '. Click a date pill on the right to jump to an active matchday.</td></tr>';
        return;
      }
      tbody.innerHTML = picks.map(p => {
        const fx = p.fixture || p.match || ((p.home||'') + ' vs ' + (p.away||''));
        const ko = p.kickoff || p.ko || p._iso_date || '';
        const lg = p.league || p.competition || '-';
        const mkt = p.market || '-';
        const odds = p.odds || p.taken_odds || '-';
        const prob = p.prob ? (p.prob + '%') : '-';
        const ev = p.ev ? ('+' + p.ev + '%') : '-';
        const st = p.result || p.status || 'PENDING';
        return '<tr style="border-bottom:1px solid #1e293b;">' +
          '<td style="padding:6px 8px;color:#cbd5e1;">'+ko+'</td>' +
          '<td style="padding:6px 8px;color:#94a3b8;">'+lg+'</td>' +
          '<td style="padding:6px 8px;font-weight:600;">'+fx+'</td>' +
          '<td style="padding:6px 8px;color:#38bdf8;">'+mkt+'</td>' +
          '<td style="padding:6px 8px;">'+odds+'</td>' +
          '<td style="padding:6px 8px;">'+prob+'</td>' +
          '<td style="padding:6px 8px;color:#4ade80;">'+ev+'</td>' +
          '<td style="padding:6px 8px;">'+st+'</td>' +
        '</tr>';
      }).join('');
    } catch(e){
      summary.textContent = 'Error loading calendar games: ' + e;
    }
  };
  document.addEventListener('DOMContentLoaded', function(){
    const picker = document.getElementById('gem-cal-picker');
    if(picker) picker.value = isoOffset(0);
  });
})();
</script>
"""
            if "</body>" in html:
                html = html.replace("</body>", cal_widget + "\n</body>", 1)
                response.set_data(html)
    except Exception:
        pass
    return response
# === GEM CALENDAR TAB END ===
'''

if 'if __name__ == "__main__":' in s:
    s = s.replace('if __name__ == "__main__":', calendar_block + '\nif __name__ == "__main__":', 1)
else:
    s = s + "\n" + calendar_block

with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)

print("[OK] Calendar tab & /api/picks_by_date added cleanly")