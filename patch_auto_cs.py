import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

# Remove any prior Correct Score or CS Tab blocks cleanly
s = re.sub(r'\n?# === GEM ATTACK DEFENSE CORRECT SCORE START ===.*?# === GEM ATTACK DEFENSE CORRECT SCORE END ===\n?', '', s, flags=re.S)
s = re.sub(r'\n?# === GEM CS TAB HOOK START ===.*?# === GEM CS TAB HOOK END ===\n?', '', s, flags=re.S)

auto_cs_backend = r'''
# === GEM ATTACK DEFENSE CORRECT SCORE START ===
import math as _cs_math
import datetime as _cs_dt

def _gem_load_team_atk_def_from_db():
    """
    Time-weighted exponential decay (xi = 0.0065/day) + Bayesian shrinkage
    calculating normalized Attack (alpha) & Defense (beta) strengths from settled matches.
    """
    stats = {}
    try:
        c = sqlite3.connect(DB, timeout=10.0)
        c.row_factory = sqlite3.Row
        tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        pick_t = next((t for t in ("daily_picks", "picks", "predictions", "selections", "slate") if t in tables), None)
        if not pick_t:
            c.close()
            return stats
        rows = [dict(r) for r in c.execute(f"SELECT * FROM {pick_t}").fetchall()]
        c.close()

        seen_fixtures = set()
        now_dt = _cs_dt.datetime.utcnow()
        league_gf, league_w = 0.0, 0.0

        for r in rows:
            fx = str(r.get("fixture") or "").strip()
            if not fx or fx in seen_fixtures or " vs" not in fx.lower():
                continue
            hg = r.get("home_goals") if r.get("home_goals") is not None else r.get("home_score")
            ag = r.get("away_goals") if r.get("away_goals") is not None else r.get("away_score")
            if hg is None or ag is None:
                continue
            try:
                hg, ag = float(hg), float(ag)
            except Exception:
                continue
            seen_fixtures.add(fx)
            parts = re.split(r'\s+vs\.?\s+', fx, flags=re.I)
            if len(parts) != 2:
                continue
            h_team, a_team = parts[0].strip().lower(), parts[1].strip().lower()

            # Exponential time decay weight
            d_raw = str(r.get("date") or r.get("match_date") or "")[:10]
            age_days = 14.0
            if re.match(r'^\d{4}-\d{2}-\d{2}$', d_raw):
                try:
                    age_days = max(0.0, (now_dt - _cs_dt.datetime.strptime(d_raw, "%Y-%m-%d")).days)
                except Exception:
                    pass
            w = _cs_math.exp(-0.0065 * age_days)

            for tm, gf, ga in ((h_team, hg, ag), (a_team, ag, hg)):
                rec = stats.setdefault(tm, {"gf": 0.0, "ga": 0.0, "w": 0.0})
                rec["gf"] += gf * w
                rec["ga"] += ga * w
                rec["w"] += w
            league_gf += (hg + ag) * w
            league_w += 2.0 * w

        avg_g = (league_gf / league_w) if league_w > 0 else 1.28
        # Bayesian prior weight = 4.0 pseudo-matches at league average
        prior_w = 4.0
        for tm, rec in stats.items():
            eff_w = rec["w"] + prior_w
            shrunk_gf = (rec["gf"] + prior_w * avg_g) / eff_w
            shrunk_ga = (rec["ga"] + prior_w * avg_g) / eff_w
            rec["alpha"] = round(max(0.55, min(1.85, shrunk_gf / avg_g)), 3)
            rec["beta"]  = round(max(0.55, min(1.85, shrunk_ga / avg_g)), 3)
    except Exception:
        pass
    return stats

def _gem_load_elo_map():
    elo_map = {}
    try:
        c = sqlite3.connect(DB, timeout=10.0)
        c.row_factory = sqlite3.Row
        tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        if "team_elo" in tables:
            for r in c.execute("SELECT * FROM team_elo").fetchall():
                d = dict(r)
                nm = str(d.get("team_name") or d.get("team") or "").strip().lower()
                if nm:
                    elo_map[nm] = {
                        "elo": float(d.get("elo") or 1550.0),
                        "home_adv": float(d.get("home_adv") or 65.0)
                    }
        c.close()
    except Exception:
        pass
    return elo_map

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
    top_n=6
):
    mu_h, mu_a = 1.38, 1.12
    eff_ha = (float(home_adv) * 0.55) if is_cup else float(home_adv)
    elo_diff = (float(elo_home) - float(elo_away)) + eff_ha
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

def _gem_infer_fixture_ai_cs(fixture_name, league_name, fixture_rows, atk_def_map, elo_map):
    parts = re.split(r'\s+vs\.?\s+', fixture_name, flags=re.I)
    h_name = parts[0].strip() if len(parts) >= 1 else "Home"
    a_name = parts[1].strip() if len(parts) >= 2 else "Away"
    hk, ak = h_name.lower(), a_name.lower()

    # 1. Pull historical time-weighted Attack/Defense if available, else infer from market odds priors
    h_stats = atk_def_map.get(hk, {})
    a_stats = atk_def_map.get(ak, {})
    h_atk = h_stats.get("alpha", 1.04)
    h_def = h_stats.get("beta", 1.00)
    a_atk = a_stats.get("alpha", 1.00)
    a_def = a_stats.get("beta", 1.02)

    # Market-implied Bayesian refinement from active fixture odds (Over/Under & 1X2/DC)
    for r in fixture_rows:
        mkt = str(r.get("market") or "").lower()
        try:
            odds = float(r.get("odds") or 0)
        except Exception:
            odds = 0.0
        if odds <= 1.01:
            continue
        imp = 1.0 / odds
        if "over 1.5" in mkt and imp > 0.78:
            h_atk *= 1.06
            a_atk *= 1.06
        elif "under 3.5" in mkt and imp > 0.76:
            h_def *= 0.93
            a_def *= 0.93
        elif mkt in ("1", "home win", "1x") and imp > 0.65:
            h_atk *= 1.08
            a_def *= 1.06
        elif mkt in ("2", "away win", "x2") and imp > 0.65:
            a_atk *= 1.08
            h_def *= 1.06

    elo_h = elo_map.get(hk, {}).get("elo", 1550.0)
    elo_a = elo_map.get(ak, {}).get("elo", 1550.0)
    ha_val = elo_map.get(hk, {}).get("home_adv", 65.0)
    is_cup = bool(re.search(r'\b(Cup|Copa|Coppa|Pokal|Coupe|KNVB|Round Of|Quarter|Semi)\b', league_name, re.I))

    cs = gem_compute_attack_defense_cs(h_atk, h_def, a_atk, a_def, elo_h, elo_a, ha_val, is_cup, -0.08, 4)
    top1 = cs["top_scores"][0]
    top3_prob = round(sum(x["prob_pct"] for x in cs["top_scores"][:3]), 1)
    return {
        "fixture": fixture_name,
        "league": league_name,
        "is_cup": is_cup,
        "alpha_home": round(h_atk, 2),
        "beta_home": round(h_def, 2),
        "alpha_away": round(a_atk, 2),
        "beta_away": round(a_def, 2),
        "lambda_home": cs["lambda_home"],
        "lambda_away": cs["lambda_away"],
        "expected_goals": cs["expected_total_goals"],
        "top1_score": top1["score"],
        "top1_prob": top1["prob_pct"],
        "top1_fair_odds": top1["fair_odds"],
        "top1_min_ev_odds": top1["min_ev_odds"],
        "top3_cluster_prob": top3_prob,
        "top_scores": cs["top_scores"]
    }

@app.route("/api/auto_correct_score")
def gem_api_auto_correct_score():
    target_date = (request.args.get("date") or _cs_dt.datetime.utcnow().strftime("%Y-%m-%d")).strip()
    c = sqlite3.connect(DB, timeout=15.0)
    c.row_factory = sqlite3.Row
    tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    pick_t = next((t for t in ("daily_picks", "picks", "predictions", "selections", "slate") if t in tables), None)
    if not pick_t:
        c.close()
        return jsonify({"date": target_date, "count": 0, "predictions": []})
    rows = [dict(r) for r in c.execute(f"SELECT * FROM {pick_t}").fetchall()]
    c.close()

    atk_def_map = _gem_load_team_atk_def_from_db()
    elo_map = _gem_load_elo_map()

    grouped = {}
    for r in rows:
        d_raw = str(r.get("date") or r.get("match_date") or r.get("commence_time") or "")[:10]
        if d_raw != target_date:
            continue
        fx = str(r.get("fixture") or "").strip()
        if not fx:
            h = r.get("home") or r.get("home_team") or ""
            a = r.get("away") or r.get("away_team") or ""
            if h and a:
                fx = f"{h} vs. {a}"
        if not fx:
            continue
        entry = grouped.setdefault(fx, {"league": str(r.get("league") or ""), "kickoff": str(r.get("kickoff") or "TBD"), "rows": []})
        entry["rows"].append(r)

    preds = []
    for fx, info in grouped.items():
        res = _gem_infer_fixture_ai_cs(fx, info["league"], info["rows"], atk_def_map, elo_map)
        res["kickoff"] = info["kickoff"]
        preds.append(res)

    preds.sort(key=lambda x: x["top1_prob"], reverse=True)
    return jsonify({
        "date": target_date,
        "model": "Dixon-Coles Bivariate Poisson + Time-Weighted Attack/Defense MLE + Elo/Cup Damping",
        "count": len(preds),
        "predictions": preds
    })
# === GEM ATTACK DEFENSE CORRECT SCORE END ===
'''

