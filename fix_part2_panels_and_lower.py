from pathlib import Path

p2 = Path("part2_ui.py")
src = p2.read_text(encoding="utf-8")

# 1. Replace lines 49..163 between end of r_bets and "def _bg(days):" cleanly
start_marker = '    r_bets = "".join'
end_marker = '\ndef _bg(days):'

s_idx = src.find(start_marker)
e_idx = src.find(end_marker)

if s_idx != -1 and e_idx != -1:
    # Keep line 49 intact, then rebuild clean HTML + panels + st() + lower leagues
    line49_end = src.find("\n", s_idx) + 1
    prefix = src[:line49_end]
    suffix = src[e_idx:]

    lower_builder = """    _lower_terms = ("championship","league one","league two","national league","2. bundesliga","3. liga","serie b","ligue 2","segunda","laliga 2","eerste divisie","liga portugal 2","allsvenskan","eliteserien","belgian pro","austrian bundesliga","scottish championship","scottish league","superettan","obos-ligaen","challenge league")
    _lower_pool = [p for p in (v["value"] + v["todays_picks"]) if float(p.get("ev") or 0) > 0 and any(t in str(p.get("league") or "").lower() for t in _lower_terms)]
    _seen_keys = set()
    _lower_rows = []
    for p in _lower_pool:
        k = (p.get("match",""), p.get("mk",""), p.get("day",""), p.get("ko",""))
        if k not in _seen_keys:
            _seen_keys.add(k)
            _lower_rows.append(p)
    r_lower = "".join(f"<tr><td>{p['day']} {p['ko']}</td><td>{p['league']}</td><td>{p['match']}</td><td><b>{p['mk']}</b></td><td>{p['od']:.2f}</td><td>{p['pr']:.1f}%</td><td><b>+{p['ev']:.2f}%</b></td><td>{p['kelly_pct']:.2f}%</td></tr>" for p in _lower_rows)
    return f'''<!doctype html><html><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>GEM V15 Engine</title><style>body{{font-family:system-ui,sans-serif;background:#0b1120;color:#e2e8f0;margin:0;padding:18px}}.wrap{{max-width:1240px;margin:0 auto}}.top{{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:14px}}.btn{{background:#2563eb;color:#fff;border:0;border-radius:8px;padding:8px 14px;font-weight:600;cursor:pointer}}.tabs{{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:14px}}.tab{{background:#111827;color:#cbd5e1;border:1px solid #1f2937;border-radius:8px;padding:8px 13px;cursor:pointer;font-weight:600;font-size:13px}}.tab.active{{background:#1e3a8a;border-color:#3b82f6;color:#fff}}.panel{{display:none;background:#111827;border:1px solid #1f2937;border-radius:8px;padding:14px;overflow-x:auto}}.panel.active{{display:block}}table{{width:100%;border-collapse:collapse;font-size:13px}}th,td{{border-bottom:1px solid #1f2937;padding:8px;text-align:left}}th{{color:#93c5fd;background:#0f172a}}.kpi{{display:flex;gap:14px;flex-wrap:wrap;margin-bottom:12px;font-size:13px;color:#cbd5e1}}input,select{{background:#0f172a;color:#e2e8f0;border:1px solid #334155;border-radius:6px;padding:6px 8px;margin-right:6px}}</style></head><body><div class=wrap><div class=top><div><h1 style=margin:0;font-size:22px>GEM V15 Engine</h1><small style=color:#94a3b8>Updated: {sd.get('updated','')} | Fixtures: {len(v['matches'])} | Markets Scored: {v['audit']['markets_evaluated']} | +EV Edges: {len(v['value'])} | Lower +EV: {len(_lower_rows)} | Leagues: {sd.get('leagues_with_events',0)}/{sd.get('leagues_polled',len(GLOBAL_LEAGUES))}</small></div><button class=btn onclick="fetch('/cron/global-daily-update?days=4',{{method:'POST'}}).then(()=>setTimeout(()=>location.reload(),3500))">Refresh Global Slate</button></div><div class=tabs><button class="tab active" onclick="st('matches',this)">Matches</button><button class="tab" onclick="st('picks',this)">Today's picks</button><button class="tab" onclick="st('likely',this)">Likely</button><button class="tab" onclick="st('ai',this)">AI predictions</button><button class="tab" onclick="st('value',this)">Value</button><button class="tab" onclick="st('lower',this)">Lower Leagues</button><button class="tab" onclick="st('arbs',this)">Arbs</button><button class="tab" onclick="st('acca',this)">Acca</button><button class="tab" onclick="st('bets',this)">Bets</button><button class="tab" onclick="st('audit',this)">Audit</button></div>
<div class="panel active" id="p-matches"><table><thead><tr><th>Kickoff</th><th>Region</th><th>League</th><th>Match</th><th>Top Market</th><th>Odds</th></tr></thead><tbody>{r_matches}</tbody></table></div>
<div class="panel" id="p-picks"><table><thead><tr><th>Kickoff</th><th>League</th><th>Match</th><th>Pick</th><th>Odds</th><th>Prob</th><th>EV</th><th>Kelly</th></tr></thead><tbody>{r_picks}</tbody></table></div>
<div class="panel" id="p-likely"><table><thead><tr><th>Kickoff</th><th>League</th><th>Match</th><th>Pick</th><th>Prob</th><th>Odds</th></tr></thead><tbody>{r_likely}</tbody></table></div>
<div class="panel" id="p-ai"><table><thead><tr><th>Match</th><th>League</th><th>Market</th><th>Model Prob</th><th>Implied</th><th>Edge</th></tr></thead><tbody>{r_ai}</tbody></table></div>
<div class="panel" id="p-value"><table><thead><tr><th>Kickoff</th><th>League</th><th>Match</th><th>Pick</th><th>Odds</th><th>EV</th><th>Kelly</th></tr></thead><tbody>{r_val}</tbody></table></div>
<div class="panel" id="p-lower"><table><thead><tr><th>Kickoff</th><th>League</th><th>Match</th><th>Pick</th><th>Odds</th><th>Prob</th><th>EV</th><th>Kelly</th></tr></thead><tbody>{r_lower or '<tr><td colspan=8>No positive-EV lower-league selections in current window.</td></tr>'}</tbody></table></div>
<div class="panel" id="p-arbs"><table><thead><tr><th>Kickoff</th><th>League</th><th>Match</th><th>Side A</th><th>Side B</th><th>Edge</th></tr></thead><tbody>{r_arbs}</tbody></table></div>
<div class="panel" id="p-acca"><div class=kpi><span>Legs: {len(v['acca_legs'])}</span><span>Combined Odds: {v['acca_odds']}</span></div><table><thead><tr><th>Leg</th><th>Kickoff</th><th>League</th><th>Match</th><th>Selection</th><th>Odds</th><th>Prob</th></tr></thead><tbody>{r_acca}</tbody></table></div>
<div class="panel" id="p-bets"><div class=kpi><span>Settled: {v['audit']['settled_sample_size']}</span><span>Avg Brier: {v['audit']['avg_brier_score']}</span><span>Avg CLV: {v['audit']['avg_clv_pct']}%</span></div><table><thead><tr><th>#</th><th>Match</th><th>Market</th><th>Odds</th><th>Close</th><th>Result</th><th>Brier</th><th>CLV</th></tr></thead><tbody>{r_bets}</tbody></table></div>
<div class="panel" id="p-audit"><div class=kpi><span>Fixtures: {v['audit']['fixtures_evaluated']}</span><span>Markets: {v['audit']['markets_evaluated']}</span><span>+EV Edges: {v['audit']['positive_ev_count']}</span><span>Avg Sharpness: {v['audit']['avg_sharpness']}%</span><span>Settled: {v['audit']['settled_sample_size']}</span><span>Brier: {v['audit']['avg_brier_score']}</span><span>CLV: {v['audit']['avg_clv_pct']}%</span></div></div>
</div><script>function st(k,el){{document.querySelectorAll('.tab').forEach(x=>x.classList.remove('active'));document.querySelectorAll('.panel').forEach(x=>x.classList.remove('active'));if(el)el.classList.add('active');var p=document.getElementById('p-'+k);if(p)p.classList.add('active');}}</script></body></html>'''
"""
    p2.write_text(prefix + lower_builder + suffix, encoding="utf-8")
    print("FIXED_ALL_TABS_AND_LOWER_PANEL")
else:
    print("MARKERS_NOT_FOUND")
