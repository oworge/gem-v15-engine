from flask import Blueprint, jsonify, request
import dixon_coles, clv_ledger

quant_bp = Blueprint("quant_bp", __name__)

@quant_bp.route("/api/clv", methods=["GET", "POST", "DELETE"])
def api_clv():
    if request.method == "DELETE":
        if clv_ledger.USE_FIRESTORE:
            for d in clv_ledger.db.collection("gem_v15_clv_ledger").stream():
                d.reference.delete()
        return jsonify({"status": "Firestore ledger reset to 0"})
    if request.method == "POST":
        d = request.get_json(force=True)
        entry = clv_ledger.log_bet(
            d["fixture"], d["selection"],
            float(d["taken_odds"]), float(d["closing_odds"]),
            [float(x) for x in d["market_odds"]]
        )
        return jsonify(entry)
    return jsonify(clv_ledger.get_clv_summary())

@quant_bp.route("/api/dixon-coles", methods=["GET"])
def api_dc():
    lh = float(request.args.get("lh", 1.55))
    la = float(request.args.get("la", 1.15))
    league = request.args.get("league", "default")
    return jsonify(dixon_coles.score_matrix(lh, la, league))

@quant_bp.route("/api/kelly", methods=["GET"])
def api_kelly():
    bank = float(request.args.get("bankroll", 10.42))
    odds = float(request.args.get("odds", 1.80))
    prob = float(request.args.get("prob", 0.58))
    return jsonify(dixon_coles.fractional_kelly(bank, odds, prob))

@quant_bp.route("/clv")
def clv_ui():
    return """<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>GM V15 PRO.9 Syndicate Quant Console</title>
    <style>body{font-family:system-ui;background:#0b1120;color:#e2e8f0;padding:16px;max-width:620px;margin:auto}
    .card{background:#1e293b;padding:16px;border-radius:12px;margin-bottom:16px;border:1px solid #334155}
    h2,h3{margin-top:0;color:#38bdf8}
    input,select,button{width:100%;padding:10px;margin:6px 0;border-radius:8px;border:1px solid #334155;background:#0f172a;color:#fff;box-sizing:border-box}
    button{background:#10b981;color:#06281e;font-weight:700;border:none;cursor:pointer}
    button.danger{background:#ef4444;color:#fff;margin-top:10px}</style></head><body>
    <h2>GM V15 PRO.9 Syndicate Console</h2>
    <div class="card" id="stats">Loading Firestore CLV...</div>
    <div class="card"><h3>Quarter-Kelly & EV Stake Sizer</h3>
    <input id="bk" type="number" step="0.01" value="10.42" placeholder="Bankroll (£)">
    <input id="od" type="number" step="0.01" placeholder="Bookmaker Odds (e.g. 1.73)">
    <input id="pr" type="number" step="0.01" placeholder="True Model Prob (e.g. 0.60)">
    <button onclick="calcKelly()">Calculate Optimal Stake</button>
    <div id="kout" style="margin-top:8px;font-weight:600"></div></div>
    <div class="card"><h3>Log Kickoff Closing Odds (Power De-Vig)</h3>
    <input id="fix" placeholder="Fixture (e.g. Tottenham v Fulham)">
    <input id="sel" placeholder="Selection (e.g. Tottenham Win)">
    <input id="tok" type="number" step="0.01" placeholder="Taken Odds (e.g. 1.73)">
    <input id="clk" type="number" step="0.01" placeholder="Closing Odds (e.g. 1.65)">
    <input id="mkt" placeholder="All Closing 1X2 Odds (e.g. 1.65,3.80,5.20)">
    <button onclick="logBet()">Save to Firestore</button>
    <button class="danger" onclick="resetLedger()">Reset Test Entries (0)</button></div>
    <script>
    async function load(){const r=await fetch('/api/clv');const d=await r.json();
    document.getElementById('stats').innerHTML=`<b>Total Bets:</b> ${d.total_bets} / 200 | <b>Avg CLV:</b> ${d.avg_clv_pct}% | <b>Beat Rate:</b> ${d.beat_rate_pct||0}% | <b>DB:</b> ${d.storage}`;}
    async function calcKelly(){const r=await fetch(`/api/kelly?bankroll=${bk.value}&odds=${od.value}&prob=${pr.value}`);const d=await r.json();
    kout.innerText=`EV: ${d.ev_pct}% | Stake: £${d.stake} (${d.kelly_pct}%) → ${d.action}`;}
    async function logBet(){const m=document.getElementById('mkt').value.split(',').map(Number);
    await fetch('/api/clv',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({fixture:fix.value,selection:sel.value,taken_odds:+tok.value,closing_odds:+clk.value,market_odds:m})});load();}
    async function resetLedger(){await fetch('/api/clv',{method:'DELETE'});load();}
    load();</script></body></html>"""