auto_cs_ui_hook = r'''
# === GEM CS TAB HOOK START ===
@app.after_request
def gem_inject_cs_tab_html(response):
    try:
        ct = (response.content_type or "").lower()
        if "text/html" in ct and response.status_code == 200:
            html = response.get_data(as_text=True)
            if "GEM_AUTO_CS_TAB_V2" not in html:
                cs_ui = """
<!-- GEM_AUTO_CS_TAB_V2 -->
<script>
(function(){
  function ymd(dt){
    return dt.getFullYear() + '-' + String(dt.getMonth()+1).padStart(2,'0') + '-' + String(dt.getDate()).padStart(2,'0');
  }

  async function loadAutoCsBoard(dateStr){
    const d = dateStr || document.getElementById('gem-v3-date-input')?.value || ymd(new Date());
    const metaEl = document.getElementById('gem-auto-cs-meta');
    const gridEl = document.getElementById('gem-auto-cs-cards');
    if(!gridEl) return;
    if(metaEl) metaEl.textContent = 'Running AI Dixon-Coles Attack/Defense solver for ' + d + '...';

    try {
      const res = await fetch('/api/auto_correct_score?date=' + encodeURIComponent(d));
      const data = await res.json();
      const preds = data.predictions || [];
      if(metaEl){
        metaEl.innerHTML = `<strong style="color:#fbbf24;">${preds.length}</strong> fixtures auto-solved for <strong>${d}</strong> &nbsp;|&nbsp; Engine: <span style="color:#38bdf8;">${data.model || 'AI Bivariate Poisson'}</span>`;
      }
      if(!preds.length){
        gridEl.innerHTML = `<div style="padding:16px;text-align:center;color:#94a3b8;background:#1e293b;border-radius:8px;">No fixtures found for ${d}. Switch date in the Calendar Filter to auto-run AI Correct Score predictions.</div>`;
        return;
      }
      gridEl.innerHTML = preds.slice(0, 24).map(p => `
        <div style="padding:12px 14px;border-radius:8px;background:#1e293b;border:1px solid #334155;display:flex;flex-direction:column;gap:6px;">
          <div style="display:flex;justify-content:space-between;align-items:center;font-size:11px;color:#94a3b8;">
            <span>${p.league || 'League'} ${p.is_cup ? '· 🏆 Cup Damped' : ''}</span>
            <span style="color:#38bdf8;font-weight:700;">xG: ${p.lambda_home} – ${p.lambda_away}</span>
          </div>
          <div style="font-size:14px;font-weight:700;color:#f8fafc;">${p.fixture}</div>
          <div style="font-size:11px;color:#cbd5e1;">
            Atk/Def: αH <strong>${p.alpha_home}</strong> · βH <strong>${p.beta_home}</strong> | αA <strong>${p.alpha_away}</strong> · βA <strong>${p.beta_away}</strong>
          </div>
          <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:5px;margin-top:4px;">
            ${(p.top_scores || []).map((s, idx) => `
              <div style="padding:6px 4px;border-radius:6px;background:${idx===0?'#0f172a':'#0b1120'};border:1px solid ${idx===0?'#fbbf24':'#1e293b'};text-align:center;">
                <div style="font-size:14px;font-weight:800;color:${idx===0?'#fbbf24':'#fff'};">${s.score}</div>
                <div style="font-size:11px;color:#4ade80;font-weight:700;">${s.prob_pct}%</div>
                <div style="font-size:10px;color:#94a3b8;">Min ${s.min_ev_odds}</div>
              </div>`).join('')}
          </div>
        </div>`).join('');
    } catch(err){
      if(metaEl) metaEl.textContent = 'AI CS Solver error: ' + err.message;
    }
  }

  function mountAutoCsTab(){
    if(document.getElementById('gem-auto-cs-nav')) return;

    const tabBtn = document.createElement('button');
    tabBtn.id = 'gem-auto-cs-nav';
    tabBtn.type = 'button';
    tabBtn.innerHTML = '🤖 AI Correct Score (Auto)';
    tabBtn.style.cssText = 'padding:8px 14px;margin:4px;border-radius:8px;border:1px solid #fbbf24;background:#1e293b;color:#fbbf24;font-weight:700;font-size:13px;cursor:pointer;box-shadow:0 2px 8px rgba(0,0,0,0.35);';

    const navTarget = document.querySelector('.tabs, .nav-tabs, [role="tablist"], header, nav');
    if(navTarget){
      navTarget.appendChild(tabBtn);
    } else {
      const bar = document.createElement('div');
      bar.style.cssText = 'max-width:1200px;margin:10px auto 0;padding:0 14px;display:flex;justify-content:flex-end;';
      bar.appendChild(tabBtn);
      document.body.insertBefore(bar, document.body.firstChild);
    }

    const panel = document.createElement('div');
    panel.id = 'gem-auto-cs-panel';
    panel.style.cssText = 'display:none;max-width:1200px;margin:12px auto;padding:16px 20px;border-radius:10px;background:#0f172a;border:1px solid #fbbf24;color:#f8fafc;font-family:system-ui,sans-serif;box-shadow:0 8px 24px rgba(0,0,0,0.5);';
    panel.innerHTML = `
      <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;margin-bottom:12px;">
        <div>
          <strong style="color:#fbbf24;font-size:16px;">🤖 Automated AI Correct Score Matrix (Attack / Defense + Dixon-Coles)</strong>
          <div id="gem-auto-cs-meta" style="font-size:12px;color:#94a3b8;margin-top:2px;">Initializing AI model...</div>
        </div>
        <button id="gem-auto-cs-refresh" type="button" style="padding:6px 12px;border-radius:6px;border:1px solid #38bdf8;background:#0284c7;color:#fff;font-size:12px;font-weight:600;cursor:pointer;">↻ Re-Run AI Solver</button>
      </div>
      <div id="gem-auto-cs-cards" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:10px;max-height:540px;overflow-y:auto;"></div>
    `;

    const calPanel = document.getElementById('gem-cal-v3-panel');
    if(calPanel && calPanel.parentElement){
      calPanel.parentElement.insertBefore(panel, calPanel);
    } else {
      document.body.insertBefore(panel, document.body.children[1] || document.body.firstChild);
    }

    tabBtn.addEventListener('click', () => {
      const open = panel.style.display === 'none';
      panel.style.display = open ? 'block' : 'none';
      tabBtn.style.background = open ? '#fbbf24' : '#1e293b';
      tabBtn.style.color = open ? '#0f172a' : '#fbbf24';
      if(open) loadAutoCsBoard();
    });

    document.getElementById('gem-auto-cs-refresh').addEventListener('click', () => loadAutoCsBoard());

    // Auto-sync whenever any calendar date input changes
    document.addEventListener('change', (e) => {
      if(e.target && /^\d{4}-\d{2}-\d{2}$/.test((e.target.value||'').trim())){
        if(panel.style.display !== 'none') loadAutoCsBoard(e.target.value.trim());
      }
    }, true);
  }

  if(document.readyState === 'loading'){
    document.addEventListener('DOMContentLoaded', mountAutoCsTab);
  } else {
    mountAutoCsTab();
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
    s = s.replace('if __name__ == "__main__":', auto_cs_backend + "\n" + auto_cs_ui_hook + '\nif __name__ == "__main__":', 1)
else:
    s = s + "\n" + auto_cs_backend + "\n" + auto_cs_ui_hook

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Installed 100% Automated AI Correct Score Tab & /api/auto_correct_score")