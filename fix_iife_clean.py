import ast
with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

# Locate the exact IIFE block containing ensureAuditBar()
marker = "function ensureAuditBar()"
pos = s.find(marker)
assert pos != -1, "ensureAuditBar not found"

start = s.rfind("(function()", 0, pos)
if start == -1:
    start = pos

end_marker = "})();"
end = s.find(end_marker, pos)
assert end != -1, "Closing })(); not found"
end += len(end_marker)

clean_iife = '''(function() {
  function ensureAuditBar() {
    var bar = document.getElementById('gem-live-audit-bar');
    if (bar) return bar;
    bar = document.createElement('div');
    bar.id = 'gem-live-audit-bar';
    bar.style.cssText = 'background:#0f172a;color:#f8fafc;border-bottom:2px solid #334155;padding:12px 16px;font-family:system-ui,sans-serif;font-size:13px;';
    bar.innerHTML =
      '<div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;">' +
        '<div style="display:flex;flex-wrap:wrap;align-items:center;gap:10px;">' +
          '<span style="font-weight:800;color:#38bdf8;">&#128737; GEM LIVE TAB AUDITOR</span>' +
          '<span id="gem-audit-tab-label" style="background:#1e293b;padding:3px 9px;border-radius:6px;font-weight:700;">Tab: All Picks</span>' +
          '<span id="gem-audit-counts" style="font-weight:700;">Auditing selections...</span>' +
        '</div>' +
        '<div id="gem-tab-pills" style="display:flex;flex-wrap:wrap;gap:6px;">' +
          '<button type="button" data-tab="All Picks" style="padding:4px 10px;border-radius:6px;border:1px solid #38bdf8;background:#0284c7;color:#fff;cursor:pointer;font-size:12px;">All Picks</button>' +
          '<button type="button" data-tab="Over 1.5" style="padding:4px 10px;border-radius:6px;border:1px solid #475569;background:#1e293b;color:#e2e8f0;cursor:pointer;font-size:12px;">Over 1.5</button>' +
          '<button type="button" data-tab="Double Chance" style="padding:4px 10px;border-radius:6px;border:1px solid #475569;background:#1e293b;color:#e2e8f0;cursor:pointer;font-size:12px;">Double Chance</button>' +
          '<button type="button" data-tab="BTTS" style="padding:4px 10px;border-radius:6px;border:1px solid #475569;background:#1e293b;color:#e2e8f0;cursor:pointer;font-size:12px;">BTTS</button>' +
          '<button type="button" data-tab="Match Winner" style="padding:4px 10px;border-radius:6px;border:1px solid #475569;background:#1e293b;color:#e2e8f0;cursor:pointer;font-size:12px;">Match Winner</button>' +
        '</div>' +
      '</div>' +
      '<div id="gem-verdict-pills" style="margin-top:8px;display:flex;flex-wrap:wrap;gap:6px;align-items:center;">' +
        '<span style="color:#94a3b8;font-size:12px;">Filter Status:</span>' +
        '<button type="button" data-verdict="PASS" style="padding:3px 9px;border-radius:6px;border:1px solid #22c55e;background:#14532d;color:#fff;cursor:pointer;font-size:12px;">&#9989; PASS Only</button>' +
        '<button type="button" data-verdict="WARN" style="padding:3px 9px;border-radius:6px;border:1px solid #f59e0b;background:#78350f;color:#fff;cursor:pointer;font-size:12px;">&#9888;&#65039; WARN Only</button>' +
        '<button type="button" data-verdict="FAIL" style="padding:3px 9px;border-radius:6px;border:1px solid #ef4444;background:#7f1d1d;color:#fff;cursor:pointer;font-size:12px;">&#9940; BLOCKED Only</button>' +
        '<button type="button" data-verdict="" style="padding:3px 9px;border-radius:6px;border:1px solid #64748b;background:#334155;color:#fff;cursor:pointer;font-size:12px;">Show All</button>' +
      '</div>' +
      '<div id="gem-audit-drawer" style="display:block;margin-top:10px;max-height:460px;overflow-y:auto;border-top:1px solid #1e293b;padding-top:8px;"></div>';
    document.body.insertBefore(bar, document.body.firstChild);
    window._gemActiveTab = 'All Picks';
    window._gemActiveVerdict = 'PASS';
    bar.querySelectorAll('#gem-tab-pills button').forEach(function(b) {
      b.addEventListener('click', function() {
        window._gemActiveTab = b.getAttribute('data-tab');
        runTabAudit(window._gemActiveTab, window._gemActiveVerdict);
      });
    });
    bar.querySelectorAll('#gem-verdict-pills button').forEach(function(b) {
      b.addEventListener('click', function() {
        window._gemActiveVerdict = b.getAttribute('data-verdict');
        runTabAudit(window._gemActiveTab, window._gemActiveVerdict);
      });
    });
    return bar;
  }

  async function runTabAudit(tabName, verdictFilter) {
    ensureAuditBar();
    var activeTab = (tabName || window._gemActiveTab || 'All Picks').trim();
    var activeVerdict = (verdictFilter !== undefined) ? verdictFilter : (window._gemActiveVerdict || '');
    window._gemActiveTab = activeTab;
    window._gemActiveVerdict = activeVerdict;
    var dateInput = document.querySelector('input[type="date"]');
    var dateVal = dateInput ? (dateInput.value || '') : '';
    document.getElementById('gem-audit-tab-label').textContent = 'Tab: ' + activeTab + (activeVerdict ? ' [' + activeVerdict + ']' : '');
    try {
      var q = new URLSearchParams({ tab: activeTab, date: dateVal });
      var res = await fetch('/api/audit_picks?' + q.toString());
      var data = await res.json();
      var st = data.summary || { PASS: 0, WARN: 0, FAIL: 0 };
      document.getElementById('gem-audit-counts').innerHTML =
        '&#9989; ' + st.PASS + ' PASS &nbsp;|&nbsp; &#9888;&#65039; ' + st.WARN + ' WARN &nbsp;|&nbsp; &#9940; ' + st.FAIL + ' BLOCKED &nbsp;(' + data.count + ' picks audited)';
      var audits = data.audits || [];
      if (activeVerdict) {
        audits = audits.filter(function(a) { return a.verdict === activeVerdict; });
      }
      var dr = document.getElementById('gem-audit-drawer');
      if (!audits.length) {
        dr.innerHTML = '<div style="padding:10px;color:#94a3b8;">No selections match this tab and status filter.</div>';
        return;
      }
      var rowsHtml = audits.map(function(a) {
        var col = a.verdict === 'PASS' ? '#4ade80' : (a.verdict === 'WARN' ? '#fbbf24' : '#f87171');
        var evStr = (a.damped_ev >= 0 ? '+' : '') + a.damped_ev + '%';
        return '<tr style="border-bottom:1px solid #1e293b;">' +
          '<td style="padding:6px;font-weight:700;color:' + col + ';">' + a.verdict + '</td>' +
          '<td style="padding:6px;"><b>' + (a.fixture || '') + '</b><br><span style="font-size:11px;color:#94a3b8;">' + (a.league || '') + '</span></td>' +
          '<td style="padding:6px;color:#38bdf8;">' + (a.market || '') + '</td>' +
          '<td style="padding:6px;font-weight:700;">' + (a.odds || '') + '</td>' +
          '<td style="padding:6px;">' + (a.damped_prob || '') + '% (' + evStr + ')</td>' +
          '<td style="padding:6px;font-size:12px;color:#cbd5e1;">' + (a.reasons || []).join(' &middot; ') + '</td>' +
        '</tr>';
      }).join('');
      dr.innerHTML = '<table style="width:100%;border-collapse:collapse;text-align:left;font-size:12.5px;">' +
        '<thead><tr style="border-bottom:1px solid #334155;color:#94a3b8;">' +
          '<th style="padding:6px;">Verdict</th><th style="padding:6px;">Fixture</th><th style="padding:6px;">Market</th>' +
          '<th style="padding:6px;">Odds</th><th style="padding:6px;">Damped Prob / EV</th><th style="padding:6px;">Engine Audit Notes</th>' +
        '</tr></thead><tbody>' + rowsHtml + '</tbody></table>';
    } catch (err) {
      document.getElementById('gem-audit-counts').textContent = 'Audit error: ' + err.message;
    }
  }

  document.addEventListener('click', function(e) {
    var tabEl = e.target && e.target.closest('button, [role="tab"], .tab, .nav-link, a');
    if (!tabEl || tabEl.closest('#gem-live-audit-bar')) return;
    var label = (tabEl.textContent || '').trim();
    if (label && label.length <= 45 && /all|over|double|1x|btts|match|win|slip/i.test(label)) {
      setTimeout(function() { runTabAudit(label, window._gemActiveVerdict); }, 120);
    }
  }, true);

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function() { runTabAudit('All Picks', 'PASS'); });
  } else {
    runTabAudit('All Picks', 'PASS');
  }
})();'''

s = s[:start] + clean_iife + s[end:]
ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Replaced full IIFE cleanly from (function() to })();")
