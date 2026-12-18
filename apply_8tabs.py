import ast, pathlib, shutil
from vb_part1 import TAB_PICKS
from vb_part2 import VB_DATA_JS

p = pathlib.Path("app.py")
shutil.copy2(p, "app.py.bak_8tabs")
t = p.read_text("utf-8-sig")

css = """
.vb-shell{max-width:960px;margin:16px auto 40px;color:#e6f4f1;font-family:inherit}
.vb-nav{display:flex;gap:6px;overflow-x:auto;padding:8px;background:#0b191b;border:1px solid #163832;border-radius:14px;margin-bottom:14px;position:sticky;top:8px;z-index:20}
.vb-tab{background:transparent;border:1px solid transparent;color:#94b8b0;padding:8px 13px;border-radius:10px;font-size:13px;font-weight:700;cursor:pointer;white-space:nowrap}
.vb-tab.active{background:rgba(16,185,129,.16);color:#34d399;border-color:rgba(16,185,129,.4)}
.vb-pane{display:none}.vb-pane.active{display:block}
.vb-sec{font-size:18px;font-weight:800;color:#fff;margin:18px 0 10px}
.vb-card{background:#0b191b;border:1px solid #163832;border-radius:14px;padding:15px;margin-bottom:12px}
.vb-top{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px}
.vb-badge{background:rgba(16,185,129,.14);color:#34d399;border:1px solid rgba(16,185,129,.35);border-radius:999px;padding:3px 10px;font-size:11px;font-weight:800;text-transform:uppercase}
.vb-warn{background:rgba(245,158,11,.14);color:#fbbf24;border:1px solid rgba(245,158,11,.35);border-radius:999px;padding:3px 10px;font-size:11px;font-weight:800}
.vb-pct{font-size:20px;font-weight:900;color:#34d399}.vb-g{color:#34d399}
.vb-fix{font-size:16px;font-weight:800;color:#fff;margin:4px 0}
.vb-sub{font-size:12px;color:#8bb0a8;line-height:1.45}
.vb-box{display:flex;justify-content:space-between;align-items:center;background:#071214;border:1px solid #14332e;border-radius:10px;padding:9px 12px;margin:8px 0}
.vb-row{display:flex;justify-content:space-between;align-items:center;padding:8px 0;border-bottom:1px solid #132e2a;gap:10px}.vb-row:last-child{border-bottom:none}
.vb-r{text-align:right;white-space:nowrap}
.vb-sum{margin-top:10px;padding:9px 12px;background:#071214;border:1px solid #163832;border-radius:10px;font-size:12.5px;font-weight:700;color:#a7f3d0;display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px}
.vb-foot{margin-top:10px;padding-top:9px;border-top:1px solid #14332e;font-size:12px;color:#7fa39b;display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px}
.vb-pills{display:flex;gap:6px;overflow-x:auto;padding-bottom:6px;margin-bottom:10px}
.vb-pill{background:#0b191b;border:1px solid #163832;color:#b8d4ce;padding:5px 11px;border-radius:999px;font-size:12px;font-weight:600;white-space:nowrap;cursor:pointer}
.vb-pill.on{background:#10b981;color:#041310;border-color:#10b981;font-weight:800}
.vb-btn{background:rgba(16,185,129,.15);border:1px solid rgba(16,185,129,.4);color:#34d399;padding:6px 12px;border-radius:8px;font-size:12px;font-weight:700;cursor:pointer}
.vb-btn:hover{background:#10b981;color:#041310}
.vb-grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:8px 0}
.vb-cell{background:#071214;border:1px solid #14332e;border-radius:9px;padding:8px;text-align:center;font-size:12px}
.vb-tbl{width:100%;border-collapse:collapse;font-size:12px;margin-top:6px}
.vb-tbl th,.vb-tbl td{padding:7px 6px;border-bottom:1px solid #132e2a;text-align:center}
.vb-tbl th:first-child,.vb-tbl td:first-child{text-align:left}
.vb-in{background:#071214;border:1px solid #163832;color:#fff;padding:6px 10px;border-radius:8px;width:90px;font-weight:700}
"""

