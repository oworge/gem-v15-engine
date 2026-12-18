<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>GEM V15.0 ? Autonomous Quantitative Engine</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; }
        :root {
            --bg: #0f1419; --bg2: #1a1f2e; --bg3: #242b3d;
            --text: #e8eaf0; --muted: #8b949e; --border: #2d3748;
            --green: #10b981; --green-bg: rgba(16,185,129,0.08);
            --blue: #3b82f6; --gold: #f59e0b; --red: #ef4444;
            --ev-low: #3b82f6; --ev-med: #10b981; --ev-high: #f59e0b;
        }
        body { background: var(--bg); color: var(--text); min-height: 100vh; line-height: 1.5; }
        .container { max-width: 1400px; margin: 0 auto; padding: 20px; }
        
        header { background: var(--bg2); border-bottom: 1px solid var(--border); padding: 20px 0; margin-bottom: 24px; }
        .header-inner { max-width: 1400px; margin: 0 auto; padding: 0 20px; }
        h1 { font-size: 22px; font-weight: 700; color: var(--green); margin-bottom: 4px; }
        .subtitle { font-size: 13px; color: var(--muted); display: flex; gap: 20px; flex-wrap: wrap; margin-top: 8px; align-items: center; }
        .sync-btn { background: var(--bg3); border: 1px solid var(--border); color: var(--text); padding: 6px 14px; border-radius: 6px; cursor: pointer; font-size: 13px; transition: all 0.2s; }
        .sync-btn:hover { background: var(--green); color: white; border-color: var(--green); }
        
        .stats-bar { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 12px; margin-bottom: 24px; }
        .stat-card { background: var(--bg2); border: 1px solid var(--border); border-radius: 8px; padding: 14px 16px; }
        .stat-label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; color: var(--muted); margin-bottom: 4px; }
        .stat-value { font-size: 22px; font-weight: 700; }
        .stat-value.green { color: var(--green); }
        .stat-value.blue { color: var(--blue); }
        .stat-value.gold { color: var(--gold); }
        
        .section-label { font-size: 12px; text-transform: uppercase; letter-spacing: 1px; color: var(--muted); margin: 24px 0 8px; }
        .tabs-league, .tabs-market { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 16px; }
        .tab { padding: 6px 14px; border-radius: 6px; font-size: 13px; background: transparent; border: 1px solid transparent; color: var(--muted); cursor: pointer; transition: all 0.2s; }
        .tab:hover { background: var(--bg3); color: var(--text); }
        .tab.active { background: var(--green-bg); color: var(--green); border-color: var(--green); font-weight: 600; }
        
        .acc-card { background: linear-gradient(135deg, rgba(16,185,129,0.08), rgba(59,130,246,0.05)); border: 1px solid var(--green); border-radius: 10px; padding: 20px; margin-bottom: 28px; }
        .acc-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; flex-wrap: wrap; gap: 10px; }
        .acc-title { font-size: 16px; font-weight: 600; color: var(--green); }
        .acc-meta { font-size: 12px; color: var(--muted); background: rgba(0,0,0,0.2); padding: 4px 10px; border-radius: 4px; }
        .acc-legs { display: flex; flex-direction: column; gap: 10px; margin-bottom: 16px; }
        .acc-leg { display: grid; grid-template-columns: 40px 1fr 100px 100px; gap: 12px; align-items: center; font-size: 14px; }
        .leg-num { background: var(--green); color: white; width: 26px; height: 26px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 12px; }
        .leg-match { font-weight: 500; }
        .leg-odds { text-align: right; font-weight: 600; color: var(--gold); }
        .leg-ev { text-align: right; font-size: 12px; color: var(--green); }
        .acc-footer { display: flex; justify-content: space-between; align-items: center; padding-top: 12px; border-top: 1px dashed var(--border); font-size: 14px; }
        .acc-total { font-weight: 700; font-size: 16px; }
        .acc-return { color: var(--green); font-weight: 600; }
        
        .league-section { margin-bottom: 28px; }
        .league-header { display: flex; align-items: center; gap: 10px; margin-bottom: 12px; padding-bottom: 8px; border-bottom: 1px solid var(--border); }
        .league-name { font-size: 15px; font-weight: 600; }
        .league-count { font-size: 11px; background: var(--bg3); padding: 2px 8px; border-radius: 10px; color: var(--muted); }
        
        table { width: 100%; border-collapse: collapse; font-size: 13px; }
        th { text-align: left; padding: 10px 12px; font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; color: var(--muted); border-bottom: 1px solid var(--border); background: var(--bg2); }
        td { padding: 12px; border-bottom: 1px solid var(--border); vertical-align: middle; }
        tr:hover td { background: var(--bg2); }
        .time-col { color: var(--muted); font-family: monospace; white-space: nowrap; }
        .match-col { font-weight: 500; min-width: 200px; }
        .market-col { color: var(--blue); font-size: 12px; }
        .xg-col { color: var(--muted); font-size: 12px; font-family: monospace; }
        .prob-col { text-align: center; }
        .ev-col { text-align: right; font-weight: 600; white-space: nowrap; }
        .ev-low { color: var(--ev-low); }
        .ev-med { color: var(--ev-med); }
        .ev-high { color: var(--ev-high); }
        .odds-col { text-align: right; font-weight: 600; color: var(--gold); font-size: 14px; white-space: nowrap; }
        .status-col { text-align: center; }
        .status-badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 10px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px; background: var(--green-bg); color: var(--green); border: 1px solid rgba(16,185,129,0.2); }
        .empty-state { text-align: center; padding: 60px 20px; color: var(--muted); }
        @media(max-width: 900px) {
            table { display: block; overflow-x: auto; }
            .acc-leg { grid-template-columns: 30px 1fr 80px 80px; font-size: 13px; }
        }
    </style>
