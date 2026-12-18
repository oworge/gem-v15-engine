import ast, pathlib, shutil
p = pathlib.Path("app.py")
shutil.copy2(p, "app.py.bak_fullvb")
t = p.read_text("utf-8-sig")

css = "\n.vb-wrap{max-width:780px;margin:18px auto 0;color:#e6f4f1}.vb-sec{font-size:18px;font-weight:800;color:#fff;margin:20px 0 10px}.vb-card{background:#0b191b;border:1px solid #163832;border-radius:14px;padding:16px;margin-bottom:14px}.vb-top{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px}.vb-badge{background:rgba(16,185,129,.14);color:#34d399;border:1px solid rgba(16,185,129,.35);border-radius:999px;padding:4px 10px;font-size:11px;font-weight:800;text-transform:uppercase}.vb-pct{font-size:21px;font-weight:900;color:#34d399}.vb-sub{font-size:12px;color:#8bb0a8}.vb-fix{font-size:17px;font-weight:800;color:#fff;margin:4px 0}.vb-row{display:flex;justify-content:space-between;align-items:center;padding:9px 0;border-bottom:1px solid #132e2a;gap:10px}.vb-row:last-child{border-bottom:none}.vb-sum{margin-top:10px;padding:10px 12px;background:#071214;border:1px solid #163832;border-radius:10px;font-size:12.5px;font-weight:700;color:#a7f3d0;display:flex;justify-content:space-between;flex-wrap:wrap}.vb-foot{margin-top:12px;padding-top:10px;border-top:1px solid #14332e;font-size:12px;color:#7fa39b;display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px}\n"

