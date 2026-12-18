import ast, re
with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

# 1. Ensure backend /api/audit_picks handles every tab name cleanly & returns up to 150 sorted rows
old_filt = '        if "btts" in tab_filter and "btts" not in mkt:\n            continue'
new_filt = '''        if "btts" in tab_filter and "btts" not in mkt:
            continue
        if ("match" in tab_filter or "1x2" in tab_filter or "win" in tab_filter) and not any(x in mkt for x in ("home win", "away win", "1x2", "match")):
            continue
        if "slip" in tab_filter and verdict != "PASS":
            continue'''
if old_filt in s and "slip" not in s:
    s = s.replace(old_filt, new_filt, 1)

s = re.sub(r'audits\[:\d+\]', 'audits[:150]', s)

# 2. Upgrade the GEM LIVE TAB AUDITOR frontend block so clicking ANY tab or tab button filters immediately
old_marker = 'GEM LIVE TAB AUDITOR'
assert old_marker in s, "GEM LIVE TAB AUDITOR not found in app.py"

upgrade_script = '''GEM LIVE TAB AUDITOR</span>
  <div id="gem-tab-filter-pills" style="display:inline-flex;flex-wrap:wrap;gap:6px;margin-left:12px;">
    <button type="button" onclick="window._gemAuditSelect('all','')" style="padding:3px 9px;border-radius:6px;border:1px solid #38bdf8;background:#0284c7;color:#fff;font-size:12px;cursor:pointer;">All Picks</button>
    <button type="button" onclick="window._gemAuditSelect('over 1.5','')" style="padding:3px 9px;border-radius:6px;border:1px solid #475569;background:#1e293b;color:#e2e8f0;font-size:12px;cursor:pointer;">Over 1.5 Goals</button>
    <button type="button" onclick="window._gemAuditSelect('double','')" style="padding:3px 9px;border-radius:6px;border:1px solid #475569;background:#1e293b;color:#e2e8f0;font-size:12px;cursor:pointer;">Double Chance</button>
    <button type="button" onclick="window._gemAuditSelect('btts','')" style="padding:3px 9px;border-radius:6px;border:1px solid #475569;background:#1e293b;color:#e2e8f0;font-size:12px;cursor:pointer;">BTTS</button>
    <button type="button" onclick="window._gemAuditSelect('match win','')" style="padding:3px 9px;border-radius:6px;border:1px solid #475569;background:#1e293b;color:#e2e8f0;font-size:12px;cursor:pointer;">Match Winner</button>
    <button type="button" onclick="window._gemAuditSelect('slips','PASS')" style="padding:3px 9px;border-radius:6px;border:1px solid #22c55e;background:#14532d;color:#fff;font-size:12px;cursor:pointer;">PASS Only</button>
  </div>
  <div id="gem-tab-live-table" style="margin-top:10px;max-height:460px;overflow-y:auto;"></div>
  <script>
  window._gemCurTab = 'all';
  window._gemCurVerdict = '';
  window._gemAuditSelect = async function(tab, verdict){
    if (tab !== null && tab !== undefined) window._gemCurTab = tab;
    if (verdict !== null && verdict !== undefined) window._gemCurVerdict = verdict;
    const r = await fetch('/api/audit_picks?tab=' + encodeURIComponent(window._gemCurTab));
    const d = await r.json();
    let rows = d.audits || [];
    if (window._gemCurVerdict) rows = rows.filter(x => x.verdict === window._gemCurVerdict);
    const box = document.getElementById('gem-tab-live-table');
    if (!box) return;
    const icon = v => v==='PASS'?'✅ PASS':(v==='WARN'?'⚠️ WARN':'⛔ BLOCKED');
    const col = v => v==='PASS'?'#4ade80':(v==='WARN'?'#fbbf24':'#f87171');
    box.innerHTML = `<div style="font-size:12px;color:#94a3b8;margin-bottom:6px;">Tab: <b style="color:#fff;">${window._gemCurTab.toUpperCase()}</b> | Showing <b>${rows.length}</b> selections (✅ ${d.summary.PASS} PASS · ⚠️ ${d.summary.WARN} WARN · ⛔ ${d.summary.FAIL} BLOCKED)
      <span style="margin-left:10px;">
        <a href="javascript:void(0)" onclick="window._gemAuditSelect(null,'PASS')" style="color:#4ade80;margin-right:8px;">[Filter PASS]</a>
        <a href="javascript:void(0)" onclick="window._gemAuditSelect(null,'WARN')" style="color:#fbbf24;margin-right:8px;">[Filter WARN]</a>
        <a href="javascript:void(0)" onclick="window._gemAuditSelect(null,'FAIL')" style="color:#f87171;margin-right:8px;">[Filter BLOCKED]</a>
        <a href="javascript:void(0)" onclick="window._gemAuditSelect(null,'')" style="color:#38bdf8;">[Show All]</a>
      </span></div>
      <table style="width:100%;border-collapse:collapse;font-size:12.5px;text-align:left;">
        <thead><tr style="border-bottom:1px solid #334155;color:#94a3b8;">
          <th style="padding:6px;">Verdict</th><th style="padding:6px;">Fixture</th><th style="padding:6px;">Country / League</th>
          <th style="padding:6px;">Market</th><th style="padding:6px;">Odds</th><th style="padding:6px;">Damped Prob</th><th style="padding:6px;">Damped EV</th><th style="padding:6px;">Audit Reason</th>
        </tr></thead>
        <tbody>${rows.map(x=>`<tr style="border-bottom:1px solid #1e293b;">
          <td style="padding:6px;font-weight:700;color:${col(x.verdict)};">${icon(x.verdict)}</td>
          <td style="padding:6px;color:#f8fafc;">${x.fixture||''}</td>
          <td style="padding:6px;color:#94a3b8;">${x.league||''}</td>
          <td style="padding:6px;color:#38bdf8;">${x.market||''}</td>
          <td style="padding:6px;font-weight:700;">${x.odds||''}</td>
          <td style="padding:6px;">${x.damped_prob||''}%</td>
          <td style="padding:6px;color:#4ade80;">${x.damped_ev>=0?'+':''}${x.damped_ev||0}%</td>
          <td style="padding:6px;color:#cbd5e1;">${(x.reasons||[]).join('; ')}</td>
        </tr>`).join('')}</tbody>
      </table>`;
  };
  document.addEventListener('click', function(e){
    const btn = e.target.closest('button, a, [role="tab"], .tab');
    if (!btn || btn.closest('#gem-tab-filter-pills') || btn.closest('#gem-tab-live-table')) return;
    const t = (btn.innerText || btn.textContent || '').trim().toLowerCase();
    if (t.includes('over 1.5')) window._gemAuditSelect('over 1.5', '');
    else if (t.includes('double') || t.includes('1x')) window._gemAuditSelect('double', '');
    else if (t.includes('btts')) window._gemAuditSelect('btts', '');
    else if (t.includes('slip')) window._gemAuditSelect('slips', 'PASS');
    else if (t.includes('all pick') || t.includes('all market')) window._gemAuditSelect('all', '');
  }, true);
  setTimeout(() => window._gemAuditSelect('all', 'PASS'), 400);
  </script><span>'''

s = s.replace(old_marker, upgrade_script, 1)
ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Installed interactive Tab + Verdict filter bar inside GEM LIVE TAB AUDITOR")
