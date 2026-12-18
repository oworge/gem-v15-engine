from pathlib import Path

p = Path("part2_ui.py")
lines = p.read_text(encoding="utf-8").splitlines(keepends=True)

# Remove broken bare JS lines if present outside string literals
cleaned = []
bad_prefixes = (
    "const LOWER_TERMS =",
    "function isLowerLeague(",
    "const origFetch =",
    "window.fetch =",
    "(function(){",
    "})();",
    "<script>",
    "</script>",
)
for ln in lines:
    st = ln.lstrip()
    if any(st.startswith(bp) for bp in bad_prefixes):
        continue
    cleaned.append(ln)

src = "".join(cleaned)

js_block = """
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

# Attach inside register_dashboard HTML return string if not already safely placed
if "_LOWER_JS_SAFE_" not in src:
    safe_snippet = "\n_LOWER_JS_SAFE_ = " + repr(js_block) + "\n"
    if "</html>" in src:
        src = src.replace("</html>", js_block + "\n</html>", 1)
    elif '"""' in src:
        idx = src.rfind('"""')
        src = src[:idx] + js_block + src[idx:]
    else:
        src = src + safe_snippet

p.write_text(src, encoding="utf-8")
print("PART2_UI_SYNTAX_FIXED")
