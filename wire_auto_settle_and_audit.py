from pathlib import Path

p2 = Path("part2_ui.py")
src = p2.read_text(encoding="utf-8")

# 1. Trigger auto-settle inside gem_cron() so every scheduled/manual refresh settles finished games
old_cron = """    @app.route("/cron/global-daily-update", methods=["GET", "POST"])
    def gem_cron():
        days = int(request.args.get("days", 4))
        p = refresh_global_slate(days)
        return jsonify({k: v for k, v in p.items() if k != "fixtures"}), 200"""

new_cron = """    @app.route("/cron/global-daily-update", methods=["GET", "POST"])
    def gem_cron():
        days = int(request.args.get("days", 4))
        p = refresh_global_slate(days)
        settled_now = 0
        try:
            from part1_backend import run_espn_auto_settle_and_elo
            res = run_espn_auto_settle_and_elo(3)
            if isinstance(res, dict):
                settled_now = int(res.get("settled", 0) or 0)
        except Exception:
            pass
        out = {k: v for k, v in p.items() if k != "fixtures"}
        out["auto_settled"] = settled_now
        return jsonify(out), 200"""

if old_cron in src:
    src = src.replace(old_cron, new_cron, 1)

# 2. Add a quick Settle Bet form on p-bets and Auto-Settle trigger button on p-audit
old_bets_panel = '<div class="panel" id="p-bets"><div class=kpi><span>Settled: {v[\'audit\'][\'settled_sample_size\']}</span><span>Avg Brier: {v[\'audit\'][\'avg_brier_score\']}</span><span>Avg CLV: {v[\'audit\'][\'avg_clv_pct\']}%</span></div><table><thead><tr><th>#</th><th>Match</th><th>Market</th><th>Odds</th><th>Close</th><th>Result</th><th>Brier</th><th>CLV</th></tr></thead><tbody>{r_bets}</tbody></table></div>'

new_bets_panel = (
    '<div class="panel" id="p-bets">'
    '<div class=kpi><span>Settled: {v[\'audit\'][\'settled_sample_size\']}</span><span>Avg Brier: {v[\'audit\'][\'avg_brier_score\']}</span><span>Avg CLV: {v[\'audit\'][\'avg_clv_pct\']}%</span></div>'
    '<div style="margin-bottom:12px;display:flex;flex-wrap:wrap;gap:6px;align-items:center">'
    '<input id="sm-match" placeholder="Match (e.g. Leeds vs Hull)">'
    '<input id="sm-league" placeholder="League (e.g. EFL Championship)">'
    '<input id="sm-mk" placeholder="Market (e.g. Over 1.5)">'
    '<input id="sm-od" type="number" step="0.01" placeholder="Odds (1.35)" style="width:95px">'
    '<input id="sm-cl" type="number" step="0.01" placeholder="Close (1.28)" style="width:95px">'
    '<input id="sm-pr" type="number" step="0.1" placeholder="Prob % (78)" style="width:95px">'
    '<select id="sm-won"><option value="1">WON</option><option value="0">LOST</option></select>'
    '<button class="btn" onclick="settleBet()">Log Settled Bet</button>'
    '</div>'
    '<table><thead><tr><th>#</th><th>Match</th><th>Market</th><th>Odds</th><th>Close</th><th>Result</th><th>Brier</th><th>CLV</th></tr></thead><tbody>{r_bets or \'<tr><td colspan=8>No settled bets yet. Log a finished match above or run daily refresh.</td></tr>\'}</tbody></table>'
    '</div>'
)

if old_bets_panel in src:
    src = src.replace(old_bets_panel, new_bets_panel, 1)

old_audit_panel = '<div class="panel" id="p-audit"><div class=kpi><span>Fixtures: {v[\'audit\'][\'fixtures_evaluated\']}</span><span>Markets: {v[\'audit\'][\'markets_evaluated\']}</span><span>+EV Edges: {v[\'audit\'][\'positive_ev_count\']}</span><span>Avg Sharpness: {v[\'audit\'][\'avg_sharpness\']}%</span><span>Settled: {v[\'audit\'][\'settled_sample_size\']}</span><span>Brier: {v[\'audit\'][\'avg_brier_score\']}</span><span>CLV: {v[\'audit\'][\'avg_clv_pct\']}%</span></div></div>'

new_audit_panel = (
    '<div class="panel" id="p-audit">'
    '<div class=kpi><span>Fixtures: {v[\'audit\'][\'fixtures_evaluated\']}</span><span>Markets: {v[\'audit\'][\'markets_evaluated\']}</span><span>+EV Edges: {v[\'audit\'][\'positive_ev_count\']}</span><span>Avg Sharpness: {v[\'audit\'][\'avg_sharpness\']}%</span><span>Settled: {v[\'audit\'][\'settled_sample_size\']}</span><span>Brier: {v[\'audit\'][\'avg_brier_score\']}</span><span>CLV: {v[\'audit\'][\'avg_clv_pct\']}%</span></div>'
    '<button class="btn" onclick="fetch(\'/cron/global-daily-update?days=4\',{{method:\'POST\'}}).then(()=>setTimeout(()=>location.reload(),3500))">Sync & Settle Finished Matches</button>'
    '</div>'
)

if old_audit_panel in src:
    src = src.replace(old_audit_panel, new_audit_panel, 1)

# 3. Add settleBet() JS helper right before </script>
old_script_end = 'if(p)p.classList.add(\'active\');}}</script>'
new_script_end = (
    'if(p)p.classList.add(\'active\');}}'
    'function settleBet(){{fetch(\'/api/settle-match\',{{method:\'POST\',headers:{{\'Content-Type\':\'application/json\'}},body:JSON.stringify({{match_name:document.getElementById(\'sm-match\').value,league:document.getElementById(\'sm-league\').value,market:document.getElementById(\'sm-mk\').value,odds:parseFloat(document.getElementById(\'sm-od\').value||1.35),closing_odds:parseFloat(document.getElementById(\'sm-cl\').value||1.30),prob_pct:parseFloat(document.getElementById(\'sm-pr\').value||78),won:document.getElementById(\'sm-won\').value}})}}).then(()=>location.reload());}}'
    '</script>'
)
if old_script_end in src and 'function settleBet()' not in src:
    src = src.replace(old_script_end, new_script_end, 1)

p2.write_text(src, encoding="utf-8")
print("AUTO_SETTLE_AND_BETS_FORM_WIRED")
