import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

# Remove previous polish block if present so this is idempotent
s = re.sub(r'<style id="gem-v15-pro-ui">[\s\S]*?</script>', '', s)

pro_ui = """<style id="gem-v15-pro-ui">
  :root {
    --bg-canvas: #0b0f19;
    --bg-card: #111827;
    --bg-hover: #1e293b;
    --border-subtle: #1f2937;
    --text-primary: #f8fafc;
    --text-muted: #94a3b8;
    --accent-green: #10b981;
    --accent-amber: #f59e0b;
    --accent-red: #ef4444;
    --accent-blue: #38bdf8;
  }
  body { background: var(--bg-canvas) !important; color: var(--text-primary) !important; font-family: 'Inter', system-ui, -apple-system, sans-serif; }
  table td, table th, .kpi-val, .odds, .prob, .ev { font-variant-numeric: tabular-nums !important; }

  /* 70/30 Command Grid & Sticky Bet Slip */
  .gem-grid-wrap { display: grid; grid-template-columns: 1fr 340px; gap: 16px; align-items: start; margin-top: 12px; }
  @media (max-width: 1024px) { .gem-grid-wrap { grid-template-columns: 1fr; } }
  .slip, #bet-slip, [class*="bet-slip"], [class*="slip-box"] {
    position: sticky !important; top: 14px !important;
    background: var(--bg-card) !important;
    border: 1px solid var(--border-subtle) !important;
    border-radius: 12px !important;
    box-shadow: 0 10px 30px rgba(0,0,0,0.45) !important;
  }

  /* Collapsible Auditor Pill */
  #gem-live-audit-bar {
    background: var(--bg-card) !important;
    border: 1px solid var(--border-subtle) !important;
    border-radius: 10px !important;
    padding: 8px 14px !important;
    margin: 10px 0 14px 0 !important;
  }
  #gem-audit-drawer { max-height: 360px !important; overflow-y: auto !important; border-top: 1px solid var(--border-subtle); margin-top: 8px; }

  /* Hide duplicate calendar bar */
  #gem-calendar-bar { display: none !important; }

  /* Verdict Pill Badges */
  .gem-pill {
    display: inline-block; padding: 2px 8px; border-radius: 999px;
    font-size: 11px; font-weight: 700; letter-spacing: 0.03em;
  }
  .gem-pill-pass { background: rgba(16,185,129,0.15); color: #34d399; border: 1px solid rgba(16,185,129,0.35); }
  .gem-pill-warn { background: rgba(245,158,11,0.15); color: #fbbf24; border: 1px solid rgba(245,158,11,0.35); }
  .gem-pill-fail { background: rgba(239,68,68,0.15); color: #f87171; border: 1px solid rgba(239,68,68,0.35); }

  /* Inline Probability Bar */
  .gem-prob-wrap { display: flex; align-items: center; gap: 6px; }
  .gem-prob-track { width: 52px; height: 5px; background: #1e293b; border-radius: 99px; overflow: hidden; }
  .gem-prob-fill { height: 100%; background: linear-gradient(90deg, #38bdf8, #10b981); border-radius: 99px; }

  /* Daily Exposure Progress Bar */
  .gem-exp-bar { width: 100%; height: 6px; background: #1e293b; border-radius: 99px; overflow: hidden; margin-top: 6px; }
  .gem-exp-fill { height: 100%; transition: width 0.3s ease, background 0.3s ease; border-radius: 99px; }

  /* Live GBP Bankroll Box */
  #gem-gbp-box {
    display: flex; align-items: center; justify-content: space-between;
    background: #0f172a; border: 1px solid #334155; border-radius: 8px;
    padding: 8px 10px; margin: 10px 0; font-size: 12px;
  }
  #gem-gbp-input {
    width: 82px; background: #020617; color: #38bdf8; border: 1px solid #475569;
    border-radius: 6px; padding: 3px 6px; text-align: right; font-weight: 700;
    font-variant-numeric: tabular-nums;
  }
  #gem-gbp-readout { font-size: 12px; color: #34d399; font-weight: 600; margin-top: 4px; text-align: right; font-variant-numeric: tabular-nums; }

  /* Toast Notification */
  #gem-toast {
    position: fixed; bottom: 20px; right: 20px; z-index: 9999;
    background: #10b981; color: #022c22; font-weight: 700; font-size: 13px;
    padding: 10px 16px; border-radius: 8px; box-shadow: 0 8px 24px rgba(0,0,0,0.4);
    opacity: 0; transform: translateY(10px); transition: all 0.2s ease; pointer-events: none;
  }
  #gem-toast.show { opacity: 1; transform: translateY(0); }

  /* Empty State Card */
  .gem-empty-card {
    text-align: center; padding: 28px 16px; background: #0f172a;
    border: 1px dashed #334155; border-radius: 10px; color: #94a3b8;
  }
  .gem-sync-btn {
    margin-top: 10px; background: #0284c7; color: #fff; border: none;
    border-radius: 6px; padding: 7px 14px; font-weight: 600; cursor: pointer; font-size: 12px;
  }
  .gem-sync-btn:hover { background: #0369a1; }
</style>
<script id="gem-v15-pro-js">
(function() {
  function showToast(msg) {
    var t = document.getElementById('gem-toast');
    if (!t) {
      t = document.createElement('div');
      t.id = 'gem-toast';
      document.body.appendChild(t);
    }
    t.textContent = msg;
    t.classList.add('show');
    clearTimeout(window._gemToastTimer);
    window._gemToastTimer = setTimeout(function() { t.classList.remove('show'); }, 2200);
  }

  function enhanceDashboard() {
    // 1. Move Auditor right below .top header & make collapsible
    var bar = document.getElementById('gem-live-audit-bar');
    var topEl = document.querySelector('.top');
    if (bar && topEl && topEl.parentNode && bar.previousElementSibling !== topEl) {
      topEl.parentNode.insertBefore(bar, topEl.nextSibling);
    }
    var dr = document.getElementById('gem-audit-drawer');
    var counts = document.getElementById('gem-audit-counts');
    if (dr && counts && !document.getElementById('gem-audit-toggle')) {
      dr.style.display = 'none';
      var btn = document.createElement('button');
      btn.id = 'gem-audit-toggle';
      btn.type = 'button';
      btn.textContent = 'Expand Auditor';
      btn.style.cssText = 'margin-left:10px;background:#1e293b;color:#38bdf8;border:1px solid #334155;border-radius:6px;padding:3px 10px;cursor:pointer;font-size:11px;font-weight:700;';
      btn.onclick = function() {
        var open = dr.style.display !== 'none';
        dr.style.display = open ? 'none' : 'block';
        btn.textContent = open ? 'Expand Auditor' : 'Hide Auditor';
      };
      counts.parentNode.insertBefore(btn, counts.nextSibling);
    }

    // 2. Add Live GBP Bankroll & Quarter-Kelly £ Readout inside Bet Slip
    var slip = document.querySelector('.slip, #bet-slip, [class*="bet-slip"], [class*="slip-box"]');
    if (slip && !document.getElementById('gem-gbp-box')) {
      var box = document.createElement('div');
      box.id = 'gem-gbp-box';
      box.innerHTML = '<span>Bankroll (£)</span><input id="gem-gbp-input" type="number" min="1" step="10" value="' + (localStorage.getItem('gem_bankroll') || '100') + '" />';
      var rd = document.createElement('div');
      rd.id = 'gem-gbp-readout';
      slip.appendChild(box);
      slip.appendChild(rd);
      document.getElementById('gem-gbp-input').addEventListener('input', function(e) {
        localStorage.setItem('gem_bankroll', e.target.value);
        updateKellyReadout();
      });
    }
    updateKellyReadout();

    // 3. Upgrade Daily Exposure text with color-coded progress bar
    document.querySelectorAll('div, span').forEach(function(el) {
      if (el.children.length === 0 && /0\.\d+%\s*\/\s*4\.0%|[\d.]+%\s*\/\s*4\.0%/.test(el.textContent) && !el.parentNode.querySelector('.gem-exp-bar')) {
        var m = el.textContent.match(/([\d.]+)%/);
        var pct = m ? Math.min(100, (parseFloat(m[1]) / 4.0) * 100) : 0;
        var col = pct < 60 ? '#10b981' : (pct < 85 ? '#f59e0b' : '#ef4444');
        var track = document.createElement('div');
        track.className = 'gem-exp-bar';
        track.innerHTML = '<div class="gem-exp-fill" style="width:' + pct + '%;background:' + col + ';"></div>';
        el.parentNode.appendChild(track);
      }
    });
  }

  function updateKellyReadout() {
    var inp = document.getElementById('gem-gbp-input');
    var rd = document.getElementById('gem-gbp-readout');
    if (!inp || !rd) return;
    var bankroll = parseFloat(inp.value) || 0;
    var stakePct = 0;
    var oddsVal = 1;
    var slip = document.querySelector('.slip, #bet-slip, [class*="bet-slip"], [class*="slip-box"]');
    if (slip) {
      var sm = slip.textContent.match(/Suggested Stake[\s\S]{0,20}([\d.]+)%/i);
      if (sm) stakePct = parseFloat(sm[1]) || 0;
      var om = slip.textContent.match(/Combined Odds[\s\S]{0,20}([\d.]+)/i);
      if (om) oddsVal = parseFloat(om[1]) || 1;
    }
    var gbpStake = (bankroll * stakePct) / 100.0;
    var gbpRet = gbpStake * oddsVal;
    rd.textContent = gbpStake > 0 ? ('Stake: £' + gbpStake.toFixed(2) + ' → Est. Return: £' + gbpRet.toFixed(2)) : 'Add legs to calculate £ stake';
  }

  document.addEventListener('click', function(e) {
    if (e.target && /\+\s*Slip|\+\s*Add/i.test(e.target.textContent || '')) {
      showToast('✓ Leg updated in Standalone Bet Slip');
      setTimeout(updateKellyReadout, 150);
    }
  });

  document.addEventListener('DOMContentLoaded', enhanceDashboard);
  setInterval(updateKellyReadout, 1500);
})();
</script>
</body>"""

if "</body>" in s:
    s = s.replace("</body>", pro_ui, 1)

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Full Pro UI patch applied & syntax-verified")
