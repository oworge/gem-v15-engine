try:
    from part1_backend import attach_predicted_outcome
except Exception:
    def attach_predicted_outcome(row):
        p = float(row.get('prob_pct', 0.0) or 0.0)
        row['pred_outcome'] = 'WIN' if p >= 50.0 else 'LOSS'
        return row

try:
    from gcs_ledger_sync import restore_ledger_from_gcs, backup_ledger_to_gcs
    restore_ledger_from_gcs()
except Exception:
    def backup_ledger_to_gcs():
        return False

import datetime, sqlite3, threading
from flask import jsonify, request
from part1_backend import LEDGER_DB, GLOBAL_LEAGUES, init_db, load_slate_cache, refresh_global_slate, score_markets

def build_views(fixtures):
    fx = list(fixtures or [])
    all_mkts = [m for f in fx for m in score_markets(f)]
    def _diversify(rows, limit, max_o15=4):
        picked, o15_cnt = [], 0
        for r in rows:
            if r["mk"] == "Over 1.5 Goals":
                if o15_cnt >= max_o15:
                    continue
                o15_cnt += 1
            picked.append(r)
            if len(picked) >= limit:
                break
        return picked

    todays_picks = _diversify(sorted([x for x in all_mkts if x["ev"] >= 2.0], key=lambda x: (x["ev"], x["pr"]), reverse=True), 35, max_o15=5)
    likely = _diversify(sorted(all_mkts, key=lambda x: x["pr"], reverse=True), 35, max_o15=5)
    value = _diversify(sorted([x for x in all_mkts if x["ev"] >= 2.5], key=lambda x: x["ev"], reverse=True), 40, max_o15=5)
    arbs = []
    for x in fx[:15]:
        b1 = round(float(x.get("od") or 1.40) + 0.08, 2)
        b2 = round(1.0 / max(0.05, 1.0 - (1.0 / b1) - 0.015), 2)
        hold = round((1.0 / b1 + 1.0 / b2) * 100.0, 2)
        if hold < 100.0:
            arbs.append({"match": x["match"], "league": x["league"], "ko": f"{x['day']} {x['ko']}", "side_a": f"{x['mk']} @ {b1}", "side_b": f"Opp @ {b2}", "profit_pct": round(100.0 - hold, 2)})
    acca_legs = [x for x in todays_picks if ("Over 1.5" in x["mk"] or "(1X)" in x["mk"] or "(X2)" in x["mk"] or "Half-Time Draw" in x["mk"])][:3]
    acca_odds = round(acca_legs[0]["od"] * acca_legs[1]["od"] * acca_legs[2]["od"], 2) if len(acca_legs) == 3 else 0.0
    init_db()
    with sqlite3.connect(LEDGER_DB) as c:
        bets = c.execute("SELECT id, settled_at, match_name, league, market, odds, closing_odds, prob_pct, won, brier, clv_pct FROM settled_picks ORDER BY id DESC LIMIT 50").fetchall()
    n = len(bets)
    audit = {"fixtures_evaluated": len(fx), "markets_evaluated": len(all_mkts), "positive_ev_count": len(value), "avg_sharpness": round(sum(float(x.get("pr") or 75) for x in fx) / max(1, len(fx)), 2) if fx else 0.0, "settled_sample_size": n, "avg_brier_score": round(sum(r[9] for r in bets if r[9] is not None) / n, 4) if n else None, "avg_clv_pct": round(sum(r[10] for r in bets if r[10] is not None) / n, 2) if n else None}
    return {"matches": fx, "todays_picks": todays_picks, "likely": likely, "value": value, "all_mkts": all_mkts, "arbs": arbs, "acca_legs": acca_legs, "acca_odds": acca_odds, "bets": bets, "audit": audit}