html = f"""
<div class="vb-shell" id="vb-8tab-app">
  <div class="vb-top"><span class="vb-sub">Odds updated Sat 5 Dec, 20:00</span><span class="vb-badge">GM V15 PRO · 8-Tab Engine</span></div>
  <div class="vb-nav" id="vb-nav">
    <button class="vb-tab active" data-t="matches">Matches</button>
    <button class="vb-tab" data-t="picks">Today's picks</button>
    <button class="vb-tab" data-t="likely">Likely</button>
    <button class="vb-tab" data-t="ai">AI predictions</button>
    <button class="vb-tab" data-t="value">Value</button>
    <button class="vb-tab" data-t="arbs">Arbs</button>
    <button class="vb-tab" data-t="acca">Accumulator (<span id="acca-cnt">0</span>)</button>
    <button class="vb-tab" data-t="bets">Bets (<span id="bets-cnt">0</span>)</button>
  </div>

  <div id="tab-matches" class="vb-pane active">
    <div class="vb-pills" id="m-dates"></div>
    <div class="vb-card"><div class="vb-top"><div><span class="vb-badge">Pick of the day</span> <span class="vb-sub">8 wins in a row · record 29–8</span></div><strong class="vb-g">73%</strong></div><div class="vb-fix">Trabzonspor v Çorum FK</div><div class="vb-sub">Football · Turkey Super League · Sun 6 Dec, 16:00 · Full time result: Trabzonspor · Best 1.43 at GTbets · fair odds 1.37 · EV +4.2% · Kelly stake 24.53 (2.5% of bankroll)</div></div>
    <div class="vb-card"><div class="vb-top"><span class="vb-badge">Enhanced Pick of the Day</span><span class="vb-sub">Today's arrives at 8:15am, on the morning's odds · record 25–6</span></div></div>
    <div class="vb-pills"><span class="vb-pill on" onclick="goTab('picks')">Today's accas · Daily Double, Treble, 4-fold and 5-fold ›</span><span class="vb-pill">Trends by league ›</span><span class="vb-pill">Confidence above 30%</span><span class="vb-pill">Confidence below no limit</span></div>
    <div id="matches-list"></div>
  </div>

  {TAB_PICKS}

  <div id="tab-likely" class="vb-pane">
    <div class="vb-pills"><span class="vb-pill on">Confidence above 60%</span><span class="vb-pill">Confidence below no limit</span><span class="vb-pill" onclick="goTab('picks')">Today's accas ›</span></div>
    <div class="vb-sub" style="margin-bottom:10px">Chances come from sharp bookmaker odds, which already price in team strength, form, history, injuries and line-ups. Likely isn't certain: an 80% pick still loses 1 time in 5.</div>
    <div id="likely-list"></div>
  </div>

  <div id="tab-ai" class="vb-pane">
    <div class="vb-sec">AI predictions</div>
    <div class="vb-sub" style="margin-bottom:10px">The chances here start from the sharp bookmaker odds and are moved by both teams' records this season, so they differ from the bookies'. Corners and cards have no bookmaker price here and start from the league's average.</div>
    <div class="vb-card">
      <div class="vb-fix">AI against the original predictions, last 7 days</div>
      <table class="vb-tbl"><tr><th>Market</th><th>AI</th><th>Original</th></tr>
      <tr><td>Match results</td><td><strong class="vb-g">50.5%</strong> 92 of 182</td><td>50.5% 92 of 182</td></tr>
      <tr><td>Both teams to score</td><td><strong class="vb-g">56.6%</strong> 82 of 145</td><td>55.9% 81 of 145</td></tr>
      <tr><td>Over / under 2.5 goals</td><td><strong class="vb-g">62.1%</strong> 90 of 145</td><td>58.6% 85 of 145</td></tr></table>
      <div class="vb-sub" style="margin-top:6px">Both graded on the same 182 finished matches. A few days of results can swing either way.</div>
    </div>
    <div id="ai-list"></div>
  </div>

  <div id="tab-value" class="vb-pane">
    <div class="vb-pills" id="v-filters"><button class="vb-pill on" onclick="renderValue(3,this)">EV ≥ 3%</button><button class="vb-pill" onclick="renderValue(5,this)">EV ≥ 5%</button><button class="vb-pill" onclick="renderValue(10,this)">EV ≥ 10%</button><span class="vb-pill">Confidence above 0%</span><span class="vb-pill">Confidence below no limit</span></div>
    <div id="value-list"></div>
  </div>

  <div id="tab-arbs" class="vb-pane">
    <div class="vb-card"><div class="vb-top"><strong>Total stake per arb</strong><input id="arb-stake" class="vb-in" type="number" value="100" oninput="renderArbs()"></div><div class="vb-sub">Prices are from the last odds update and can move or be withdrawn: check every price before betting, and place all legs quickly. Bookmakers may limit accounts that arb.</div></div>
    <div id="arbs-list"></div>
  </div>

  <div id="tab-acca" class="vb-pane">
    <div class="vb-sec">Accumulator</div>
    <div id="acca-box"></div>
  </div>

  <div id="tab-bets" class="vb-pane">
    <div class="vb-sub" style="margin-bottom:10px">Odds updated Sat 5 Dec, 20:00</div>
    <div id="bets-box"></div>
  </div>
</div>
<script>
{VB_DATA_JS}
let ACCA=[], BETS=[];
function goTab(id){{
  document.querySelectorAll('.vb-tab').forEach(b=>b.classList.toggle('active',b.dataset.t===id));
  document.querySelectorAll('.vb-pane').forEach(p=>p.classList.toggle('active',p.id==='tab-'+id));
}}
document.getElementById('vb-nav').onclick=e=>{{if(e.target.dataset.t)goTab(e.target.dataset.t);}};

function addAcca(m,pick,odd,pr){{
  if(!ACCA.some(x=>x.m===m&&x.pick===pick)) ACCA.push({{m,pick,odd:Number(odd),pr:Number(pr),on:true}});
  renderAcca();
}}
function trackBet(m,pick,odd,stake){{
  BETS.unshift({{m,pick,odd:Number(odd),stake:Number(stake)||10,st:'Pending'}});
  renderBets();
}}

function renderMatches(){{
  const dates=["Today","Tomorrow","Tue 8","Wed 9","Thu 10","Fri 11","Sat 12","Sun 13","Mon 14","Tue 15","Wed 16","Thu 17","Fri 18","Sat 19"];
  document.getElementById('m-dates').innerHTML=dates.map((d,i)=>`<span class="vb-pill ${{i===0?'on':''}}">${{d}}</span>`).join('');
  let cur='',out='';
  MATCHES_DATA.forEach(x=>{{
    if(x.lg!==cur){{cur=x.lg;out+=`<div class="vb-sec">${{cur}}</div>`;}}
    out+=`<div class="vb-card"><div class="vb-top"><span class="vb-sub">${{x.t}}</span>${{x.v?'<span class="vb-badge">1 value</span>':''}}</div>
    <div class="vb-fix">${{x.h}} <span class="vb-sub">Elo ${{x.he}}</span> v ${{x.a}} <span class="vb-sub">Elo ${{x.ae}}</span></div>
    <div class="vb-grid3"><div class="vb-cell">Home <strong>${{x.p[0]}}%</strong></div><div class="vb-cell">Draw <strong>${{x.p[1]}}%</strong></div><div class="vb-cell">Away <strong>${{x.p[2]}}%</strong></div></div>
    <div class="vb-sub" style="margin:6px 0"><strong>Goals:</strong> ${{x.g.join(' · ')}}</div>
    <button class="vb-btn" onclick="addAcca('${{x.h}} v ${{x.a}}','${{x.pick}}',${{x.odd}},${{x.pr}})">Add to acca</button></div>`;
  }});
  document.getElementById('matches-list').innerHTML=out;
}}

function renderLikely(){{
  document.getElementById('likely-list').innerHTML=LIKELY_DATA.map(x=>`<div class="vb-card">
    <div class="vb-top"><div><div class="vb-fix">${{x[0]}}</div><div class="vb-sub">Football · ${{x[1]}}</div></div><div class="vb-pct">${{x[2]}}%</div></div>
    <div class="vb-box"><span>Full time result: <strong>${{x[3]}}</strong></span><span class="vb-sub">Fair odds ${{x[4].toFixed(2)}} · best <strong class="vb-g">${{x[5].toFixed(2)}}</strong> at ${{x[6]}} (EV ${{x[7]}})</span></div>
    <button class="vb-btn" onclick="addAcca('${{x[0]}}','Full time result: ${{x[3]}}',${{x[5]}},${{x[2]}})">Add to acca</button></div>`).join('');
}}

function renderAI(){{
  let cur='',out='';
  AI_DATA.forEach(x=>{{
    if(x[0]!==cur){{cur=x[0];out+=`<div class="vb-sec">${{cur}}</div>`;}}
    const cols=["Home","Draw","Away","BTTS","Over 2.5","Corners 10+","Cards 4+"];
    out+=`<div class="vb-card"><div class="vb-top"><div><div class="vb-fix">${{x[1]}}</div><div class="vb-sub">${{x[2]}} · Pick: <strong class="vb-g">${{x[3]}}</strong></div></div><button class="vb-btn" onclick="addAcca('${{x[1]}}','${{x[3]}}',${{x[4]}},${{x[5]}})">Add to acca</button></div>
    <table class="vb-tbl"><tr>${{cols.map(c=>`<th>${{c}}</th>`).join('')}}</tr><tr>${{x[6].map(c=>`<td><strong class="vb-g">${{c[0]}}</strong><div class="vb-sub">${{c[1]}}</div></td>`).join('')}}</tr></table>
    <div class="vb-sub" style="margin-top:8px">${{x[7]}}</div></div>`;
  }});
  document.getElementById('ai-list').innerHTML=out;
}}

function renderValue(minEv,el){{
  if(el){{document.querySelectorAll('#v-filters .vb-pill').forEach(b=>b.classList.remove('on'));el.classList.add('on');}}
  document.getElementById('value-list').innerHTML=VALUE_DATA.filter(x=>x.ev>=minEv).map(x=>`<div class="vb-card">
    <div class="vb-top"><div class="vb-fix">${{x.m}}</div>${{x.ls?'<span class="vb-warn">Long shot: not recommended</span>':`<span class="vb-badge">EV +${{x.ev.toFixed(1)}}%</span>`}}</div>
    <div class="vb-sub">${{x.sub}}<br>Full time result: <strong>${{x.pick}}</strong> · Chance ${{x.ch}}% · fair odds ${{x.fair.toFixed(2)}} (Pinnacle) · EV +${{x.ev.toFixed(1)}}%</div>
    ${{x.ls?'<div class="vb-sub" style="color:#fbbf24;margin-top:4px">Wins less than 1 time in 3: expect long losing runs. Only for small stakes you can afford to lose.</div>':''}}
    <div class="vb-sub" style="margin-top:6px">Where to bet (any odds ≥ ${{x.min.toFixed(2)}}): ${{x.books.map(b=>`<strong>${{b[0]}}</strong> <span class="vb-g">${{b[1].toFixed(2)}}</span> (EV ${{b[2]}})`).join(' · ')}}<br>Kelly stake ${{x.kelly}}</div>
    <div style="margin-top:8px;display:flex;gap:8px"><button class="vb-btn" onclick="trackBet('${{x.m}}','${{x.pick}}',${{x.books[0][1]}},10)">Track bet</button><button class="vb-btn" onclick="addAcca('${{x.m}}','${{x.pick}}',${{x.books[0][1]}},${{x.ch}})">Add to acca</button></div></div>`).join('');
}}

function renderArbs(){{
  const tot=Math.max(1,Number(document.getElementById('arb-stake').value)||100);
  document.getElementById('arbs-list').innerHTML=ARBS_DATA.map(x=>{{
    const inv=x[3].reduce((s,o)=>s+1/o[1],0);
    const legs=x[3].map(o=>{{const st=(tot*(1/o[1])/inv);return `<div class="vb-cell"><strong>${{st.toFixed(2)}}</strong><div class="vb-sub">on ${{o[0]}}</div><strong class="vb-g">${{o[1].toFixed(2)}}</strong> <span class="vb-sub">at ${{o[2]}}</span></div>`;}}).join('');
    const ret=tot/inv, prof=ret-tot;
    return `<div class="vb-card"><div class="vb-top"><div class="vb-fix">${{x[0]}}</div><span class="vb-badge">${{x[1]}}</span></div><div class="vb-sub">${{x[2]}} · Full time result</div><div class="vb-grid3">${{legs}}</div><div class="vb-sum"><span>Returns at least ${{ret.toFixed(2)}} whichever wins</span><span>profit ${{prof.toFixed(2)}} on ${{tot.toFixed(2)}}</span></div></div>`;
  }}).join('');
}}

function renderAcca(){{
  document.getElementById('acca-cnt').textContent=ACCA.length;
  const box=document.getElementById('acca-box');
  if(!ACCA.length){{box.innerHTML='<div class="vb-card"><div class="vb-sub">Nothing here yet. Tap "Add to acca" next to a match, on any page. Then come back and tick two or more to make an accumulator.</div></div>';return;}}
  const sel=ACCA.filter(x=>x.on);
  const comb=sel.reduce((a,b)=>a*b.odd,1);
  const prob=sel.reduce((a,b)=>a*(b.pr/100),1)*100;
  box.innerHTML='<div class="vb-card">'+ACCA.map((x,i)=>`<div class="vb-row"><label style="display:flex;gap:8px;align-items:center"><input type="checkbox" ${{x.on?'checked':''}} onchange="ACCA[${{i}}].on=this.checked;renderAcca()"><div><strong>${{x.pick}}</strong><div class="vb-sub">${{x.m}}</div></div></label><div class="vb-r"><strong class="vb-g">${{x.odd.toFixed(2)}}</strong><div class="vb-sub">${{x.pr}}%</div></div></div>`).join('')
  +(sel.length>=2?`<div class="vb-sum"><span>${{sel.length}}-fold Acca odds ${{comb.toFixed(2)}}</span><span>Model chance ${{prob.toFixed(1)}}%</span></div><div style="margin-top:10px;display:flex;gap:8px"><button class="vb-btn" onclick="trackBet('${{sel.length}}-Fold Accumulator',ACCA.filter(x=>x.on).map(x=>x.pick).join(' + '),${{comb.toFixed(2)}},10);goTab('bets')">Track accumulator</button><button class="vb-btn" onclick="ACCA=[];renderAcca()">Clear</button></div>`:'<div class="vb-sub" style="margin-top:8px">Tick two or more selections to build your accumulator.</div>')+'</div>';
}}

function renderBets(){{
  document.getElementById('bets-cnt').textContent=BETS.length;
  const box=document.getElementById('bets-box');
  if(!BETS.length){{box.innerHTML='<div class="vb-card"><div class="vb-sub">No bets yet. Tap "Track bet" on a value bet or a match, or "Add to acca" to build an accumulator.</div></div>';return;}}
  box.innerHTML=BETS.map((b,i)=>`<div class="vb-card"><div class="vb-top"><div><div class="vb-fix">${{b.m}}</div><div class="vb-sub">${{b.pick}} @ <strong class="vb-g">${{b.odd.toFixed(2)}}</strong> · Stake ${{b.stake.toFixed(2)}}</div></div><span class="vb-badge">${{b.st}}</span></div>
  <div style="display:flex;gap:6px"><button class="vb-btn" onclick="BETS[${{i}}].st='Won';renderBets()">Won</button><button class="vb-btn" onclick="BETS[${{i}}].st='Lost';renderBets()">Lost</button><button class="vb-btn" onclick="BETS.splice(${{i}},1);renderBets()">Remove</button></div></div>`).join('');
}}

renderMatches();renderLikely();renderAI();renderValue(3);renderArbs();renderAcca();renderBets();
</script>
"""

if "vb-8tab-app" not in t and "</style>" in t and "</body>" in t:
    t = t.replace("</style>", css + "\n</style>", 1)
    t = t.replace("</body>", html + "\n</body>", 1)

ast.parse(t)
p.write_text(t, "utf-8")
print("ALL_8_TABS_OK")
