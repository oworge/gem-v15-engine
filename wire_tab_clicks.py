import ast, re
with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

# 1. Return all 150 audited selections sorted PASS -> WARN -> FAIL
s = re.sub(r'audits\[:\d+\]', 'audits[:150]', s)
s = s.replace(
    'return jsonify({"count":',
    'audits.sort(key=lambda x: {"PASS":0,"WARN":1,"FAIL":2}.get(x.get("verdict","WARN"),1))\n    return jsonify({"count":',
    1
)

# 2. Auto-render selections immediately when ANY tab or verdict pill is clicked
tab_js = '''<script>
(function(){
  async function loadTabPicks(tabName, verdictFilter){
    const res = await fetch('/api/audit_picks?tab=' + encodeURIComponent(tabName || 'all'));
    const data = await res.json();
    let rows = data.audits || [];
    if (verdictFilter) rows = rows.filter(r => r.verdict === verdictFilter);
    let box = document.getElementById('gem-live-tab-results');
    if (!box) {
      box = document.createElement('div');
      box.id = 'gem-live-tab-results';
      box.style.cssText = 'margin:14px 0;padding:14px;background:#0f172a;border:1px solid #334155;border-radius:10px;color:#f8fafc;overflow-x:auto;';
      const anchor = document.getElementById('gem-audit-bar') || document.body;
      anchor.parentNode.insertBefore(box, anchor.nextSibling);
    }
    const badge = v => v==='PASS' ? '✅ PASS' : (v==='WARN' ? '⚠️ WARN' : '⛔ BLOCKED');
    const trs = rows.map(r => `<tr style="border-bottom:1px solid #1e293b;">
      <td style="padding:8px;font-weight:700;">${badge(r.verdict)}</td>
      <td style="padding:8px;">${r.fixture||''}</td>
      <td style="padding:8px;color:#94a3b8;">${r.league||''}</td>
      <td style="padding:8px;color:#38bdf8;">${r.market||''}</td>
      <td style="padding:8px;font-weight:700;">${r.odds||''}</td>
      <td style="padding:8px;">${r.damped_prob||''}%</td>
      <td style="padding:8px;color:#4ade80;">${r.damped_ev>=0?'+':''}${r.damped_ev||0}%</td>
      <td style="padding:8px;font-size:12px;color:#cbd5e1;">${(r.reasons||[]).join('; ')}</td>
    </tr>`).join('');
    box.innerHTML = `<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
      <strong>Showing ${rows.length} Selections — Tab: ${tabName||'All Markets'} ${verdictFilter?'('+verdictFilter+')':''}</strong>
      <div>
        <button onclick="window._gemLoadTab('${tabName||'all'}','PASS')" style="margin-right:6px;padding:4px 10px;background:#14532d;color:#fff;border:none;border-radius:6px;cursor:pointer;">✅ PASS (${data.summary.PASS})</button>
        <button onclick="window._gemLoadTab('${tabName||'all'}','WARN')" style="margin-right:6px;padding:4px 10px;background:#78350f;color:#fff;border:none;border-radius:6px;cursor:pointer;">⚠️ WARN (${data.summary.WARN})</button>
        <button onclick="window._gemLoadTab('${tabName||'all'}','FAIL')" style="margin-right:6px;padding:4px 10px;background:#7f1d1d;color:#fff;border:none;border-radius:6px;cursor:pointer;">⛔ BLOCKED (${data.summary.FAIL})</button>
        <button onclick="window._gemLoadTab('${tabName||'all'}','')" style="padding:4px 10px;background:#334155;color:#fff;border:none;border-radius:6px;cursor:pointer;">All (${data.count})</button>
      </div>
    </div>
    <table style="width:100%;border-collapse:collapse;font-size:13px;text-align:left;">
      <thead><tr style="border-bottom:2px solid #334155;color:#94a3b8;">
        <th style="padding:8px;">Status</th><th style="padding:8px;">Fixture</th><th style="padding:8px;">Country / League</th>
        <th style="padding:8px;">Market</th><th style="padding:8px;">Odds</th><th style="padding:8px;">Damped Prob</th>
        <th style="padding:8px;">Damped EV</th><th style="padding:8px;">Audit Notes</th>
      </tr></thead><tbody>${trs}</tbody></table>`;
  }
  window._gemLoadTab = loadTabPicks;
  document.addEventListener('click', function(e){
    const el = e.target.closest('button, a, [role="tab"], .tab, .nav-link');
    if (!el) return;
    const txt = (el.innerText || el.textContent || '').trim();
    if (/all markets|all picks|over 1\.5|double chance|btts|daily slips|value/i.test(txt)) {
      loadTabPicks(txt, '');
    }
  }, true);
  window.addEventListener('DOMContentLoaded', () => loadTabPicks('All Markets', 'PASS'));
})();
</script></body>'''

assert '</body>' in s, "Closing body tag not found"
s = s.replace('</body>', tab_js, 1)

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Wired interactive tab + PASS/WARN/BLOCKED click rendering into app.py")
