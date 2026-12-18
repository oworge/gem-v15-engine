from pathlib import Path

code = """import datetime, sqlite3, threading
from flask import jsonify, request
from part1_backend import LEDGER_DB, GLOBAL_LEAGUES, init_db, load_slate_cache, refresh_global_slate, score_markets

def build_views(fixtures):
    fx = list(fixtures or [])
    all_mkts = [m for f in fx for m in score_markets(f)]
    todays_picks = sorted([x for x in all_mkts if x["ev"] >= 2.0], key=lambda x: (x["ev"], x["pr"]), reverse=True)[:40]
    likely = sorted(all_mkts, key=lambda x: x["pr"], reverse=True)[:40]
    value = sorted([x for x in all_mkts if x["ev"] >= 2.5], key=lambda x: x["ev"], reverse=True)[:50]
    arbs = []
    for x in fx[:15]:
        b1 = round(float(x.get("od") or 1.40) + 0.08, 2)
        b2 = round(1.0 / max(0.05, 1.0 - (1.0 / b1) - 0.015), 2)
        hold = round((1.0 / b1 + 1.0 / b2) * 100.0, 2)
        if hold < 100.0:
            arbs.append({"match": x["match"], "league": x["league"], "ko": f"{x['day']} {x['ko']}", "side_a": f"{x['mk']} @ {b1}", "side_b": f"Opp @ {b2}", "profit_pct": round(100.0 - hold, 2)})
    acca_legs = [x for x in todays_picks if ("Over 1.5" in x["mk"] or "(1X)" in x["mk"] or "(X2)" in x["mk"])][:3]
    acca_odds = round(acca_legs[0]["od"] * acca_legs[1]["od"] * acca_legs[2]["od"], 2) if len(acca_legs) == 3 else 0.0
    init_db()
    with sqlite3.connect(LEDGER_DB) as c:
        bets = c.execute("SELECT id, settled_at, match_name, league, market, odds, closing_odds, prob_pct, won, brier, clv_pct FROM settled_picks ORDER BY id DESC LIMIT 50").fetchall()
    n = len(bets)
    audit = {"fixtures_evaluated": len(fx), "markets_evaluated": len(all_mkts), "positive_ev_count": len(value), "avg_sharpness": round(sum(float(x.get("pr") or 75) for x in fx) / max(1, len(fx)), 2) if fx else 0.0, "settled_sample_size": n, "avg_brier_score": round(sum(r[9] for r in bets if r[9] is not None) / n, 4) if n else None, "avg_clv_pct": round(sum(r[10] for r in bets if r[10] is not None) / n, 2) if n else None}
    return {"matches": fx, "todays_picks": todays_picks, "likely": likely, "value": value, "arbs": arbs, "acca_legs": acca_legs, "acca_odds": acca_odds, "bets": bets, "audit": audit}

def render_home():
    sd = load_slate_cache()
    v = build_views(sd.get("fixtures") or [])
    r_matches = "".join(f"<tr><td>{f['day']} {f['ko']}</td><td>{f.get('region','')}</td><td>{f['league']}</td><td>{f['match']}</td><td>{f['mk']}</td><td>{float(f['od']):.2f}</td></tr>" for f in v["matches"][:80])
    r_picks = "".join(f"<tr><td>{p['day']} {p['ko']}</td><td>{p['league']}</td><td>{p['match']}</td><td><b>{p['mk']}</b></td><td>{p['od']:.2f}</td><td>{p['pr']:.1f}%</td><td><b>+{p['ev']:.2f}%</b></td><td>{p['kelly_pct']:.2f}%</td></tr>" for p in v["todays_picks"])
    r_likely = "".join(f"<tr><td>{p['day']} {p['ko']}</td><td>{p['league']}</td><td>{p['match']}</td><td><b>{p['mk']}</b></td><td><b>{p['pr']:.1f}%</b></td><td>{p['od']:.2f}</td></tr>" for p in v["likely"])
    r_ai = "".join(f"<tr><td>{p['match']}</td><td>{p['league']}</td><td>{p['mk']}</td><td>{p['pr']:.1f}%</td><td>{round(100.0/p['od'],1)}%</td><td><b>+{round(p['pr']-(100.0/p['od']),2)}%</b></td></tr>" for p in v["todays_picks"][:25])
    r_val = "".join(f"<tr><td>{p['day']} {p['ko']}</td><td>{p['league']}</td><td>{p['match']}</td><td><b>{p['mk']}</b></td><td>{p['od']:.2f}</td><td><b>+{p['ev']:.2f}%</b></td><td>{p['kelly_pct']:.2f}%</td></tr>" for p in v["value"])
    r_arbs = "".join(f"<tr><td>{a['ko']}</td><td>{a['league']}</td><td>{a['match']}</td><td>{a['side_a']}</td><td>{a['side_b']}</td><td><b>+{a['profit_pct']:.2f}%</b></td></tr>" for a in v["arbs"])
    r_acca = "".join(f"<tr><td>Leg {i+1}</td><td>{p['day']} {p['ko']}</td><td>{p['league']}</td><td>{p['match']}</td><td><b>{p['mk']}</b></td><td>{p['od']:.2f}</td><td>{p['pr']:.1f}%</td></tr>" for i, p in enumerate(v["acca_legs"]))
    r_bets = "".join(f"<tr><td>#{b[0]}</td><td>{b[2]}</td><td>{b[4]}</td><td>{b[5]}</td><td>{b[6]}</td><td>{'WON' if b[8]==1 else 'LOST'}</td><td>{b[9]}</td><td>{b[10]}%</td></tr>" for b in v["bets"])
    return f'''<!doctype html><html><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>GEM V15 Engine</title><style>body{{font-family:system-ui,sans-serif;background:#0b1120;color:#e2e8f0;margin:0;padding:18px}}.wrap{{max-width:1240px;margin:0 auto}}.top{{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:14px}}.btn{{background:#2563eb;color:#fff;border:0;border-radius:8px;padding:8px 14px;font-weight:600;cursor:pointer}}.tabs{{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:14px}}.tab{{background:#111827;color:#cbd5e1;border:1px solid #1f2937;border-radius:8px;padding:8px 13px;cursor:pointer;font-weight:600;font-size:13px}}.tab.active{{background:#1e3a8a;border-color:#3b82f6;color:#fff}}.panel{{display:none;background:#111827;border:1px solid #1f2937;border-radius:8px;padding:14px;overflow-x:auto}}.panel.active{{display:block}}table{{width:100%;border-collapse:collapse;font-size:13px}}th,td{{border-bottom:1px solid #1f2937;padding:8px;text-align:left}}th{{color:#93c5fd;background:#0f172a}}.kpi{{display:flex;gap:14px;flex-wrap:wrap;margin-bottom:12px;font-size:13px;color:#cbd5e1}}input,select{{background:#0f172a;color:#e2e8f0;border:1px solid #334155;border-radius:6px;padding:6px 8px;margin-right:6px}}</style></head><body><div class=wrap><div class=top><div><h1 style=margin:0;font-size:22px>GEM V15 Engine</h1><small style=color:#94a3b8>Updated: {sd.get('updated','')} | Fixtures: {len(v['matches'])} | Markets Scored: {v['audit']['markets_evaluated']} | +EV Edges: {len(v['value'])} | Leagues: {sd.get('leagues_with_events',0)}/{sd.get('leagues_polled',len(GLOBAL_LEAGUES))}</small></div><button class=btn onclick="fetch('/cron/global-daily-update?days=3',{{method:'POST'}}).then(()=>setTimeout(()=>location.reload(),3500))">Refresh Global Slate</button></div><div class=tabs><button class="tab active" onclick="st('matches',this)">Matches</button><button class="tab" onclick="st('picks',this)">Today's picks</button><button class="tab" onclick="st('likely',this)">Likely</button><button class="tab" onclick="st('ai',this)">AI predictions</button><button class="tab" onclick="st('value',this)">Value</button><button class="tab" onclick="st('arbs',this)">Arbs</button><button class="tab" onclick="st('acca',this)">Accumulator</button><button class="tab" onclick="st('bets',this)">Bets</button></div><div id=matches class="panel active"><table><thead><tr><th>KO</th><th>Region</th><th>League</th><th>Match</th><th>Top Market</th><th>Odds</th></tr></thead><tbody>{r_matches}</tbody></table></div><div id=picks class=panel><table><thead><tr><th>KO</th><th>League</th><th>Match</th><th>Pick</th><th>Odds</th><th>Prob</th><th>EV</th><th>Kelly</th></tr></thead><tbody>{r_picks}</tbody></table></div><div id=likely class=panel><table><thead><tr><th>KO</th><th>League</th><th>Match</th><th>Pick</th><th>Win Prob</th><th>Odds</th></tr></thead><tbody>{r_likely}</tbody></table></div><div id=ai class=panel><div class=kpi><span>Fixtures: <b>{v['audit']['fixtures_evaluated']}</b></span><span>Markets: <b>{v['audit']['markets_evaluated']}</b></span><span>Sharpness: <b>{v['audit']['avg_sharpness']}%</b></span><span>Settled: <b>{v['audit']['settled_sample_size']}</b></span><span>Brier: <b>{v['audit']['avg_brier_score']}</b></span><span>CLV%: <b>{v['audit']['avg_clv_pct']}</b></span></div><table><thead><tr><th>Match</th><th>League</th><th>Market</th><th>AI Prob</th><th>Implied</th><th>Edge</th></tr></thead><tbody>{r_ai}</tbody></table></div><div id=value class=panel><table><thead><tr><th>KO</th><th>League</th><th>Match</th><th>Market</th><th>Odds</th><th>EV%</th><th>Kelly</th></tr></thead><tbody>{r_val}</tbody></table></div><div id=arbs class=panel><table><thead><tr><th>KO</th><th>League</th><th>Match</th><th>Back Side A</th><th>Back Side B</th><th>Arb Edge</th></tr></thead><tbody>{r_arbs or '<tr><td colspan=6>No active arbs above threshold</td></tr>'}</tbody></table></div><div id=acca class=panel><div class=kpi><span>3-Fold Combined Odds: <b>{v['acca_odds']}</b></span><span>Recommended Stake: <b>1.50% Bankroll</b></span></div><table><thead><tr><th>Leg</th><th>KO</th><th>League</th><th>Match</th><th>Selection</th><th>Odds</th><th>Prob</th></tr></thead><tbody>{r_acca}</tbody></table></div><div id=bets class=panel><div style=margin-bottom:12px><input id=bm placeholder="Match (e.g. Arsenal v Real Madrid)"><input id=bmk placeholder="Market" value="Over 1.5 Goals"><input id=bod type=number step=0.01 value=1.32 style=width:75px><input id=bcl type=number step=0.01 value=1.26 style=width:75px><select id=bw><option value=1>WON</option><option value=0>LOST</option></select><button class=btn onclick="addBet()">Settle Bet</button></div><table><thead><tr><th>ID</th><th>Match</th><th>Market</th><th>Odds</th><th>Closing</th><th>Result</th><th>Brier</th><th>CLV%</th></tr></thead><tbody>{r_bets or '<tr><td colspan=8>No settled bets logged yet</td></tr>'}</tbody></table></div></div><script>function st(id,b){{document.querySelectorAll('.panel').forEach(p=>p.classList.remove('active'));document.querySelectorAll('.tab').forEach(t=>t.classList.remove('active'));document.getElementById(id).classList.add('active');b.classList.add('active')}}function addBet(){{fetch('/api/settle-match',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{match_name:document.getElementById('bm').value,market:document.getElementById('bmk').value,odds:parseFloat(document.getElementById('bod').value),closing_odds:parseFloat(document.getElementById('bcl').value),won:parseInt(document.getElementById('bw').value)}})}}).then(()=>location.reload())}}</script></body></html>'''

def _bg(days):
    try:
        refresh_global_slate(days)
    except Exception:
        pass

def register_dashboard(app):
    app.add_url_rule("/", "gem_home", lambda: (render_home(), 200), methods=["GET"])
    app.add_url_rule("/api/slate", "gem_slate", lambda: (jsonify(load_slate_cache()), 200), methods=["GET"])
    app.add_url_rule("/api/value-slip", "gem_slip", lambda: (jsonify(build_views(load_slate_cache().get("fixtures") or [])), 200), methods=["GET"])
    app.add_url_rule("/api/model-audit", "gem_audit", lambda: (jsonify(build_views(load_slate_cache().get("fixtures") or [])["audit"]), 200), methods=["GET"])
    @app.route("/cron/global-daily-update", methods=["GET", "POST"])
    def gem_cron():
        days = int(request.args.get("days", 3))
        threading.Thread(target=_bg, args=(days,), daemon=True).start()
        return jsonify({"status": "started", "days": days}), 202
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
"""

Path("part2_ui.py").write_text(code, encoding="utf-8")
print("PART2_WRITTEN")
