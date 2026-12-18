import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

# Clean any prior Correct Score backend or tab blocks so script is 100% idempotent
s = re.sub(r'\n?# === GEM ATTACK DEFENSE CORRECT SCORE START ===.*?# === GEM ATTACK DEFENSE CORRECT SCORE END ===\n?', '', s, flags=re.S)
s = re.sub(r'\n?# === GEM CS TAB HOOK START ===.*?# === GEM CS TAB HOOK END ===\n?', '', s, flags=re.S)

cs_backend = r'''
# === GEM ATTACK DEFENSE CORRECT SCORE START ===
import math as _cs_math

def gem_compute_attack_defense_cs(
    home_attack=1.05,
    home_defense=1.00,
    away_attack=1.00,
    away_defense=1.00,
    elo_home=1550.0,
    elo_away=1550.0,
    home_adv=65.0,
    is_cup=False,
    rho=-0.08,
    top_n=8
):
    mu_h, mu_a = 1.38, 1.12
    eff_ha = (home_adv * 0.55) if is_cup else home_adv
    elo_diff = (float(elo_home) - float(elo_away)) + float(eff_ha)
    elo_mult_h = 10.0 ** (elo_diff / 800.0)
    elo_mult_a = 10.0 ** (-elo_diff / 800.0)

    lam_h = max(0.22, min(4.20, mu_h * float(home_attack) * float(away_defense) * elo_mult_h))
    lam_a = max(0.20, min(3.80, mu_a * float(away_attack) * float(home_defense) * elo_mult_a))

    if is_cup:
        if lam_h > lam_a * 1.45:
            lam_h *= 0.88
        elif lam_a > lam_h * 1.45:
            lam_a *= 0.88

    def _pois(k, lam):
        return (lam ** k) * _cs_math.exp(-lam) / _cs_math.factorial(k)

    matrix = []
    total_p = 0.0
    for i in range(6):
        for j in range(6):
            p = _pois(i, lam_h) * _pois(j, lam_a)
            if i == 0 and j == 0:
                p *= max(0.1, 1.0 - (lam_h * lam_a * rho))
            elif i == 0 and j == 1:
                p *= max(0.1, 1.0 + (lam_h * rho))
            elif i == 1 and j == 0:
                p *= max(0.1, 1.0 + (lam_a * rho))
            elif i == 1 and j == 1:
                p *= max(0.1, 1.0 - rho)
            total_p += p
            matrix.append((i, j, p))

    scored = []
    for i, j, p in matrix:
        prob = p / total_p if total_p > 0 else 0.0
        scored.append({
            "score": f"{i}-{j}",
            "home_goals": i,
            "away_goals": j,
            "prob_pct": round(prob * 100.0, 2),
            "fair_odds": round(1.0 / prob, 2) if prob > 0.005 else 999.0,
            "min_ev_odds": round(1.05 / prob, 2) if prob > 0.005 else 999.0
        })

    scored.sort(key=lambda x: x["prob_pct"], reverse=True)
    return {
        "lambda_home": round(lam_h, 3),
        "lambda_away": round(lam_a, 3),
        "expected_total_goals": round(lam_h + lam_a, 2),
        "top_scores": scored[:top_n]
    }

def _gem_infer_row_cs(row_dict):
    h_atk = float(row_dict.get("home_attack") or row_dict.get("xg_home") or 1.08)
    h_def = float(row_dict.get("home_defense") or row_dict.get("xga_home") or 0.98)
    a_atk = float(row_dict.get("away_attack") or row_dict.get("xg_away") or 1.02)
    a_def = float(row_dict.get("away_defense") or row_dict.get("xga_away") or 1.02)
    elo_h = float(row_dict.get("elo_home") or 1550.0)
    elo_a = float(row_dict.get("elo_away") or 1550.0)
    comp = str(row_dict.get("league") or row_dict.get("competition") or "")
    is_cup = bool(re.search(r'\b(Cup|Copa|Coppa|Pokal|Coupe|KNVB|Round Of|Quarter|Semi)\b', comp, re.I))
    return gem_compute_attack_defense_cs(h_atk, h_def, a_atk, a_def, elo_h, elo_a, 65.0, is_cup, -0.08, 3)

@app.route("/api/correct_score")
def gem_api_correct_score():
    h_atk = float(request.args.get("home_attack", 1.10))
    h_def = float(request.args.get("home_defense", 0.96))
    a_atk = float(request.args.get("away_attack", 1.04))
    a_def = float(request.args.get("away_defense", 1.02))
    elo_h = float(request.args.get("elo_home", 1550.0))
    elo_a = float(request.args.get("elo_away", 1550.0))
    is_cup = request.args.get("is_cup", "0").strip() == "1"
    return jsonify(gem_compute_attack_defense_cs(h_atk, h_def, a_atk, a_def, elo_h, elo_a, 65.0, is_cup, -0.08, 8))
# === GEM ATTACK DEFENSE CORRECT SCORE END ===
'''

