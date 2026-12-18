import ast, glob, os, re

files = ["app.py"] + glob.glob("templates/*.html")
for fn in files:
    if not os.path.exists(fn):
        continue
    raw = open(fn, "r", encoding="utf-8").read().replace("\ufeff", "")
    # Print any existing <input type="date"> or date-filter references for diagnostics
    hits = re.findall(r'<input[^>]*type=["\']date["\'][^>]*>', raw, flags=re.I)
    if hits:
        print(f"[{fn}] Found date inputs:", hits)

    # Remove prior universal binder if re-running
    raw = re.sub(r'\n?<!-- GEM UNIVERSAL DATE BINDER START -->.*?<!-- GEM UNIVERSAL DATE BINDER END -->\n?', '', raw, flags=re.S)

    universal_js = r'''
<!-- GEM UNIVERSAL DATE BINDER START -->
<script>
(function(){
  function formatDateYMD(dt){
    const y = dt.getFullYear();
    const m = String(dt.getMonth() + 1).padStart(2, '0');
    const d = String(dt.getDate()).padStart(2, '0');
    return `${y}-${m}-${d}`;
  }

  async function applyDateSelection(selectedDate){
    if(!selectedDate) return;
    document.querySelectorAll('input[type="date"]').forEach(inp => { inp.value = selectedDate; });

    try {
      const res = await fetch('/api/picks_by_date?date=' + encodeURIComponent(selectedDate));
      const data = await res.json();
      const picks = data.picks || [];

      // Find the picks table body (prefer one with fixture/market columns)
      const tbodies = Array.from(document.querySelectorAll('table tbody'));
      const targetTbody = tbodies.find(tb => tb.id && /pick|cal|slate|match|bet/i.test(tb.id)) || tbodies[0];

      // Update any status/count banner near the date input
      let statusEl = document.getElementById('gem-cal-live-status');
      if(!statusEl){
        const firstDateInp = document.querySelector('input[type="date"]');
        if(firstDateInp && firstDateInp.parentElement){
          statusEl = document.createElement('span');
          statusEl.id = 'gem-cal-live-status';
          statusEl.style.cssText = 'margin-left:10px;font-size:13px;font-weight:600;color:#38bdf8;';
          firstDateInp.parentElement.appendChild(statusEl);
        }
      }
      if(statusEl){
        statusEl.textContent = `Showing ${picks.length} standalone picks for ${selectedDate}`;
      }

      if(targetTbody){
        if(!picks.length){
          const avail = (data.available_dates || []).join(', ') || 'none';
          targetTbody.innerHTML = `<tr><td colspan="8" style="text-align:center;padding:18px;opacity:0.8;">No core standalone picks seeded for <strong>${selectedDate}</strong>. Seeded dates in DB: <strong>${avail}</strong></td></tr>`;
          return;
        }
        targetTbody.innerHTML = picks.map(p => `
          <tr>
            <td>${p.kickoff || 'TBD'}</td>
            <td>${p.league || ''}</td>
            <td><strong>${p.fixture || ''}</strong></td>
            <td>${p.market || ''}</td>
            <td>${p.odds || ''}</td>
            <td>${p.prob || ''}%</td>
            <td><strong>+${String(p.ev || '').replace('+','')}%</strong></td>
            <td>${p.status || 'OPEN'}</td>
          </tr>`).join('');
      }
    } catch(err) {
      console.error('GEM Date Filter Error:', err);
    }
  }

  function wireAllDateInputs(){
    const inputs = Array.from(document.querySelectorAll('input[type="date"]'));
    if(!inputs.length) return;
    const todayStr = formatDateYMD(new Date());

    inputs.forEach(inp => {
      if(inp.dataset.gemBound === '1') return;
      inp.dataset.gemBound = '1';
      if(!inp.value) inp.value = todayStr;

      // Remove any broken inline onchange handler and bind cleanly
      inp.removeAttribute('onchange');
      inp.addEventListener('change', () => applyDateSelection(inp.value));
      inp.addEventListener('input', () => { if(inp.value && inp.value.length === 10) applyDateSelection(inp.value); });
    });

    // Trigger initial sync for the active date value
    applyDateSelection(inputs[0].value || todayStr);
  }

  if(document.readyState === 'loading'){
    document.addEventListener('DOMContentLoaded', wireAllDateInputs);
  } else {
    wireAllDateInputs();
  }
})();
</script>
<!-- GEM UNIVERSAL DATE BINDER END -->
'''

    if '</body>' in raw:
        raw = raw.replace('</body>', universal_js + '\n</body>', 1)
    elif fn == "app.py" and '</html>' in raw:
        raw = raw.replace('</html>', universal_js + '\n</html>', 1)

    if fn == "app.py":
        ast.parse(raw)
    with open(fn, "w", encoding="utf-8") as f:
        f.write(raw)

print("[OK] Bound universal date-filter listener across all <input type='date'> controls")