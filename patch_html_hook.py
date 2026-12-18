import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

# Remove any older after_request date hook
s = re.sub(r'\n?# === GEM HTML DATE HOOK START ===.*?# === GEM HTML DATE HOOK END ===\n?', '', s, flags=re.S)

hook_code = r'''
# === GEM HTML DATE HOOK START ===
@app.after_request
def gem_inject_date_binder_html(response):
    try:
        ct = (response.content_type or "").lower()
        if "text/html" in ct and response.status_code == 200:
            html = response.get_data(as_text=True)
            if "GEM UNIVERSAL DATE BINDER START" not in html:
                js = """
<!-- GEM UNIVERSAL DATE BINDER START -->
<script>
(function(){
  function ymd(dt){
    return dt.getFullYear() + '-' + String(dt.getMonth()+1).padStart(2,'0') + '-' + String(dt.getDate()).padStart(2,'0');
  }
  async function applyDateSelection(selectedDate){
    if(!selectedDate) return;
    document.querySelectorAll('input[type="date"]').forEach(inp => { inp.value = selectedDate; });
    try {
      const res = await fetch('/api/picks_by_date?date=' + encodeURIComponent(selectedDate));
      const data = await res.json();
      const picks = data.picks || [];
      const tbodies = Array.from(document.querySelectorAll('table tbody'));
      const targetTbody = tbodies.find(tb => tb.id && /pick|cal|slate|match|bet/i.test(tb.id)) || tbodies[0];

      let statusEl = document.getElementById('gem-cal-live-status');
      if(!statusEl){
        const inp0 = document.querySelector('input[type="date"]');
        if(inp0 && inp0.parentElement){
          statusEl = document.createElement('span');
          statusEl.id = 'gem-cal-live-status';
          statusEl.style.cssText = 'margin-left:10px;font-size:13px;font-weight:600;color:#38bdf8;';
          inp0.parentElement.appendChild(statusEl);
        }
      }
      if(statusEl){
        statusEl.textContent = `Showing ${picks.length} standalone picks for ${selectedDate}`;
      }
      if(targetTbody){
        if(!picks.length){
          const avail = (data.available_dates || []).join(', ') || 'none';
          targetTbody.innerHTML = `<tr><td colspan="8" style="text-align:center;padding:18px;opacity:0.8;">No core standalone picks seeded for <strong>${selectedDate}</strong>. Seeded dates: <strong>${avail}</strong></td></tr>`;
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
    } catch(e) { console.error('GEM Date Filter Error:', e); }
  }
  function wireAllDateInputs(){
    const inputs = Array.from(document.querySelectorAll('input[type="date"]'));
    if(!inputs.length) return;
    const todayStr = ymd(new Date());
    inputs.forEach(inp => {
      if(inp.dataset.gemBound === '1') return;
      inp.dataset.gemBound = '1';
      if(!inp.value) inp.value = todayStr;
      inp.removeAttribute('onchange');
      inp.addEventListener('change', () => applyDateSelection(inp.value));
      inp.addEventListener('input', () => { if(inp.value && inp.value.length === 10) applyDateSelection(inp.value); });
    });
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
"""
                html = html.replace("</body>", js + "\n</body>", 1) if "</body>" in html else (html + "\n" + js)
                response.set_data(html)
    except Exception:
        pass
    return response
# === GEM HTML DATE HOOK END ===
'''

if 'if __name__ == "__main__":' in s:
    s = s.replace('if __name__ == "__main__":', hook_code + '\nif __name__ == "__main__":', 1)
else:
    s = s + "\n" + hook_code

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Added @app.after_request HTML date binder hook to app.py")