# Enrich /api/picks_by_date rows with cs_top3 if not already present
if 'matched.append(r)' in s and 'r["cs_top3"]' not in s:
    s = s.replace(
        '        matched.append(r)',
        '        _cs = _gem_infer_row_cs(r)\n        r["xg_proj"] = f"{_cs[\'lambda_home\']:.2f}-{_cs[\'lambda_away\']:.2f}"\n        r["cs_top3"] = " | ".join([f"{x[\'score\']} ({x[\'prob_pct\']}%)" for x in _cs["top_scores"]])\n        matched.append(r)',
        1
    )

# Inject visible "CS (Attack/Defense)" tab & interactive drawer into every HTML response
cs_tab_hook = r'''
# === GEM CS TAB HOOK START ===
@app.after_request
def gem_inject_cs_tab_html(response):
    try:
        ct = (response.content_type or "").lower()
        if "text/html" in ct and response.status_code == 200:
            html = response.get_data(as_text=True)
            if "GEM_CS_TAB_V1_ACTIVE" not in html:
                cs_ui = """
<!-- GEM_CS_TAB_V1_ACTIVE -->
<script>
(function(){
  function mountCsTab(){
    if(document.getElementById('gem-cs-tab-bar')) return;

    // 1. Add prominent CS tab button to existing tab bar or top header
    const tabBtn = document.createElement('button');
    tabBtn.id = 'gem-cs-nav-tab';
    tabBtn.type = 'button';
    tabBtn.innerHTML = '🎯 Correct Score (Atk/Def)';
    tabBtn.style.cssText = 'padding:8px 14px;margin:4px;border-radius:8px;border:1px solid #f59e0b;background:#1e293b;color:#fbbf24;font-weight:700;font-size:13px;cursor:pointer;box-shadow:0 2px 8px rgba(0,0,0,0.3);';

    const existingTabBar = document.querySelector('.tabs, .nav-tabs, [role="tablist"], header, nav');
    if(existingTabBar){
      existingTabBar.appendChild(tabBtn);
    } else {
      const wrap = document.createElement('div');
      wrap.id = 'gem-cs-tab-bar';
      wrap.style.cssText = 'max-width:1200px;margin:10px auto 0;padding:0 14px;display:flex;justify-content:flex-end;';
      wrap.appendChild(tabBtn);
      document.body.insertBefore(wrap, document.body.firstChild);
    }

    // 2. Build interactive Attack/Defense Correct Score Panel
    const panel = document.createElement('div');
    panel.id = 'gem-cs-panel';
    panel.style.cssText = 'display:none;max-width:1200px;margin:12px auto;padding:16px 20px;border-radius:10px;background:#0f172a;border:1px solid #f59e0b;color:#f8fafc;font-family:system-ui,sans-serif;box-shadow:0 6px 18px rgba(0,0,0,0.45);';
    panel.innerHTML = `
      <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px;">
        <div>
          <strong style="color:#fbbf24;font-size:16px;">🎯 GEM V15 Attack vs. Defense Bivariate Poisson Correct Score Engine</strong>
          <div style="font-size:12px;color:#94a3b8;">Dixon-Coles low-score correlation + Elo differential + Dynamic Home Advantage + Cup damping</div>
        </div>
        <select id="gem-cs-preset" style="padding:6px 10px;border-radius:6px;background:#1e293b;color:#fff;border:1px solid #475569;font-size:13px;">
          <option value="0.86,1.28,1.24,0.88,1490,1575,0">Barnsley vs MK Dons (19:45 GMT)</option>
          <option value="1.14,1.16,1.22,1.08,1510,1525,0">Doncaster vs Oxford Utd (19:45 GMT)</option>
          <option value="0.78,1.42,1.32,0.82,1430,1640,1">Zamora CF vs Real Betis (18:00 GMT · Cup)</option>
          <option value="1.08,0.84,0.94,0.88,1635,1585,1">Napoli vs Fiorentina (20:00 GMT · Cup)</option>
        </select>
      </div>
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px;margin-bottom:14px;background:#1e293b;padding:12px;border-radius:8px;">
        <label style="font-size:12px;">Home Attack (αH): <strong id="lbl-ha" style="color:#38bdf8;">0.86</strong><br><input id="in-ha" type="range" min="0.55" max="1.80" step="0.02" value="0.86" style="width:100%;"></label>
        <label style="font-size:12px;">Home Defense Weak (βH): <strong id="lbl-hd" style="color:#f87171;">1.28</strong><br><input id="in-hd" type="range" min="0.55" max="1.80" step="0.02" value="1.28" style="width:100%;"></label>
        <label style="font-size:12px;">Away Attack (αA): <strong id="lbl-aa" style="color:#38bdf8;">1.24</strong><br><input id="in-aa" type="range" min="0.55" max="1.80" step="0.02" value="1.24" style="width:100%;"></label>
        <label style="font-size:12px;">Away Defense Weak (βA): <strong id="lbl-ad" style="color:#f87171;">0.88</strong><br><input id="in-ad" type="range" min="0.55" max="1.80" step="0.02" value="0.88" style="width:100%;"></label>
      </div>
      <div id="gem-cs-xg-bar" style="margin-bottom:10px;font-size:13px;color:#e2e8f0;"></div>
      <div id="gem-cs-grid" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px;"></div>
    `;

    const calPanel = document.getElementById('gem-cal-v3-panel');
    if(calPanel && calPanel.parentElement){
      calPanel.parentElement.insertBefore(panel, calPanel);
    } else {
      document.body.insertBefore(panel, document.body.children[1] || document.body.firstChild);
    }

    async function refreshCs(){
      const ha = document.getElementById('in-ha').value;
      const hd = document.getElementById('in-hd').value;
      const aa = document.getElementById('in-aa').value;
      const ad = document.getElementById('in-ad').value;
      document.getElementById('lbl-ha').textContent = ha;
      document.getElementById('lbl-hd').textContent = hd;
      document.getElementById('lbl-aa').textContent = aa;
      document.getElementById('lbl-ad').textContent = ad;

      const presetParts = document.getElementById('gem-cs-preset').value.split(',');
      const eloH = presetParts[4] || 1550;
      const eloA = presetParts[5] || 1550;
      const isCup = presetParts[6] || 0;

      const res = await fetch(`/api/correct_score?home_attack=${ha}&home_defense=${hd}&away_attack=${aa}&away_defense=${ad}&elo_home=${eloH}&elo_away=${eloA}&is_cup=${isCup}`);
      const d = await res.json();
      document.getElementById('gem-cs-xg-bar').innerHTML =
        `Projected xG: <strong style="color:#38bdf8;">Home ${d.lambda_home}</strong> — <strong style="color:#fbbf24;">Away ${d.lambda_away}</strong> &nbsp;|&nbsp; Expected Total Goals: <strong>${d.expected_total_goals}</strong>`;
      document.getElementById('gem-cs-grid').innerHTML = (d.top_scores || []).map((s, idx) => `
        <div style="padding:10px;border-radius:8px;background:#1e293b;border:1px solid ${idx===0?'#fbbf24':'#334155'};text-align:center;">
          <div style="font-size:18px;font-weight:800;color:#fff;">${s.score}</div>
          <div style="font-size:13px;color:#4ade80;font-weight:700;">${s.prob_pct}%</div>
          <div style="font-size:11px;color:#94a3b8;">Fair: ${s.fair_odds} | +5% EV: ${s.min_ev_odds}</div>
        </div>`).join('');
    }

    tabBtn.addEventListener('click', () => {
      const open = panel.style.display === 'none';
      panel.style.display = open ? 'block' : 'none';
      tabBtn.style.background = open ? '#f59e0b' : '#1e293b';
      tabBtn.style.color = open ? '#0f172a' : '#fbbf24';
      if(open) refreshCs();
    });

    document.getElementById('gem-cs-preset').addEventListener('change', (e) => {
      const p = e.target.value.split(',');
      document.getElementById('in-ha').value = p[0];
      document.getElementById('in-hd').value = p[1];
      document.getElementById('in-aa').value = p[2];
      document.getElementById('in-ad').value = p[3];
      refreshCs();
    });

    ['in-ha','in-hd','in-aa','in-ad'].forEach(id => {
      document.getElementById(id).addEventListener('input', refreshCs);
    });
  }

  if(document.readyState === 'loading'){
    document.addEventListener('DOMContentLoaded', mountCsTab);
  } else {
    mountCsTab();
  }
})();
</script>
"""
                html = html.replace("</body>", cs_ui + "\n</body>", 1) if "</body>" in html else (html + "\n" + cs_ui)
                response.set_data(html)
    except Exception:
        pass
    return response
# === GEM CS TAB HOOK END ===
'''

if 'if __name__ == "__main__":' in s:
    s = s.replace('if __name__ == "__main__":', cs_backend + "\n" + cs_tab_hook + '\nif __name__ == "__main__":', 1)
else:
    s = s + "\n" + cs_backend + "\n" + cs_tab_hook

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Added 🎯 Correct Score (Atk/Def) tab & /api/correct_score to app.py")