</head>
<body>
    <header>
        <div class="header-inner">
            <h1>? GEM V15.0 ? Autonomous Quantitative Engine</h1>
            <div class="subtitle">
                <span>?? Slate Date: <strong id="slate-date">2026-12-01</strong></span>
                <span>?? Synced: <strong id="sync-time">?</strong></span>
                <span>?? Feed: <strong>ESPN Live Global Soccer Feed</strong></span>
                <button class="sync-btn" onclick="location.reload()">?? Force Sync Now</button>
            </div>
        </div>
    </header>

    <div class="container">
        <div class="stats-bar">
            <div class="stat-card"><div class="stat-label">Total Fixtures</div><div class="stat-value blue" id="total-fixtures">?</div></div>
            <div class="stat-card"><div class="stat-label">Value Picks</div><div class="stat-value green" id="value-picks">?</div></div>
            <div class="stat-card"><div class="stat-label">Avg EV</div><div class="stat-value gold" id="avg-ev">?</div></div>
            <div class="stat-card"><div class="stat-label">Highest EV</div><div class="stat-value gold" id="max-ev">?</div></div>
            <div class="stat-card"><div class="stat-label">Leagues</div><div class="stat-value blue" id="league-count">?</div></div>
            <div class="stat-card"><div class="stat-label">Markets</div><div class="stat-value blue" id="market-count">?</div></div>
        </div>

        <div class="acc-card" id="acc-card" style="display: none;">
            <div class="acc-header">
                <div class="acc-title">?? Default 3-Fold Core Accumulator</div>
                <div class="acc-meta">1.70+ Value & +EV Gate ? AUTO-CALIBRATED</div>
            </div>
            <div class="acc-legs" id="acc-legs"></div>
            <div class="acc-footer">
                <span>Combined Decimal Odds</span>
                <span class="acc-total" id="acc-odds">?</span>
                <span>?10 Stake Return</span>
                <span class="acc-return" id="acc-return">?</span>
            </div>
        </div>

        <div class="section-label">?? Filter by League</div>
        <div class="tabs-league" id="league-tabs">
            <button class="tab active" data-league="all">?? All Leagues</button>
        </div>

        <div class="section-label">?? Filter by Market</div>
        <div class="tabs-market" id="market-tabs">
            <button class="tab active" data-market="all">?? All Markets</button>
        </div>

        <div id="picks-container"></div>
    </div>

    <script>
        let allData = { picks: [] };
        let activeLeague = 'all';
        let activeMarket = 'all';

        document.getElementById('sync-time').textContent = new Date().toLocaleString('en-GB', { timeZone: 'GMT' });
        document.getElementById('slate-date').textContent = new Date().toISOString().split('T')[0];

        async function loadData() {
            try {
                const res = await fetch('/api/dashboard-data');
                allData = await res.json();
                if (!allData.picks) allData.picks = [];
                buildTabs();
                updateStats();
                buildAccumulator();
                renderPicks();
            } catch (e) {
                document.getElementById('picks-container').innerHTML = `
                    <div class="empty-state">
                        <h3>? Waiting for data...</h3>
                        <p style="margin-top:10px;">Run in PowerShell: <code style="background:var(--bg2);padding:4px 8px;border-radius:4px;">python global_all_markets.py</code></p>
                    </div>
                `;
            }
        }

        function buildTabs() {
            const leagues = [...new Set(allData.picks.map(p => p.league_group).filter(Boolean))].sort();
            const markets = [...new Set(allData.picks.map(p => p.market_category).filter(Boolean))].sort();
            
            const leagueContainer = document.getElementById('league-tabs');
            const marketContainer = document.getElementById('market-tabs');
            
            leagueContainer.querySelectorAll(':not([data-league="all"])').forEach(n => n.remove());
            marketContainer.querySelectorAll(':not([data-market="all"])').forEach(n => n.remove());
            
            leagues.forEach(lg => {
                const btn = document.createElement('button');
                btn.className = 'tab';
                btn.dataset.league = lg;
                btn.textContent = lg;
                btn.onclick = () => setLeague(lg);
                leagueContainer.appendChild(btn);
            });

            markets.forEach(mk => {
                const btn = document.createElement('button');
                btn.className = 'tab';
                btn.dataset.market = mk;
                btn.textContent = mk;
                btn.onclick = () => setMarket(mk);
                marketContainer.appendChild(btn);
            });

            document.querySelector('#league-tabs [data-league="all"]').onclick = () => setLeague('all');
            document.querySelector('#market-tabs [data-market="all"]').onclick = () => setMarket('all');
        }

        function setLeague(lg) {
            activeLeague = lg;
            document.querySelectorAll('#league-tabs .tab').forEach(t => t.classList.toggle('active', t.dataset.league === lg));
            renderPicks();
        }

        function setMarket(mk) {
            activeMarket = mk;
            document.querySelectorAll('#market-tabs .tab').forEach(t => t.classList.toggle('active', t.dataset.market === mk));
            renderPicks();
        }

        function updateStats() {
            const picks = allData.picks;
            const evs = picks.map(p => p.ev_pct).filter(e => e > 0);
            document.getElementById('total-fixtures').textContent = picks.length;
            document.getElementById('value-picks').textContent = picks.length;
            document.getElementById('avg-ev').textContent = evs.length ? (evs.reduce((a,b)=>a+b,0)/evs.length).toFixed(1)+'%' : '?';
            document.getElementById('max-ev').textContent = evs.length ? '+' + Math.max(...evs).toFixed(1)+'%' : '?';
            document.getElementById('league-count').textContent = new Set(picks.map(p => p.league_raw || p.league)).size;
            document.getElementById('market-count').textContent = new Set(picks.map(p => p.market_category)).size;
        }

        function buildAccumulator() {
            const valid = allData.picks.filter(p => 
                p.ev_pct >= 5.0 && p.odds >= 1.70 && p.odds <= 3.15
            ).sort((a,b) => b.ev_pct - a.ev_pct).slice(0,3);

            const card = document.getElementById('acc-card');
            if (valid.length === 3) {
                card.style.display = 'block';
                const container = document.getElementById('acc-legs');
                container.innerHTML = '';
                let totalOdds = 1;
                valid.forEach((p, i) => {
                    totalOdds *= p.odds;
                    container.innerHTML += `
                        <div class="acc-leg">
                            <span class="leg-num">${i+1}</span>
                            <span class="leg-match"><strong>${p.fixture}</strong><br>${p.selection}</span>
                            <span class="leg-odds">@ ${p.odds.toFixed(2)}</span>
                            <span class="leg-ev">+${p.ev_pct.toFixed(1)}% EV</span>
                        </div>
                    `;
                });
                document.getElementById('acc-odds').textContent = totalOdds.toFixed(2) + ' (' + (totalOdds-1).toFixed(2) + '/1)';
                document.getElementById('acc-return').textContent = '?' + (10 * totalOdds).toFixed(2);
            } else {
                card.style.display = 'none';
            }
        }

        function getEvClass(ev) {
            if (ev >= 5.5) return 'ev-high';
            if (ev >= 3.0) return 'ev-med';
            return 'ev-low';
        }

        function renderPicks() {
            const container = document.getElementById('picks-container');
            let filtered = allData.picks;
            
            if (activeLeague !== 'all') {
                filtered =

cd C:\Users\georg\gem-v15-live
if (-not (Test-Path "templates")) { mkdir templates }

python -c "
html = '''<!DOCTYPE html>
<html lang=\"en\">
<head>
    <meta charset=\"UTF-8\">
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">
    <title>GEM V15.0 ? Autonomous Quantitative Engine</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; font-family: 'Segoe UI', system-ui, sans-serif; }
        :root {
            --bg: #0f1419; --bg2: #1a1f2e; --bg3: #242b3d;
            --text: #e8eaf0; --muted: #8b949e; --border: #2d3748;
            --green: #10b981; --green-bg: rgba(16,185,129,0.08);
            --blue: #3b82f6; --gold: #f59e0b;
        }
        body { background: var(--bg); color: var(--text); min-height: 100vh; padding: 20px; }
        .container { max-width: 1400px; margin: 0 auto; }
        header { background: var(--bg2); border-bottom: 1px solid var(--border); padding: 20px; margin-bottom: 24px; border-radius: 8px; }
        h1 { font-size: 20px; color: var(--green); margin-bottom: 8px; }
        .subtitle { font-size: 13px; color: var(--muted); display: flex; gap: 20px; flex-wrap: wrap; }
        .sync-btn { background: var(--bg3); border: 1px solid var(--border); color: var(--text); padding: 6px 14px; border-radius: 6px; cursor: pointer; }
        .sync-btn:hover { background: var(--green); color: white; }
        .stats { display: grid; grid-template-columns: repeat(6, 1fr); gap: 12px; margin-bottom: 24px; }
        .stat { background: var(--bg2); border: 1px solid var(--border); border-radius: 8px; padding: 14px; text-align: center; }
        .stat-label { font-size: 11px; text-transform: uppercase; color: var(--muted); margin-bottom: 4px; }
        .stat-val { font-size: 22px; font-weight: 700; }
        .green { color: var(--green); } .blue { color: var(--blue); } .gold { color: var(--gold); }
        .acc-card { background: linear-gradient(135deg, rgba(16,185,129,0.08), rgba(59,130,246,0.05)); border: 1px solid var(--green); border-radius: 10px; padding: 20px; margin-bottom: 24px; }
        .acc-title { font-size: 16px; font-weight: 600; color: var(--green); margin-bottom: 12px; }
        .acc-row { display: grid; grid-template-columns: 40px 1fr 120px 120px; gap: 10px; padding: 8px 0; border-bottom: 1px dashed var(--border); align-items: center; }
        .acc-row:last-child { border-bottom: none; }
        .acc-num { background: var(--green); color: white; width: 24px; height: 24px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 700; }
        .acc-odds { text-align: right; font-weight: 600; color: var(--gold); }
        .acc-ev { text-align: right; color: var(--green); font-size: 13px; }
        .acc-total { display: flex; justify-content: space-between; margin-top: 10px; padding-top: 10px; font-size: 16px; font-weight: 600; }
        .tabs { display: flex; flex-wrap: wrap; gap: 6px; margin: 16px 0; }
        .tab { padding: 6px 14px; border-radius: 6px; font-size: 13px; background: transparent; border: none; color: var(--muted); cursor: pointer; }
        .tab:hover { background: var(--bg3); color: var(--text); }
        .tab.active { background: var(--green-bg); color: var(--green); font-weight: 600; }
        table { width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 16px; }
        th { text-align: left; padding: 10px 12px; font-size: 11px; text-transform: uppercase; color: var(--muted); border-bottom: 1px solid var(--border); background: var(--bg2); }
        td { padding: 12px; border-bottom: 1px solid var(--border); }
        tr:hover td { background: var(--bg2); }
        .time { color: var(--muted); font-family: monospace; }
        .ev { font-weight: 600; color: var(--green); text-align: right; }
        .odds { font-weight: 600; color: var(--gold); text-align: right; }
        .league-header { font-size: 15px; font-weight: 600; margin: 24px 0 8px; padding-bottom: 6px; border-bottom: 1px solid var(--border); }
    </style>
</head>
<body>
    <div class=\"container\">
        <header>
            <h1>? GEM V15.0 ? Autonomous Quantitative Engine</h1>
            <div class=\"subtitle\">
                <span>?? 2026-12-01</span>
                <span>?? <span id=\"stime\">--:--</span> GMT</span>
                <span>?? ESPN Live Global Soccer Feed</span>
                <button class=\"sync-btn\" onclick=\"location.reload()\">?? Force Sync</button>
            </div>
        </header>

        <div class=\"stats\">
            <div class=\"stat\"><div class=\"stat-label\">Total Fixtures</div><div class=\"stat-val blue\" id=\"total\">--</div></div>
            <div class=\"stat\"><div class=\"stat-label\">Value Picks</div><div class=\"stat-val green\" id=\"vpicks\">--</div></div>
            <div class=\"stat\"><div class=\"stat-label\">Avg EV</div><div class=\"stat-val gold\" id=\"avgev\">--</div></div>
            <div class=\"stat\"><div class=\"stat-label\">Highest EV</div><div class=\"stat-val gold\" id=\"maxev\">--</div></div>
            <div class=\"stat\"><div class=\"stat-label\">Leagues</div><div class=\"stat-val blue\" id=\"nleague\">--</div></div>
            <div class=\"stat\"><div class=\"stat-label\">Markets</div><div class=\"stat-val blue\" id=\"nmarket\">--</div></div>
        </div>

        <div class=\"acc-card\" id=\"acc\" style=\"display:none;\">
            <div class=\"acc-title\">?? Default 3-Fold Core Accumulator ? 1.70+ & +EV Gate</div>
            <div id=\"accbody\"></div>
            <div class=\"acc-total\">
                <span>Combined Odds</span>
                <span id=\"accodds\">--</span>
                <span>?10 Return</span>
                <span class=\"green\" id=\"accret\">--</span>
            </div>
        </div>

        <div>
            <strong style=\"color:var(--muted);font-size:12px;\">?? Filter by League:</strong>
            <div class=\"tabs\" id=\"ltabs\"><button class=\"tab active\" data-lg=\"all\">All Leagues</button></div>
        </div>
        <div>
            <strong style=\"color:var(--muted);font-size:12px;\">?? Filter by Market:</strong>
            <div class=\"tabs\" id=\"mtabs\"><button class=\"tab active\" data-mk=\"all\">All Markets</button></div>
        </div>

        <div id=\"content\"><p style=\"text-align:center;color:var(--muted);padding:40px;\">? Loading data...</p></div>
    </div>

    <script>
        let data = {picks:[]}, al=\"all\", am=\"all\";
        document.getElementById('stime').textContent = new Date().toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'});

        async function load(){
            try{
                const r=await fetch('/api/dashboard-data');
                data=await r.json();
                if(!data.picks)data.picks=[];
                buildTabs();
                updateStats();
                buildAcc();
                render();
            }catch(e){
                document.getElementById('content').innerHTML='<p style=\"text-align:center;color:var(--muted);padding:40px;\">? Run: python global_all_markets.py</p>';
            }
        }

        function buildTabs(){
            const lgs=[...new Set(data.picks.map(p=>p.league_group||''))].filter(x=>x).sort();
            const mks=[...new Set(data.picks.map(p=>p.market_category||''))].filter(x=>x).sort();
            const lb=document.getElementById('ltabs'), mb=document.getElementById('mtabs');
            lb.querySelectorAll(':not([data-lg=\"all\"])').forEach(n=>n.remove());
            mb.querySelectorAll(':not([data-mk=\"all\"])').forEach(n=>n.remove());
            lgs.forEach(l=>{const b=document.createElement('button');b.className='tab';b.dataset.lg=l;b.textContent=l;b.onclick=()=>setL(l);lb.appendChild(b);});
            mks.forEach(m=>{const b=document.createElement('button');b.className='tab';b.dataset.mk=m;b.textContent=m;b.onclick=()=>setM(m);mb.appendChild(b);});
            document.querySelector('#ltabs [data-lg=\"all\"]').onclick=()=>setL('all');
            document.querySelector('#mtabs [data-mk=\"all\"]').onclick=()=>setM('all');
        }

        function setL(l){al=l;document.querySelectorAll('#ltabs .tab').forEach(t=>t.classList.toggle('active',t.dataset.lg===l));render();}
        function setM(m){am=m;document.querySelectorAll('#mtabs .tab').forEach(t=>t.classList.toggle('active',t.dataset.mk===m));render();}

        function updateStats(){
            const p=data.picks, evs=p.map(x=>x.ev_pct||0).filter(e=>e>0);
            document.getElementById('total').textContent=p.length;
            document.getElementById('vpicks').textContent=p.length;
            document.getElementById('avgev').textContent=evs.length?(evs.reduce((a,b)=>a+b,0)/evs.length).toFixed(1)+'%':'--';
            document.getElementById('maxev').textContent=evs.length?'+'+Math.max(...evs).toFixed(1)+'%':'--';
            document.getElementById('nleague').textContent=new Set(p.map(x=>x.league||'?')).size;
            document.getElementById('nmarket').textContent=new Set(p.map(x=>x.market_category||'?')).size;
        }

        function buildAcc(){
            const v=data.picks.filter(p=>(p.ev_pct||0)>=5&&(p.odds||0)>=1.7&&(p.odds||0)<=3.15).sort((a,b)=>(b.ev_pct||0)-(a.ev_pct||0)).slice(0,3);
            const c=document.getElementById('acc');
            if(v.length===3){
                c.style.display='block';
                let o=1,h='';
                v.forEach((p,i)=>{o*=p.odds||1;h+='<div class=\"acc-row\"><span class=\"acc-num\">'+(i+1)+'</span><div><strong>'+(p.fixture||'')+'</strong><br>'+(p.selection||'')+'</div><span class=\"acc-odds\">@ '+(p.odds||0).toFixed(2)+'</span><span class=\"acc-ev\">+'+(p.ev_pct||0).toFixed(1)+'% EV</span></div>';});
                document.getElementById('accbody').innerHTML=h;
                document.getElementById('accodds').textContent=o.toFixed(2)+' ('+(o-1).toFixed(2)+'/1)';
                document.getElementById('accret').textContent='?'+(10*o).toFixed(2);
            }else{c.style.display='none';}
        }

        function render(){
            let f=data.picks;
            if(al!=='all')f=f.filter(p=>(p.league_group||'')===al);
            if(am!=='all')f=f.filter(p=>(p.market_category||'')===am);
            const bylg={};
            f.forEach(p=>{const g=p.league_group||'Other';if(!bylg[g])bylg[g]=[];bylg[g].push(p);});
            let html='';
            for(const [lg,ps] of Object.entries(bylg).sort()){
                html+='<div class=\"league-header\">'+lg+' <span style=\"font-size:12px;color:var(--muted);font-weight:normal;\">('+ps.length+')</span></div><table><tr><th>Time</th><th>Fixture</th><th>Market</th><th>xG</th><th>Prob</th><th>EV</th><th>Odds</th></tr>';
                ps.sort((a,b)=>(a.time||'').localeCompare(b.time||'')).forEach(p=>{
                    html+='<tr><td class=\"time\">'+(p.time||'')+'</td><td>'+(p.fixture||'')+'</td><td style=\"color:var(--blue);font-size:12px;\">'+(p.market||'')+' ? '+(p.selection||'')+'</td><td style=\"color:var(--muted);font-size:12px;font-family:monospace;\">'+(p.xg||'')+'</td><td style=\"text-align:center;\">'+(p.prob||'')+'%</td><td class=\"ev\">+'+(p.ev_pct||0).toFixed(1)+'%</td><td class=\"odds\">@ '+(p.odds||0).toFixed(2)+'</td></tr>';
                });
                html+='</table>';
            }
            document.getElementById('content').innerHTML=html||'<p style=\"text-align:center;color:var(--muted);padding:40px;\">No picks match your filters</p>';
        }
        load();
    </script>
</body>
</html>'''
with open('templates/dashboard.html','w',encoding='utf-8')as f:
    f.write(html)
print('? Saved: templates/dashboard.html ? Ready!')
"
# Press Ctrl+C in the old PowerShell window first, then:
python app.py
cd C:\Users\georg\gem-v15-live

python -c "
# Update global_all_markets.py or create a quick filter script
code = '''
import json

MIN_EV = 5.0  # ? Only show picks +5.0% EV or higher

# Load your daily picks
try:
    with open('daily_auto_slip.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
except FileNotFoundError:
    print('? File not found: daily_auto_slip.json')
    exit(1)

if isinstance(data, dict) and 'data' in data:
        picks = data['data']
else:
        picks = data if isinstance(data, list) else []

# Filter: keep only +5.0% EV and above
filtered = []
removed = 0
for p in picks:
    ev = float(p.get('ev_pct', p.get('ev', 0)) or 0)
    if ev >= MIN_EV:
        filtered.append(p)
    else:
        removed += 1

# Also update accumulator selection ? top 3 highest EV in the band
acc_candidates = sorted(filtered, key=lambda x: -float(x.get('ev_pct', x.get('ev', 0))))[:3]
if len(acc_candidates) == 3:
    acc_odds = 1.0
    for pick in acc_candidates:
        acc_odds *= float(pick.get('odds', 2.0))
    print(f'?? TOP 3-FOLD ACCUMULATOR (+5%+ EV only):')
    for i, a in enumerate(acc_candidates, 1):
        print(f'  #{i} +{a.get(\"ev_pct\", a.get(\"ev\", 0))}% | {a.get(\"fixture\", \"\")} | {a.get(\"market\", \"\")} @ {a.get(\"odds\", \"\")}')
    print(f'  Combined Odds: {acc_odds:.2f} | ?10 Returns: ?{(10*acc_odds):.2f}')

# Save filtered output
output = {
    'total_picks': len(picks),
    'showed_picks': len(filtered),
    'removed_picks': removed,
    'min_ev_threshold': f'+{MIN_EV}%',
    'picks': filtered
}

with open('dashboard_picks.json', 'w', encoding='utf-8') as f:
    json.dump(output, f, indent=2)

print(f'\\n? FILTER UPDATED: Minimum EV = +{MIN_EV}%')
print(f'?? Total loaded: {len(picks)} | Showing: {len(filtered)} | Removed: {removed}')
'''

with open('filter_ev5.py', 'w', encoding='utf-8') as f:
    f.write(code)

print('? Created: filter_ev5.py ? Minimum EV = +5.0%')
"

cd C:\Users\georg\gem-v15-live

python -c "
html = '''<!DOCTYPE html>
<html lang=\"en\">
<head>
    <meta charset=\"UTF-8\">
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">
    <title>GEM V15.0 ? Autonomous Quantitative Engine</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; font-family: 'Segoe UI', system-ui, sans-serif; }
        :root {
            --bg: #0f1419; --bg2: #1a1f2e; --bg3: #242b3d;
            --text: #e8eaf0; --muted: #8b949e; --border: #2d3748;
            --green: #10b981; --green-bg: rgba(16,185,129,0.08);
            --blue: #3b82f6; --gold: #f59e0b;
        }
        body { background: var(--bg); color: var(--text); min-height: 100vh; padding: 20px; }
        .container { max-width: 1400px; margin: 0 auto; }
        header { background: var(--bg2); border-bottom: 1px solid var(--border); padding: 20px; margin-bottom: 24px; border-radius: 8px; }
        h1 { font-size: 20px; color: var(--green); margin-bottom: 8px; }
        .subtitle { font-size: 13px; color: var(--muted); display: flex; gap: 20px; flex-wrap: wrap; align-items: center; }
        .sync-btn { background: var(--bg3); border: 1px solid var(--border); color: var(--text); padding: 6px 14px; border-radius: 6px; cursor: pointer; }
        .sync-btn:hover { background: var(--green); color: white; }
        .ev-badge { background: var(--green-bg); color: var(--green); padding: 4px 10px; border-radius: 4px; font-weight: 600; font-size: 12px; border: 1px solid rgba(16,185,129,0.2); }
        .stats { display: grid; grid-template-columns: repeat(6, 1fr); gap: 12px; margin-bottom: 24px; }
        .stat { background: var(--bg2); border: 1px solid var(--border); border-radius: 8px; padding: 14px; text-align: center; }
        .stat-label { font-size: 11px; text-transform: uppercase; color: var(--muted); margin-bottom: 4px; }
        .stat-val { font-size: 22px; font-weight: 700; }
        .green { color: var(--green); } .blue { color: var(--blue); } .gold { color: var(--gold); }
        .acc-card { background: linear-gradient(135deg, rgba(16,185,129,0.08), rgba(59,130,246,0.05)); border: 1px solid var(--green); border-radius: 10px; padding: 20px; margin-bottom: 24px; }
        .acc-title { font-size: 16px; font-weight: 600; color: var(--green); margin-bottom: 12px; display: flex; justify-content: space-between; align-items: center; }
        .acc-row { display: grid; grid-template-columns: 40px 1fr 120px 120px; gap: 10px; padding: 8px 0; border-bottom: 1px dashed var(--border); align-items: center; }
        .acc-row:last-child { border-bottom: none; }
        .acc-num { background: var(--green); color: white; width: 24px; height: 24px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 700; }
        .acc-odds { text-align: right; font-weight: 600; color: var(--gold); }
        .acc-ev { text-align: right; color: var(--green); font-size: 13px; }
        .acc-total { display: flex; justify-content: space-between; margin-top: 10px; padding-top: 10px; font-size: 16px; font-weight: 600; }
        .tabs { display: flex; flex-wrap: wrap; gap: 6px; margin: 16px 0; }
        .tab { padding: 6px 14px; border-radius: 6px; font-size: 13px; background: transparent; border: none; color: var(--muted); cursor: pointer; }
        .tab:hover { background: var(--bg3); color: var(--text); }
        .tab.active { background: var(--green-bg); color: var(--green); font-weight: 600; }
        table { width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 16px; }
        th { text-align: left; padding: 10px 12px; font-size: 11px; text-transform: uppercase; color: var(--muted); border-bottom: 1px solid var(--border); background: var(--bg2); }
        td { padding: 12px; border-bottom: 1px solid var(--border); }
        tr:hover td { background: var(--bg2); }
        .time { color: var(--muted); font-family: monospace; }
        .ev { font-weight: 600; color: var(--green); text-align: right; }
        .odds { font-weight: 600; color: var(--gold); text-align: right; }
        .league-header { font-size: 15px; font-weight: 600; margin: 24px 0 8px; padding-bottom: 6px; border-bottom: 1px solid var(--border); }
    </style>
</head>
<body>
    <div class=\"container\">
        <header>
            <h1>? GEM V15.0 ? Autonomous Quantitative Engine</h1>
            <div class=\"subtitle\">
                <span>?? 2026-12-01</span>
                <span>?? <span id=\"stime\">--:--</span> GMT</span>
                <span class=\"ev-badge\">? MIN EV: +5.0%</span>
                <span>?? ESPN Live Global Soccer Feed</span>
                <button class=\"sync-btn\" onclick=\"location.reload()\">?? Force Sync</button>
            </div>
        </header>

        <div class=\"stats\">
            <div class=\"stat\"><div class=\"stat-label\">Total Fixtures</div><div class=\"stat-val blue\" id=\"total\">--</div></div>
            <div class=\"stat\"><div class=\"stat-label\">Value Picks (+5%+)</div><div class=\"stat-val green\" id=\"vpicks\">--</div></div>
            <div class=\"stat\"><div class=\"stat-label\">Avg EV</div><div class=\"stat-val gold\" id=\"avgev\">--</div></div>
            <div class=\"stat\"><div class=\"stat-label\">Highest EV</div><div class=\"stat-val gold\" id=\"maxev\">--</div></div>
            <div class=\"stat\"><div class=\"stat-label\">Leagues</div><div class=\"stat-val blue\" id=\"nleague\">--</div></div>
            <div class=\"stat\"><div class=\"stat-label\">Markets</div><div class=\"stat-val blue\" id=\"nmarket\">--</div></div>
        </div>

        <div class=\"acc-card\" id=\"acc\" style=\"display:none;\">
            <div class=\"acc-title\">
                <span>?? Default 3-Fold Core Accumulator ? 1.70+ & +5% EV Gate</span>
                <span class=\"ev-badge\">TOP 3 VALUE PICKS</span>
            </div>
            <div id=\"accbody\"></div>
            <div class=\"acc-total\">
                <span>Combined Odds</span>
                <span id=\"accodds\">--</span>
                <span>?10 Stake Return</span>
                <span class=\"green\" id=\"accret\">--</span>
            </div>
        </div>

        <div>
            <strong style=\"color:var(--muted);font-size:12px;\">?? Filter by League:</strong>
            <div class=\"tabs\" id=\"ltabs\"><button class=\"tab active\" data-lg=\"all\">All Leagues</button></div>
        </div>
        <div>
            <strong style=\"color:var(--muted);font-size:12px;\">?? Filter by Market:</strong>
            <div class=\"tabs\" id=\"mtabs\"><button class=\"tab active\" data-mk=\"all\">All Markets</button></div>
        </div>

        <div id=\"content\"><p style=\"text-align:center;color:var(--muted);padding:40px;\">? Loading data...</p></div>
    </div>

    <script>
        let data = {picks:[]}, al=\"all\", am=\"all\";
        document.getElementById('stime').textContent = new Date().toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'});

        async function load(){
            try{
                const r=await fetch('/api/dashboard-data');
                data=await r.json();
                if(!data.picks)data.picks=[];
                buildTabs();
                updateStats();
                buildAcc();
                render();
            }catch(e){
                document.getElementById('content').innerHTML='<p style=\"text-align:center;color:var(--muted);padding:40px;\">? Run: python global_all_markets.py ? python filter_ev5.py</p>';
            }
        }

        function buildTabs(){
            const lgs=[...new Set(data.picks.map(p=>p.league_group||'').filter(Boolean))].sort();
            const mks=[...new Set(data.picks.map(p=>p.market_category||'').filter(Boolean))].sort();
            const lb=document.getElementById('ltabs'), mb=document.getElementById('mtabs');
            lb.querySelectorAll(':not([data-lg=\"all\"])').forEach(n=>n.remove());
            mb.querySelectorAll(':not([data-market=\"all\"])').forEach(n=>n.remove());
            lgs.forEach(l=>{const b=document.createElement('button');b.className='tab';b.dataset.lg=l;b.textContent=l;b.onclick=()=>setL(l);lb.appendChild(b);});
            mks.forEach(m=>{const b=document.createElement('button');b.className='tab';b.dataset.mk=m;b.textContent=m;b.onclick=()=>setM(m);mb.appendChild(b);});
            document.querySelector('#ltabs [data-lg=\"all\"]').onclick=()=>setL('all');
            document.querySelector('#mtabs [data-market=\"all\"]').onclick=()=>setM('all');
        }

        function setL(l){al=l;document.querySelectorAll('#ltabs .tab').forEach(t=>t.classList.toggle('active',t.dataset.lg===l));render();}
        function setM(m){am=m;document.querySelectorAll('#mtabs .tab').forEach(t=>t.classList.toggle('active',t.dataset.mk===m));render();}

        function updateStats(){
            const p=data.picks, evs=p.map(x=>x.ev_pct||0).filter(e=>e>=5.0);
            document.getElementById('total').textContent=p.length;
            document.getElementById('vpicks').textContent=p.length;
            document.getElementById('avgev').textContent=evs.length?(evs.reduce((a,b)=>a+b,0)/evs.length).toFixed(1)+'%':'--';
            document.getElementById('maxev').textContent=evs.length?'+' + Math.max(...evs).toFixed(1)+'%':'--';
            document.getElementById('nleague').textContent=new Set(p.map(x=>x.league||'?')).size;
            document.getElementById('nmarket').textContent=new Set(p.map(x=>x.market_category||'?')).size;
        }

        function buildAcc(){
            const v=data.picks.filter(p=>(p.ev_pct||0)>=5.0&&(p.odds||0)>=1.7&&(p.odds||0)<=3.15).sort((a,b)=>(b.ev_pct||0)-(a.ev_pct||0)).slice(0,3);
            const c=document.getElementById('acc');
            if(v.length===3){
                c.style.display='block';
                let o=1,h='';
                v.forEach((p,i)=>{o*=p.odds||1;h+='<div class=\"acc-row\"><span class=\"acc-num\">'+(i+1)+'</span><div><strong>'+(p.fixture||'')+'</strong><br>'+(p.market||'')+' ? '+(p.selection||'')+'</div><span class=\"acc-odds\">@ '+(p.odds||0).toFixed(2)+'</span><span class=\"acc-ev\">+'+(p.ev_pct||0).toFixed(1)+'% EV</span></div>';});
                document.getElementById('accbody').innerHTML=h;
                document.getElementById('accodds').textContent=o.toFixed(2)+' ('+(o-1).toFixed(2)+'/1)';
                document.getElementById('accret').textContent='?' + (10*o).toFixed(2);
            }else{c.style.display='none';}
        }

        function render(){
            let f=data.picks;
            if(al!=='all')f=f.filter(p=>(p.league_group||'')===al);
            if(am!=='all')f=f.filter(p=>(p.market_category||'')===am);
            const bylg={};
            f.forEach(p=>{const g=p.league_group||'Other';if(!bylg[g])bylg[g]=[];bylg[g].push(p);});
            let html='';
            for(const [lg,ps] of Object.entries(bylg).sort()){
                html+='<div class=\"league-header\">'+lg+' <span style=\"font-size:12px;color:var(--muted);font-weight:normal;\">('+ps.length+' picks)</span></div><table><tr><th>Kickoff</th><th>Fixture</th><th>Market</th><th>xG</th><th>Prob</th><th>EV</th><th>Odds</th></tr>';
                ps.sort((a,b)=>(a.time||'').localeCompare(b.time||'')).forEach(p=>{
                    html+='<tr><td class=\"time\">'+(p.time||'')+'</td><td>'+(p.fixture||'')+'</td><td style=\"color:var(--blue);font-size:12px;\">'+(p.market||'')+' ? '+(p.selection||'')+'</td><td style=\"color:var(--muted);font-size:12px;font-family:monospace;\">'+(p.xg||'')+'</td><td style=\"text-align:center;\">'+(p.prob||'')+'%</td><td class=\"ev\">+'+(p.ev_pct||0).toFixed(1)+'%</td><td class=\"odds\">@ '+(p.odds||0).toFixed(2)+'</td></tr>';
                });
                html+='</table>';
            }
            document.getElementById('content').innerHTML=html||'<p style=\"text-align:center;color:var(--muted);padding:40px;\">No picks match your filters ? minimum +5.0% EV required</p>';
        }
        load();
    </script>
</body>
</html>'''
import os
os.makedirs('templates', exist_ok=True)
with open('templates/dashboard.html','w',encoding='utf-8')as f:
    f.write(html)
print('? Updated: templates/dashboard.html ? MIN EV: +5.0% badge added')
"
cd C:\Users\georg\gem-v15-live

@'
@echo off
:: GEM-V15 Midnight Fixture Refresh
:: Runs automatically ? loads fresh fixtures before midnight
cd /d "C:\Users\georg\gem-v15-live"
echo [%date% %time%] Starting daily fixture refresh... >> midnight_log.txt
python global_all_markets.py
echo [%date% %time%] Fixtures loaded. Running EV filter (+5%% minimum)... >> midnight_log.txt
python filter_ev5.py
echo [%date% %time%] ? Daily update complete. >> midnight_log.txt
echo. >> midnight_log.txt
