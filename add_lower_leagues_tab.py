from pathlib import Path
import re

LOWER_KEYWORDS = (
    "championship", "league one", "league two", "national league",
    "2. bundesliga", "3. liga", "serie b", "ligue 2", "segunda",
    "laliga 2", "eerste divisie", "liga portugal 2", "allsvenskan",
    "eliteserien", "belgian pro", "austrian bundesliga", "scottish championship",
    "scottish league", "superettan", "obos-ligaen", "challenge league"
)

# 1. Expose lower_leagues_value in part1_backend.py if /api/value-slip payload is built there
p1 = Path("part1_backend.py")
s1 = p1.read_text(encoding="utf-8")
if "lower_leagues_value" not in s1:
    helper = """

LOWER_LEAGUE_TERMS = (
    "championship", "league one", "league two", "national league",
    "2. bundesliga", "3. liga", "serie b", "ligue 2", "segunda",
    "laliga 2", "eerste divisie", "liga portugal 2", "allsvenskan",
    "eliteserien", "belgian pro", "austrian bundesliga", "scottish championship",
    "scottish league", "superettan", "obos-ligaen", "challenge league"
)

def filter_lower_league_value(items: list) -> list:
    out = []
    for x in (items or []):
        lg = str(x.get("league") or "").lower()
        ev = float(x.get("ev") or 0.0)
        if ev > 0.0 and any(k in lg for k in LOWER_LEAGUE_TERMS):
            out.append(x)
    out.sort(key=lambda r: (r.get("date", ""), r.get("ko", ""), r.get("league", "")))
    return out
"""
    s1 = s1 + helper
    s1 = s1.replace('"value":', '"lower_leagues_value": filter_lower_league_value(val_rows if "val_rows" in locals() else (rows if "rows" in locals() else [])), "value":', 1)
    p1.write_text(s1, encoding="utf-8")

# 2. Add Lower Leagues tab button and panel in part2_ui.py
p2 = Path("part2_ui.py")
s2 = p2.read_text(encoding="utf-8")

if "Lower Leagues" not in s2:
    # Match existing tab button pattern (e.g., showTab('value', this) or switchTab('value'))
    btn_match = re.search(r'(<button[^>]*onclick="([a-zA-Z0-9_]+)\(\s*[\'"]value[\'"][^"]*"[^>]*>.*?</button>)', s2, re.S)
    if btn_match:
        orig_btn, fn_name = btn_match.group(1), btn_match.group(2)
        new_btn = orig_btn.replace("'value'", "'lower'").replace('"value"', '"lower"')
        new_btn = re.sub(r'>[^<]+</button>', '>Lower Leagues</button>', new_btn)
        s2 = s2.replace(orig_btn, orig_btn + "\n        " + new_btn, 1)

    # Clone the 'value' tab pane container for 'lower'
    pane_match = re.search(r'(<div[^>]*id=["\'](?:tab-)?value["\'][^>]*>.*?</div>)', s2, re.S)
    if pane_match:
        orig_pane = pane_match.group(1)
        new_pane = orig_pane.replace('id="tab-value"', 'id="tab-lower"').replace("id='tab-value'", "id='tab-lower'")
        new_pane = new_pane.replace('id="value"', 'id="lower"').replace("id='value'", "id='lower'")
        new_pane = re.sub(r'id=["\']([^"\']*value[^"\']*)["\']', lambda m: f'id="{m.group(1).replace("value", "lower")}"', new_pane)
        s2 = s2.replace(orig_pane, orig_pane + "\n      " + new_pane, 1)

    # Hook rendering in JS so Lower Leagues filters value rows to lower divisions only
    lower_js = """
<script>
(function(){
  const LOWER_TERMS = ["championship","league one","league two","national league","2. bundesliga","3. liga","serie b","ligue 2","segunda","laliga 2","eerste divisie","liga portugal 2","allsvenskan","eliteserien","belgian pro","austrian bundesliga","scottish championship","scottish league","superettan","obos-ligaen","challenge league"];
  function isLowerLeague(lg){
    const s = String(lg || "").toLowerCase();
    return LOWER_TERMS.some(k => s.includes(k));
  }
  const origFetch = window.fetch;
  window.fetch = async function(...args){
    const res = await origFetch.apply(this, args);
    try {
      const url = String(args[0] || "");
      if (url.includes("/api/value-slip")) {
        const clone = res.clone();
        const data = await clone.json();
        const pool = (data.lower_leagues_value && data.lower_leagues_value.length)
          ? data.lower_leagues_value
          : (data.value || data.matches || []).filter(x => Number(x.ev || 0) > 0 && isLowerLeague(x.league));
        setTimeout(() => {
          const target = document.querySelector("#tab-lower tbody, #lower tbody, #lower-body, #tab-lower, #lower");
          if (!target) return;
          if (target.tagName === "TBODY") {
            target.innerHTML = pool.length ? pool.map(r => `<tr><td>${r.date||""} ${r.ko||""}</td><td><strong>${r.match||""}</strong></td><td>${r.league||""}</td><td>${r.mk||""}</td><td>${Number(r.od||0).toFixed(2)}</td><td>${Number(r.pr||0).toFixed(1)}%</td><td style="color:#16a34a;font-weight:700;">+${Number(r.ev||0).toFixed(2)}%</td><td>${Number(r.kelly_pct||1).toFixed(2)}%</td></tr>`).join("") : `<tr><td colspan="8">No lower-league +EV selections in current window.</td></tr>`;
          } else if (!target.querySelector("table")) {
            target.innerHTML = `<div style="padding:12px;"><h3>Lower League Priority (+EV)</h3><table style="width:100%;border-collapse:collapse;"><thead><tr><th align="left">Kickoff</th><th align="left">Match</th><th align="left">League</th><th align="left">Market</th><th align="left">Odds</th><th align="left">Prob</th><th align="left">EV</th><th align="left">Kelly</th></tr></thead><tbody>` + (pool.length ? pool.map(r => `<tr><td>${r.date||""} ${r.ko||""}</td><td><strong>${r.match||""}</strong></td><td>${r.league||""}</td><td>${r.mk||""}</td><td>${Number(r.od||0).toFixed(2)}</td><td>${Number(r.pr||0).toFixed(1)}%</td><td style="color:#16a34a;font-weight:700;">+${Number(r.ev||0).toFixed(2)}%</td><td>${Number(r.kelly_pct||1).toFixed(2)}%</td></tr>`).join("") : `<tr><td colspan="8">No lower-league +EV selections in current window.</td></tr>`) + `</tbody></table></div>`;
          }
        }, 120);
      }
    } catch(e) {}
    return res;
  };
})();
</script>
"""
    if "</body>" in s2:
        s2 = s2.replace("</body>", lower_js + "\n</body>", 1)
    else:
        s2 = s2 + lower_js
    p2.write_text(s2, encoding="utf-8")
    print("LOWER_LEAGUES_TAB_ADDED")