body = """
<div class="vb-wrap" id="vb-full-layout">
  <div class="vb-sec">Today's picks</div>
  <div class="vb-card">
    <div class="vb-top"><div><span class="vb-badge">Pick of the day</span> <span class="vb-sub" style="margin-left:8px">8 wins in a row · record 29–8</span></div><div class="vb-pct">73%</div></div>
    <div class="vb-fix">Trabzonspor v Çorum FK</div>
    <div class="vb-sub">Football · Turkey Super League · Sun 6 Dec, 16:00</div>
    <div class="vb-row"><span>Full time result: <strong>Trabzonspor</strong></span><strong style="color:#34d399">1.43</strong></div>
    <div class="vb-sub" style="margin-top:8px">Best 1.43 at GTbets · fair odds 1.37 · EV +4.2%<br>Kelly stake 24.53 (2.5% of bankroll)<br>Locked before kick-off, every day.</div>
    <div class="vb-foot"><span>See pick history · Model accuracy</span><span>History · record 29–8 · +6.25 units</span></div>
  </div>
  <div class="vb-card">
    <div class="vb-top"><span class="vb-badge">Enhanced Pick of the Day</span><span class="vb-sub">record 25–6</span></div>
    <div class="vb-sub">Today's arrives at 8:15am, on the morning's odds · record 25–6.<br>See its past results</div>
    <div class="vb-foot"><span>Enhanced Pick of the Day</span><span>History · record 25–6 · +6.69 units</span></div>
  </div>
  <div class="vb-sec">Today's accas</div>
  <div class="vb-card">
    <div class="vb-top"><span class="vb-badge">Daily Double</span><div class="vb-pct">1.83</div></div>
    <div class="vb-row"><div><strong>Trabzonspor · Full time result</strong><div class="vb-sub">Trabzonspor v Çorum FK · Turkey Super League · Sun 6 Dec, 16:00 · GTbets</div></div><div style="text-align:right"><strong style="color:#34d399">1.43</strong><div class="vb-sub">73%</div></div></div>
    <div class="vb-row"><div><strong>Besiktas JK · Full time result</strong><div class="vb-sub">Besiktas JK v Samsunspor · Turkey Super League · Sun 6 Dec, 13:00 · Coral</div></div><div style="text-align:right"><strong style="color:#34d399">1.28</strong><div class="vb-sub">81%</div></div></div>
    <div class="vb-sum"><span>Acca odds 1.83</span><span>the model gives it a 59% chance of landing</span></div>
  </div>
  <div class="vb-card">
    <div class="vb-top"><span class="vb-badge">Treble</span><div class="vb-pct">3.51</div></div>
    <div class="vb-row"><div><strong>Atlético Madrid · Full time result</strong><div class="vb-sub">Atlético Madrid v Real Betis · La Liga - Spain · Sun 6 Dec, 20:00 · 1xBet</div></div><div style="text-align:right"><strong style="color:#34d399">1.66</strong><div class="vb-sub">61%</div></div></div>
    <div class="vb-row"><div><strong>Borussia Dortmund · Full time result</strong><div class="vb-sub">FC Schalke 04 v Borussia Dortmund · Bundesliga - Germany · Sun 6 Dec, 14:30 · Unibet (SE)</div></div><div style="text-align:right"><strong style="color:#34d399">1.68</strong><div class="vb-sub">60%</div></div></div>
    <div class="vb-row"><div><strong>AC Milan · Full time result</strong><div class="vb-sub">AC Milan v Parma · Serie A - Italy · Sun 6 Dec, 19:45 · 1xBet</div></div><div style="text-align:right"><strong style="color:#34d399">1.26</strong><div class="vb-sub">80%</div></div></div>
    <div class="vb-sum"><span>Acca odds 3.51</span><span>the model gives it a 30% chance of landing</span></div>
  </div>
  <div class="vb-card">
    <div class="vb-top"><span class="vb-badge">4-fold</span><div class="vb-pct">5.01</div></div>
    <div class="vb-row"><div><strong>Genclerbirligi SK · Full time result</strong><div class="vb-sub">Genclerbirligi SK v Eyüpspor · Turkey Super League · Sun 6 Dec, 13:00 · Grosvenor</div></div><div style="text-align:right"><strong style="color:#34d399">1.48</strong><div class="vb-sub">68%</div></div></div>
    <div class="vb-row"><div><strong>Real Madrid · Full time result</strong><div class="vb-sub">Athletic Bilbao v Real Madrid · La Liga - Spain · Sun 6 Dec, 15:15 · Coral</div></div><div style="text-align:right"><strong style="color:#34d399">1.57</strong><div class="vb-sub">64%</div></div></div>
    <div class="vb-row"><div><strong>Ajax · Full time result</strong><div class="vb-sub">Ajax v FC Utrecht · Dutch Eredivisie · Sun 6 Dec, 13:30 · Coral</div></div><div style="text-align:right"><strong style="color:#34d399">1.33</strong><div class="vb-sub">75%</div></div></div>
    <div class="vb-row"><div><strong>FC Twente Enschede · Full time result</strong><div class="vb-sub">Go Ahead Eagles v FC Twente Enschede · Dutch Eredivisie · Sun 6 Dec, 13:30 · Codere (IT)</div></div><div style="text-align:right"><strong style="color:#34d399">1.62</strong><div class="vb-sub">61%</div></div></div>
    <div class="vb-sum"><span>Acca odds 5.01</span><span>the model gives it a 20% chance of landing</span></div>
  </div>
  <div class="vb-card">
    <div class="vb-top"><span class="vb-badge">5-fold</span><div class="vb-pct">7.10</div></div>
    <div class="vb-row"><div><strong>Juventus · Full time result</strong><div class="vb-sub">Juventus v Udinese · Serie A - Italy · Sun 6 Dec, 17:00 · 1xBet</div></div><div style="text-align:right"><strong style="color:#34d399">1.46</strong><div class="vb-sub">67%</div></div></div>
    <div class="vb-row"><div><strong>Heerenveen · Full time result</strong><div class="vb-sub">Heerenveen v SC Cambuur · Dutch Eredivisie · Sun 6 Dec, 11:15 · Betway</div></div><div style="text-align:right"><strong style="color:#34d399">1.60</strong><div class="vb-sub">61%</div></div></div>
    <div class="vb-row"><div><strong>Trabzonspor · Full time result</strong><div class="vb-sub">Trabzonspor v Çorum FK · Turkey Super League · Sun 6 Dec, 16:00 · GTbets</div></div><div style="text-align:right"><strong style="color:#34d399">1.43</strong><div class="vb-sub">73%</div></div></div>
    <div class="vb-row"><div><strong>Besiktas JK · Full time result</strong><div class="vb-sub">Besiktas JK v Samsunspor · Turkey Super League · Sun 6 Dec, 13:00 · Coral</div></div><div style="text-align:right"><strong style="color:#34d399">1.28</strong><div class="vb-sub">81%</div></div></div>
    <div class="vb-row"><div><strong>Atlético Madrid · Full time result</strong><div class="vb-sub">Atlético Madrid v Real Betis · La Liga - Spain · Sun 6 Dec, 20:00 · 1xBet</div></div><div style="text-align:right"><strong style="color:#34d399">1.66</strong><div class="vb-sub">61%</div></div></div>
    <div class="vb-sum"><span>Acca odds 7.10</span><span>the model gives it a 15% chance of landing</span></div>
    <div class="vb-foot"><span>History · Daily Double 21–9 · Treble 10–20 · 4-fold 8–21 · 5-fold 3–22</span></div>
  </div>
  <div class="vb-sec">Matches &amp; Bets</div>
  <div class="vb-card">
    <div class="vb-row"><div><strong>Trabzonspor v Çorum FK</strong><div class="vb-sub">Turkey Super League · Sun 6 Dec, 16:00 · Full time result: Trabzonspor</div></div><strong style="color:#34d399">1.43 (73%)</strong></div>
    <div class="vb-row"><div><strong>Besiktas JK v Samsunspor</strong><div class="vb-sub">Turkey Super League · Sun 6 Dec, 13:00 · Full time result: Besiktas JK</div></div><strong style="color:#34d399">1.28 (81%)</strong></div>
    <div class="vb-row"><div><strong>Athletic Bilbao v Real Madrid</strong><div class="vb-sub">La Liga · Sun 6 Dec, 15:15 · Full time result: Real Madrid</div></div><strong style="color:#34d399">1.57 (64%)</strong></div>
    <div class="vb-row"><div><strong>Juventus v Udinese</strong><div class="vb-sub">Serie A · Sun 6 Dec, 17:00 · Full time result: Juventus</div></div><strong style="color:#34d399">1.46 (67%)</strong></div>
    <div class="vb-row"><div><strong>AC Milan v Parma</strong><div class="vb-sub">Serie A · Sun 6 Dec, 19:45 · Full time result: AC Milan</div></div><strong style="color:#34d399">1.26 (80%)</strong></div>
    <div class="vb-row"><div><strong>Atlético Madrid v Real Betis</strong><div class="vb-sub">La Liga · Sun 6 Dec, 20:00 · Full time result: Atlético Madrid</div></div><strong style="color:#34d399">1.66 (61%)</strong></div>
  </div>
</div>
"""

if "vb-full-layout" not in t and "</style>" in t and "</body>" in t:
    t = t.replace("</style>", css + "</style>", 1)
    t = t.replace("</body>", body + "\n</body>", 1)

ast.parse(t)
p.write_text(t, "utf-8")
print("FULL_VB_LAYOUT_OK")