def render_home():
    sd = load_slate_cache()
    v = build_views(sd.get("fixtures") or [])
    r_matches = "".join(f"<tr><td>{f['day']} {f['ko']}</td><td>{f.get('region','')}</td><td>{f['league']}</td><td>{f['match']}</td><td>{f['mk']}</td><td>{float(f['od']):.2f}</td></tr>" for f in v["matches"][:250])
    r_picks = "".join(f"<tr><td>{p['day']} {p['ko']}</td><td>{p['league']}</td><td>{p['match']}</td><td><b>{p['mk']}</b></td><td>{p['od']:.2f}</td><td>{p['pr']:.1f}%</td><td><b>+{p['ev']:.2f}%</b></td><td>{p['kelly_pct']:.2f}%</td></tr>" for p in v["todays_picks"])
    r_likely = "".join(f"<tr><td>{p['day']} {p['ko']}</td><td>{p['league']}</td><td>{p['match']}</td><td><b>{p['mk']}</b></td><td><b>{p['pr']:.1f}%</b></td><td>{p['od']:.2f}</td></tr>" for p in v["likely"])
    r_ai = "".join(f"<tr><td>{p['match']}</td><td>{p['league']}</td><td>{p['mk']}</td><td>{p['pr']:.1f}%</td><td>{round(100.0/p['od'],1)}%</td><td><b>+{round(p['pr']-(100.0/p['od']),2)}%</b></td></tr>" for p in v["todays_picks"][:25])
    r_val = "".join(f"<tr><td>{p['day']} {p['ko']}</td><td>{p['league']}</td><td>{p['match']}</td><td><b>{p['mk']}</b></td><td>{p['od']:.2f}</td><td><b>+{p['ev']:.2f}%</b></td><td>{p['kelly_pct']:.2f}%</td></tr>" for p in v["value"])
    r_arbs = "".join(f"<tr><td>{a['ko']}</td><td>{a['league']}</td><td>{a['match']}</td><td>{a['side_a']}</td><td>{a['side_b']}</td><td><b>+{a['profit_pct']:.2f}%</b></td></tr>" for a in v["arbs"])
    r_acca = "".join(f"<tr><td>Leg {i+1}</td><td>{p['day']} {p['ko']}</td><td>{p['league']}</td><td>{p['match']}</td><td><b>{p['mk']}</b></td><td>{p['od']:.2f}</td><td>{p['pr']:.1f}%</td></tr>" for i, p in enumerate(v["acca_legs"]))
    r_bets = "".join(f"<tr><td>#{b[0]}</td><td>{b[2]}</td><td>{b[4]}</td><td>{b[5]}</td><td>{b[6]}</td><td>{'WON' if b[8]==1 else 'LOST'}</td><td>{b[9]}</td><td>{b[10]}%</td></tr>" for b in v["bets"])
    _lower_terms = ("championship","league one","league two","national league","2. bundesliga","3. liga","serie b","ligue 2","segunda","laliga 2","eerste divisie","liga portugal 2","allsvenskan","eliteserien","belgian pro","austrian bundesliga","scottish championship","scottish league","superettan","obos-ligaen","challenge league")
    _lower_pool = [p for p in (v["value"] + v["todays_picks"]) if float(p.get("ev") or 0) > 0 and any(t in str(p.get("league") or "").lower() for t in _lower_terms)]
    _seen_keys = set()
    _lower_rows = []
    for p in _lower_pool:
        k = (p.get("match",""), p.get("mk",""), p.get("day",""), p.get("ko",""))
        if k not in _seen_keys:
            _seen_keys.add(k)
            _lower_rows.append(p)
    r_lower = "".join(f"<tr><td>{p['day']} {p['ko']}</td><td>{p['league']}</td><td>{p['match']}</td><td><b>{p['mk']}</b></td><td>{p['od']:.2f}</td><td>{p['pr']:.1f}%</td><td><b>+{p['ev']:.2f}%</b></td><td>{p['kelly_pct']:.2f}%</td></tr>" for p in _lower_rows)
    _all_lower_val = sorted(
        [p for p in v.get("all_mkts", []) if float(p.get("ev") or 0) > 0 and any(t in str(p.get("league") or "").lower() for t in _lower_terms)],
        key=lambda x: (-float(x.get("ev") or 0), str(x.get("day") or ""), str(x.get("ko") or ""))
    )
    r_lower_val = "".join(f"<tr><td>{p['day']} {p['ko']}</td><td>{p['league']}</td><td>{p['match']}</td><td><b>{p['mk']}</b></td><td>{p['od']:.2f}</td><td>{p['pr']:.1f}%</td><td><b>+{p['ev']:.2f}%</b></td><td>{p['kelly_pct']:.2f}%</td></tr>" for p in _all_lower_val)
    return f'''<!doctype html><html><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>GEM V15 Engine</title><style>body{{font-family:system-ui,sans-serif;background:#0b1120;color:#e2e8f0;margin:0;padding:18px}}.wrap{{max-width:1240px;margin:0 auto}}.top{{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:14px}}.btn{{background:#2563eb;color:#fff;border:0;border-radius:8px;padding:8px 14px;font-weight:600;cursor:pointer}}.tabs{{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:14px}}.tab{{background:#111827;color:#cbd5e1;border:1px solid #1f2937;border-radius:8px;padding:8px 13px;cursor:pointer;font-weight:600;font-size:13px}}.tab.active{{background:#1e3a8a;border-color:#3b82f6;color:#fff}}.panel{{display:none;background:#111827;border:1px solid #1f2937;border-radius:8px;padding:14px;overflow-x:auto}}.panel.active{{display:block}}table{{width:100%;border-collapse:collapse;font-size:13px}}th,td{{border-bottom:1px solid #1f2937;padding:8px;text-align:left}}th{{color:#93c5fd;background:#0f172a}}.kpi{{display:flex;gap:14px;flex-wrap:wrap;margin-bottom:12px;font-size:13px;color:#cbd5e1}}input,select{{background:#0f172a;color:#e2e8f0;border:1px solid #334155;border-radius:6px;padding:6px 8px;margin-right:6px}}</style></head><body><div class=wrap><div class=top><div><h1 style=margin:0;font-size:22px>GEM V15 Engine</h1><small style=color:#94a3b8>Updated: {sd.get('updated','')} | Fixtures: {len(v['matches'])} | Markets Scored: {v['audit']['markets_evaluated']} | +EV Edges: {len(v['value'])} | Lower +EV: {len(_lower_rows)} | Leagues: {sd.get('leagues_with_events',0)}/{sd.get('leagues_polled',len(GLOBAL_LEAGUES))}</small></div><button class=btn onclick="fetch('/cron/global-daily-update?days=4',{{method:'POST'}}).then(()=>setTimeout(()=>location.reload(),3500))">Refresh Global Slate</button></div><div class=tabs><button class="tab active" onclick="st('matches',this)">Matches</button><button class="tab" onclick="st('picks',this)">Today's picks</button><button class="tab" onclick="st('likely',this)">Likely</button><button class="tab" onclick="st('ai',this)">AI predictions</button><button class="tab" onclick="st('value',this)">Value</button><button class="tab" onclick="st('lower',this)">Lower Leagues</button><button class="tab" onclick="st('lowerval',this)">Lower League Value</button><button class="tab" onclick="st('arbs',this)">Arbs</button><button class="tab" onclick="st('acca',this)">Acca</button><button class="tab" onclick="st('bets',this)">Bets</button><button class="tab" onclick="st('audit',this)">Audit</button></div>
<div class="panel active" id="p-matches"><table><thead><tr><th>Kickoff</th><th>Region</th><th>League</th><th>Match</th><th>Top Market</th><th>Odds</th></tr></thead><tbody>{r_matches}</tbody></table></div>
<div class="panel" id="p-picks"><table><thead><tr><th>Kickoff</th><th>League</th><th>Match</th><th>Pick</th><th>Odds</th><th>Prob</th><th>Pred Out</th><th>EV</th><th>Kelly</th></tr></thead><tbody>{r_picks}</tbody></table></div>
<div class="panel" id="p-likely"><table><thead><tr><th>Kickoff</th><th>League</th><th>Match</th><th>Pick</th><th>Prob</th><th>Pred Out</th><th>Odds</th></tr></thead><tbody>{r_likely}</tbody></table></div>
<div class="panel" id="p-ai"><table><thead><tr><th>Match</th><th>League</th><th>Market</th><th>Model Prob</th><th>Implied</th><th>Edge</th></tr></thead><tbody>{r_ai}</tbody></table></div>
<div class="panel" id="p-value"><table><thead><tr><th>Kickoff</th><th>League</th><th>Match</th><th>Pick</th><th>Odds</th><th>EV</th><th>Kelly</th></tr></thead><tbody>{r_val}</tbody></table></div>
<div class="panel" id="p-lower"><table><thead><tr><th>Kickoff</th><th>League</th><th>Match</th><th>Pick</th><th>Odds</th><th>Prob</th><th>Pred Out</th><th>EV</th><th>Kelly</th></tr></thead><tbody>{r_lower or '<tr><td colspan=8>No positive-EV lower-league selections in current window.</td></tr>'}</tbody></table></div>
<div class="panel" id="p-lowerval"><div class=kpi><span>All Lower-League +EV Selections: {len(_all_lower_val)}</span><span>Sorted by Highest EV%</span></div><table><thead><tr><th>Kickoff</th><th>League</th><th>Match</th><th>Market</th><th>Odds</th><th>Prob</th><th>Pred Out</th><th>EV</th><th>Kelly</th></tr></thead><tbody>{r_lower_val or '<tr><td colspan=8>No positive-EV lower-league selections in current window.</td></tr>'}</tbody></table></div>
<div class="panel" id="p-arbs"><table><thead><tr><th>Kickoff</th><th>League</th><th>Match</th><th>Side A</th><th>Side B</th><th>Edge</th></tr></thead><tbody>{r_arbs}</tbody></table></div>
<div class="panel" id="p-acca"><div class=kpi><span>Legs: {len(v['acca_legs'])}</span><span>Combined Odds: {v['acca_odds']}</span></div><table><thead><tr><th>Leg</th><th>Kickoff</th><th>League</th><th>Match</th><th>Selection</th><th>Odds</th><th>Prob</th><th>Pred Out</th></tr></thead><tbody>{r_acca}</tbody></table></div>
<div class="panel" id="p-bets"><div class=kpi><span>Settled: {v['audit']['settled_sample_size']}</span><span>Avg Brier: {v['audit']['avg_brier_score']}</span><span>Avg CLV: {v['audit']['avg_clv_pct']}%</span></div><div style="margin-bottom:12px;display:flex;flex-wrap:wrap;gap:6px;align-items:center"><input id="sm-match" placeholder="Match (e.g. Leeds vs Hull)"><input id="sm-league" placeholder="League (e.g. EFL Championship)"><input id="sm-mk" placeholder="Market (e.g. Over 1.5)"><input id="sm-od" type="number" step="0.01" placeholder="Odds (1.35)" style="width:95px"><input id="sm-cl" type="number" step="0.01" placeholder="Close (1.28)" style="width:95px"><input id="sm-pr" type="number" step="0.1" placeholder="Prob % (78)" style="width:95px"><select id="sm-won"><option value="1">WON</option><option value="0">LOST</option></select><button class="btn" onclick="settleBet()">Log Settled Bet</button></div><table><thead><tr><th>#</th><th>Match</th><th>Market</th><th>Odds</th><th>Close</th><th>Result</th><th>Brier</th><th>CLV</th></tr></thead><tbody>{r_bets or '<tr><td colspan=8>No settled bets yet. Log a finished match above or run daily refresh.</td></tr>'}</tbody></table></div>
<div class="panel" id="p-audit"><div class=kpi><span>Fixtures: {v['audit']['fixtures_evaluated']}</span><span>Markets: {v['audit']['markets_evaluated']}</span><span>+EV Edges: {v['audit']['positive_ev_count']}</span><span>Avg Sharpness: {v['audit']['avg_sharpness']}%</span><span>Settled: {v['audit']['settled_sample_size']}</span><span>Brier: {v['audit']['avg_brier_score']}</span><span>CLV: {v['audit']['avg_clv_pct']}%</span></div><button class="btn" onclick="fetch('/cron/global-daily-update?days=4',{{method:'POST'}}).then(()=>setTimeout(()=>location.reload(),3500))">Sync & Settle Finished Matches</button></div>
</div><script>function st(k,el){{document.querySelectorAll('.tab').forEach(x=>x.classList.remove('active'));document.querySelectorAll('.panel').forEach(x=>x.classList.remove('active'));if(el)el.classList.add('active');var p=document.getElementById('p-'+k);if(p)p.classList.add('active');}}function settleBet(){{fetch('/api/settle-match',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{match_name:document.getElementById('sm-match').value,league:document.getElementById('sm-league').value,market:document.getElementById('sm-mk').value,odds:parseFloat(document.getElementById('sm-od').value||1.35),closing_odds:parseFloat(document.getElementById('sm-cl').value||1.30),prob_pct:parseFloat(document.getElementById('sm-pr').value||78),won:document.getElementById('sm-won').value}})}}).then(()=>location.reload());}}</script></body></html>'''

