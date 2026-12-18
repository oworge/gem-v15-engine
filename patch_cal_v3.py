import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

# Remove older hook
s = re.sub(r'\n?# === GEM HTML DATE HOOK START ===.*?# === GEM HTML DATE HOOK END ===\n?', '', s, flags=re.S)

hook_v3 = r'''
# === GEM HTML DATE HOOK START ===
@app.after_request
def gem_inject_date_binder_html(response):
    try:
        ct = (response.content_type or "").lower()
        if "text/html" in ct and response.status_code == 200:
            html = response.get_data(as_text=True)
            if "GEM_CALENDAR_V3_ACTIVE" not in html:
                js = """
<!-- GEM_CALENDAR_V3_ACTIVE -->
<script>
(function(){
  function ymd(dt){
    return dt.getFullYear() + '-' + String(dt.getMonth()+1).padStart(2,'0') + '-' + String(dt.getDate()).padStart(2,'0');
  }

  function ensureCalPanel(){
    let panel = document.getElementById('gem-cal-v3-panel');
    if(panel) return panel;

    panel = document.createElement('div');
    panel.id = 'gem-cal-v3-panel';
    panel.style.cssText = 'margin:14px auto;max-width:1200px;padding:14px 18px;border-radius:10px;background:#0f172a;border:1px solid #38bdf8;color:#f8fafc;font-family:system-ui,sans-serif;box-shadow:0 4px 14px rgba(0,0,0,0.35);';

    const today = ymd(new Date());
    const tmrwDt = new Date(); tmrwDt.setDate(tmrwDt.getDate() + 1);
    const yestDt = new Date(); yestDt.setDate(yestDt.getDate() - 1);

    panel.innerHTML = `
      <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;margin-bottom:10px;">
        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
          <strong style="color:#38bdf8;font-size:15px;">📅 GEM Calendar Filter:</strong>
          <input type="date" id="gem-v3-date-input" value="${today}" style="padding:6px 10px;border-radius:6px;border:1px solid #475569;background:#1e293b;color:#fff;font-size:14px;cursor:pointer;" />
          <button type="button" data-gem-date="${ymd(yestDt)}" style="padding:6px 10px;border-radius:6px;border:1px solid #475569;background:#1e293b;color:#e2e8f0;cursor:pointer;">Yesterday</button>
          <button type="button" data-gem-date="${today}" style="padding:6px 10px;border-radius:6px;border:1px solid #38bdf8;background:#0284c7;color:#fff;font-weight:600;cursor:pointer;">Today (${today})</button>
          <button type="button" data-gem-date="${ymd(tmrwDt)}" style="padding:6px 10px;border-radius:6px;border:1px solid #475569;background:#1e293b;color:#e2e8f0;cursor:pointer;">Tomorrow</button>
        </div>
        <span id="gem-v3-status" style="font-size:13px;color:#94a3b8;">Loading slate...</span>
      </div>
      <div id="gem-v3-results" style="overflow-x:auto;max-height:360px;overflow-y:auto;"></div>
    `;

    // Place right next to any existing Calendar element, or at top of main content
    const calAnchor = Array.from(document.querySelectorAll('h1,h2,h3,h4,div,section,label,button')).find(el =>
      el.children.length <= 4 && /calendar/i.test(el.textContent || '')
    );
    if(calAnchor && calAnchor.parentElement){
      calAnchor.parentElement.insertBefore(panel, calAnchor.nextSibling);
    } else {
      document.body.insertBefore(panel, document.body.firstChild);
    }

    const inp = document.getElementById('gem-v3-date-input');
    inp.addEventListener('change', () => runGemDateFilter(inp.value));
    inp.addEventListener('input', () => { if(inp.value && inp.value.length === 10) runGemDateFilter(inp.value); });
    panel.querySelectorAll('button[data-gem-date]').forEach(btn => {
      btn.addEventListener('click', () => {
        inp.value = btn.getAttribute('data-gem-date');
        runGemDateFilter(inp.value);
      });
    });

    return panel;
  }

  async function runGemDateFilter(dateStr){
    if(!dateStr) return;
    ensureCalPanel();
    const inp = document.getElementById('gem-v3-date-input');
    if(inp) inp.value = dateStr;
    document.querySelectorAll('input[type="date"]').forEach(el => { el.value = dateStr; });

    const statusEl = document.getElementById('gem-v3-status');
    const boxEl = document.getElementById('gem-v3-results');
    if(statusEl) statusEl.textContent = 'Fetching picks for ' + dateStr + '...';

    try {
      const res = await fetch('/api/picks_by_date?date=' + encodeURIComponent(dateStr));
      const data = await res.json();
      const picks = data.picks || [];
      const avail = (data.available_dates || []).join(', ') || 'none';

      if(statusEl){
        statusEl.innerHTML = `<strong style="color:#38bdf8;">${picks.length}</strong> core standalone picks for <strong>${dateStr}</strong> (Seeded DB dates: ${avail})`;
      }

      if(!picks.length){
        boxEl.innerHTML = `<div style="padding:14px;text-align:center;color:#cbd5e1;background:#1e293b;border-radius:6px;">No picks stored for <strong>${dateStr}</strong>. Available dates in SQLite: <strong>${avail}</strong></div>`;
      } else {
        boxEl.innerHTML = `
          <table style="width:100%;border-collapse:collapse;font-size:13px;text-align:left;">
            <thead>
              <tr style="border-bottom:1px solid #334155;color:#94a3b8;">
                <th style="padding:6px 8px;">Kickoff</th>
                <th style="padding:6px 8px;">Competition</th>
                <th style="padding:6px 8px;">Fixture</th>
                <th style="padding:6px 8px;">Market</th>
                <th style="padding:6px 8px;">Odds</th>
                <th style="padding:6px 8px;">Prob</th>
                <th style="padding:6px 8px;">+EV</th>
              </tr>
            </thead>
            <tbody>
              ${picks.slice(0, 40).map(p => `
                <tr style="border-bottom:1px solid #1e293b;">
                  <td style="padding:6px 8px;white-space:nowrap;">${p.kickoff || 'TBD'}</td>
                  <td style="padding:6px 8px;">${p.league || ''}</td>
                  <td style="padding:6px 8px;"><strong>${p.fixture || ''}</strong></td>
                  <td style="padding:6px 8px;color:#38bdf8;">${p.market || ''}</td>
                  <td style="padding:6px 8px;">${p.odds || ''}</td>
                  <td style="padding:6px 8px;">${p.prob || ''}%</td>
                  <td style="padding:6px 8px;color:#4ade80;font-weight:700;">+${String(p.ev||'').replace('+','')}%</td>
                </tr>`).join('')}
            </tbody>
          </table>`;
      }

      // Also sync any existing main table on the page
      const mainTbodies = Array.from(document.querySelectorAll('table tbody')).filter(tb => !tb.closest('#gem-cal-v3-panel'));
      if(mainTbodies.length && picks.length){
        mainTbodies[0].innerHTML = picks.map(p => `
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
    } catch(err){
      if(statusEl) statusEl.textContent = 'Error loading date: ' + err.message;
    }
  }

  // Listen globally to ANY change or click on date inputs/buttons across the entire page
  document.addEventListener('change', function(e){
    const t = e.target;
    if(!t) return;
    const val = (t.value || '').trim();
    if(/^\d{4}-\d{2}-\d{2}$/.test(val)){
      runGemDateFilter(val);
    }
  }, true);

  document.addEventListener('click', function(e){
    const btn = e.target && e.target.closest('button, [role="button"], .calendar-day, [data-date]');
    if(!btn || btn.closest('#gem-cal-v3-panel')) return;
    const dAttr = btn.getAttribute('data-date') || btn.getAttribute('data-day') || '';
    if(/^\d{4}-\d{2}-\d{2}$/.test(dAttr)){
      runGemDateFilter(dAttr);
    }
  }, true);

  if(document.readyState === 'loading'){
    document.addEventListener('DOMContentLoaded', () => runGemDateFilter(ymd(new Date())));
  } else {
    runGemDateFilter(ymd(new Date()));
  }
})();
</script>
"""
                html = html.replace("</body>", js + "\n</body>", 1) if "</body>" in html else (html + "\n" + js)
                response.set_data(html)
    except Exception:
        pass
    return response
# === GEM HTML DATE HOOK END ===
'''

if 'if __name__ == "__main__":' in s:
    s = s.replace('if __name__ == "__main__":', hook_v3 + '\nif __name__ == "__main__":', 1)
else:
    s = s + "\n" + hook_v3

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Injected GEM_CALENDAR_V3_ACTIVE interactive bar & capture listener")