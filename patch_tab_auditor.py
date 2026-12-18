import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

# Remove any prior Tab Auditor block so script is 100% idempotent
s = re.sub(r'\n?# === GEM ALL TABS AUDITOR START ===.*?# === GEM ALL TABS AUDITOR END ===\n?', '', s, flags=re.S)

auditor_code = r'''
# === GEM ALL TABS AUDITOR START ===
def _gem_audit_single_pick(row, elo_map, league_counts, is_midweek=True):
    fx = str(row.get("fixture") or row.get("match") or "").strip()
    lg = str(row.get("league") or row.get("competition") or "").strip()
    mkt = str(row.get("market") or row.get("selection") or row.get("bet") or "").strip()
    try:
        odds = float(row.get("odds") or 0)
    except Exception:
        odds = 0.0
    try:
        prob = float(str(row.get("prob") or row.get("model_prob") or 0).replace("%", ""))
    except Exception:
        prob = 0.0

    flags = []
    verdict = "PASS"

    # 1. Hard Market Blacklist Check
    if re.search(r'(\b1H\b|\b2H\b|1st\s*Half|2nd\s*Half|\bAH\b|Asian\s*Handicap|\+|&)', mkt, re.I):
        flags.append("BLOCKED MARKET (1H/2H, AH, or Combined)")
        verdict = "FAIL"

    # 2. Cup & Midweek Damping Check
    is_cup = bool(re.search(r'\b(Cup|Copa|Coppa|Pokal|Coupe|KNVB|EFL Cup|Trophy|Round Of|Quarter|Semi)\b', lg, re.I))
    damp = 0.78 if is_cup else (0.90 if is_midweek else 1.00)
    damped_prob = round(prob * (0.94 if (is_midweek and "over 1.5" in mkt.lower()) else 1.0), 1)
    damped_ev = round(((damped_prob / 100.0) * odds - 1.0) * 100.0, 2) if (odds > 1.0 and damped_prob > 0) else 0.0

    if "over 1.5" in mkt.lower() and damped_prob > 0 and damped_prob < 82.0:
        flags.append(f"Midweek Goal Floor Risk (Damped Prob {damped_prob}% < 82%)")
        if verdict == "PASS":
            verdict = "WARN"

    # 3. Cold-Start Elo Check on Away X2 / 1X2
    parts = re.split(r'\s+vs\.?\s+', fx, flags=re.I)
    if len(parts) == 2 and re.search(r'(\bX2\b|\b2\b|Away)', mkt, re.I):
        away_k = parts[1].strip().lower()
        elo_info = elo_map.get(away_k, {})
        matches_played = int(elo_info.get("matches", 0) or 0)
        if matches_played < 5:
            flags.append(f"Cold-Start Elo ({matches_played}/5 settled matches for {parts[1].strip()})")
            if verdict == "PASS":
                verdict = "WARN"

    # 4. Cross-League Stacking Check
    if lg and league_counts.get(lg, 0) > 2:
        flags.append(f"League Concentration ({league_counts[lg]} picks in {lg})")
        if verdict == "PASS":
            verdict = "WARN"

    # 5. Negative Damped EV Check
    if odds > 1.0 and damped_prob > 0 and damped_ev < 2.0:
        flags.append(f"Low Damped EV ({damped_ev:+.1f}%)")
        if verdict == "PASS":
            verdict = "WARN"

    return {
        "fixture": fx,
        "league": lg,
        "market": mkt,
        "odds": odds,
        "raw_prob": prob,
        "damped_prob": damped_prob,
        "damped_ev": damped_ev,
        "damping_factor": damp,
        "verdict": verdict,
        "reasons": flags if flags else ["Passes all GEM V15 & V4.0 guardrails"]
    }

@app.route("/api/audit_picks")
def gem_api_audit_picks():
    target_date = (request.args.get("date") or "").strip()
    tab_filter = (request.args.get("tab") or "all").strip().lower()

    c = sqlite3.connect(DB, timeout=15.0)
    c.row_factory = sqlite3.Row
    tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    pick_t = next((t for t in ("daily_picks", "picks", "predictions", "selections", "slate") if t in tables), None)
    if not pick_t:
        c.close()
        return jsonify({"count": 0, "summary": {"PASS": 0, "WARN": 0, "FAIL": 0}, "audits": []})

    rows = [dict(r) for r in c.execute(f"SELECT * FROM {pick_t}").fetchall()]
    elo_map = {}
    if "team_elo" in tables:
        for r in c.execute("SELECT * FROM team_elo").fetchall():
            d = dict(r)
            nm = str(d.get("team_name") or d.get("team") or "").strip().lower()
            if nm:
                elo_map[nm] = {"elo": float(d.get("elo") or 1550.0), "matches": int(d.get("matches") or d.get("games") or 0)}
    c.close()

    # Filter by date if specified, else latest available date
    filtered = []
    for r in rows:
        d_raw = str(r.get("date") or r.get("match_date") or r.get("commence_time") or "")
        if target_date and target_date not in d_raw:
            continue
        mkt = str(r.get("market") or "").lower()
        if "over 1.5" in tab_filter and "over 1.5" not in mkt:
            continue
        if ("double" in tab_filter or "dc" in tab_filter) and not any(x in mkt for x in ("1x", "x2", "double")):
            continue
        if "btts" in tab_filter and "btts" not in mkt:
            continue
        filtered.append(r)

    if not filtered and rows:
        filtered = rows[:120]

    league_counts = {}
    for r in filtered:
        lg = str(r.get("league") or r.get("competition") or "").strip()
        if lg:
            league_counts[lg] = league_counts.get(lg, 0) + 1

    audits = [_gem_audit_single_pick(r, elo_map, league_counts, is_midweek=True) for r in filtered[:150]]
    summary = {
        "PASS": sum(1 for a in audits if a["verdict"] == "PASS"),
        "WARN": sum(1 for a in audits if a["verdict"] == "WARN"),
        "FAIL": sum(1 for a in audits if a["verdict"] == "FAIL"),
    }
    return jsonify({
        "tab": tab_filter,
        "date": target_date or "active_slate",
        "count": len(audits),
        "summary": summary,
        "audits": audits
    })

@app.after_request
def gem_inject_all_tabs_auditor_ui(response):
    try:
        ct = (response.content_type or "").lower()
        if "text/html" in ct and response.status_code == 200:
            html = response.get_data(as_text=True)
            if "GEM_ALL_TABS_AUDITOR_V1" not in html:
                audit_js = """
<!-- GEM_ALL_TABS_AUDITOR_V1 -->
<script>
(function(){
  function ensureAuditBar(){
    let bar = document.getElementById('gem-live-audit-bar');
    if(bar) return bar;

    bar = document.createElement('div');
    bar.id = 'gem-live-audit-bar';
    bar.style.cssText = 'max-width:1200px;margin:10px auto;padding:10px 16px;border-radius:10px;background:#0b1324;border:1px solid #10b981;color:#f8fafc;font-family:system-ui,sans-serif;box-shadow:0 4px 14px rgba(0,0,0,0.35);';
    bar.innerHTML = `
      <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;">
        <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
          <span style="font-weight:800;color:#10b981;font-size:13px;">🛡️ GEM LIVE TAB AUDITOR</span>
          <span id="gem-audit-tab-label" style="font-size:12px;padding:2px 8px;border-radius:6px;background:#1e293b;color:#38bdf8;font-weight:600;">Tab: All Picks</span>
          <span id="gem-audit-counts" style="font-size:13px;color:#e2e8f0;">Auditing selections...</span>
        </div>
        <div style="display:flex;gap:8px;align-items:center;">
          <button id="gem-audit-toggle-btn" type="button" style="padding:5px 11px;border-radius:6px;border:1px solid #10b981;background:#064e3b;color:#ecfdf5;font-size:12px;font-weight:700;cursor:pointer;">Inspect Audit Details ▼</button>
        </div>
      </div>
      <div id="gem-audit-drawer" style="display:none;margin-top:10px;overflow-x:auto;max-height:340px;overflow-y:auto;border-top:1px solid #1e293b;padding-top:8px;"></div>
    `;

    document.body.insertBefore(bar, document.body.firstChild);

    document.getElementById('gem-audit-toggle-btn').addEventListener('click', () => {
      const dr = document.getElementById('gem-audit-drawer');
      const btn = document.getElementById('gem-audit-toggle-btn');
      const open = dr.style.display === 'none';
      dr.style.display = open ? 'block' : 'none';
      btn.textContent = open ? 'Hide Audit Details ▲' : 'Inspect Audit Details ▼';
    });
    return bar;
  }

  async function runTabAudit(tabName){
    ensureAuditBar();
    const activeTab = (tabName || 'All Picks').trim();
    const dateVal = document.querySelector('input[type="date"]')?.value || '';
    document.getElementById('gem-audit-tab-label').textContent = 'Tab: ' + activeTab;

    try {
      const q = new URLSearchParams({ tab: activeTab, date: dateVal });
      const res = await fetch('/api/audit_picks?' + q.toString());
      const data = await res.json();
      const s = data.summary || { PASS: 0, WARN: 0, FAIL: 0 };

      document.getElementById('gem-audit-counts').innerHTML =
        `<strong style="color:#4ade80;">✅ ${s.PASS} PASS</strong> &nbsp;|&nbsp; ` +
        `<strong style="color:#fbbf24;">⚠️ ${s.WARN} WARN</strong> &nbsp;|&nbsp; ` +
        `<strong style="color:#f87171;">⛔ ${s.FAIL} BLOCKED</strong> &nbsp;` +
        `<span style="font-size:11px;color:#94a3b8;">(${data.count} picks audited)</span>`;

      const audits = data.audits || [];
      const dr = document.getElementById('gem-audit-drawer');
      if(!audits.length){
        dr.innerHTML = '<div style="padding:10px;color:#94a3b8;font-size:12px;">No picks found for this tab/date filter.</div>';
        return;
      }
      dr.innerHTML = `
        <table style="width:100%;border-collapse:collapse;font-size:12px;text-align:left;">
          <thead>
            <tr style="border-bottom:1px solid #334155;color:#94a3b8;">
              <th style="padding:5px 8px;">Verdict</th>
              <th style="padding:5px 8px;">Fixture</th>
              <th style="padding:5px 8px;">Market</th>
              <th style="padding:5px 8px;">Odds</th>
              <th style="padding:5px 8px;">Damped Prob / EV</th>
              <th style="padding:5px 8px;">Engine Audit Notes</th>
            </tr>
          </thead>
          <tbody>
            ${audits.slice(0, 60).map(a => {
              const badgeColor = a.verdict === 'PASS' ? '#4ade80' : (a.verdict === 'WARN' ? '#fbbf24' : '#f87171');
              return `<tr style="border-bottom:1px solid #1e293b;">
                <td style="padding:5px 8px;font-weight:800;color:${badgeColor};">${a.verdict}</td>
                <td style="padding:5px 8px;"><strong>${a.fixture}</strong><br><span style="font-size:10px;color:#94a3b8;">${a.league}</span></td>
                <td style="padding:5px 8px;color:#38bdf8;">${a.market}</td>
                <td style="padding:5px 8px;">${a.odds}</td>
                <td style="padding:5px 8px;">${a.damped_prob}% (${a.damped_ev >= 0 ? '+' : ''}${a.damped_ev}%)</td>
                <td style="padding:5px 8px;color:#cbd5e1;">${(a.reasons || []).join(' · ')}</td>
              </tr>`;
            }).join('')}
          </tbody>
        </table>`;
    } catch(err){
      document.getElementById('gem-audit-counts').textContent = 'Audit error: ' + err.message;
    }
  }

  // Automatically trigger audit whenever ANY tab button, nav link, or date selector is clicked/changed
  document.addEventListener('click', function(e){
    const tabEl = e.target && e.target.closest('button, [role="tab"], .tab, .nav-link, a');
    if(!tabEl || tabEl.closest('#gem-live-audit-bar')) return;
    const label = (tabEl.textContent || '').trim();
    if(label && label.length <= 45){
      setTimeout(() => runTabAudit(label), 120);
    }
  }, true);

  document.addEventListener('change', function(e){
    if(e.target && (e.target.type === 'date' || e.target.tagName === 'SELECT')){
      const currentLabel = document.getElementById('gem-audit-tab-label')?.textContent?.replace('Tab: ', '') || 'All Picks';
      setTimeout(() => runTabAudit(currentLabel), 120);
    }
  }, true);

  if(document.readyState === 'loading'){
    document.addEventListener('DOMContentLoaded', () => runTabAudit('All Picks'));
  } else {
    runTabAudit('All Picks');
  }
})();
</script>
"""
                html = html.replace("</body>", audit_js + "\n</body>", 1) if "</body>" in html else (html + "\n" + audit_js)
                response.set_data(html)
    except Exception:
        pass
    return response
# === GEM ALL TABS AUDITOR END ===
'''

if 'if __name__ == "__main__":' in s:
    s = s.replace('if __name__ == "__main__":', auditor_code + '\nif __name__ == "__main__":', 1)
else:
    s = s + "\n" + auditor_code

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Injected All-Tabs Live Auditor & /api/audit_picks into app.py")