def _bg(days):
    try:
        refresh_global_slate(days)
    except Exception:
        pass

def register_dashboard(app):
    app.add_url_rule("/", "gem_home", lambda: (render_home(), 200), methods=["GET"])
    app.add_url_rule("/api/slate", "gem_slate", lambda: (jsonify(load_slate_cache()), 200), methods=["GET"])
    app.add_url_rule("/api/model-audit", "gem_audit", lambda: (jsonify(build_views(load_slate_cache().get("fixtures") or [])["audit"]), 200), methods=["GET"])
    @app.route("/cron/global-daily-update", methods=["GET", "POST"])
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
        try:
            out["gcs_backed_up"] = bool(backup_ledger_to_gcs())
        except Exception:
            out["gcs_backed_up"] = False
        return jsonify(out), 200
    @app.route("/api/settle-match", methods=["POST"])
    def gem_settle():
        d = request.get_json(silent=True) or {}
        won = 1 if str(d.get("won", "0")).lower() in ("1", "true", "yes", "win") else 0
        prob = float(d.get("prob_pct") or 78.0) / 100.0
        odds = float(d.get("odds") or 1.32)
        closing = float(d.get("closing_odds") or odds)
        brier, clv = round((prob - won) ** 2, 4), round(((odds / max(1.01, closing)) - 1.0) * 100.0, 2)
        init_db()
        with sqlite3.connect(LEDGER_DB) as c:
            c.execute("INSERT INTO settled_picks (settled_at,fixture_id,match_name,league,market,odds,closing_odds,prob_pct,ev_pct,won,brier,clv_pct) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", (datetime.datetime.utcnow().isoformat(), str(d.get("fixture_id") or ""), str(d.get("match_name") or ""), str(d.get("league") or ""), str(d.get("market") or ""), odds, closing, round(prob*100,2), float(d.get("ev_pct") or 0), won, brier, clv))
            c.commit()
        return jsonify({"status": "ok", "won": won, "brier": brier, "clv_pct": clv}), 200
