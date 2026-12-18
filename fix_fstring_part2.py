from pathlib import Path

p = Path("part2_ui.py")
src = p.read_text(encoding="utf-8")

# Remove the injected JS block wherever it landed (including inside any f-string)
start_tag = "\n<script>\n(function(){\n  const LOWER_TERMS ="
end_tag = "})();\n</script>"

while start_tag in src and end_tag in src:
    s_idx = src.index(start_tag)
    e_idx = src.index(end_tag, s_idx) + len(end_tag)
    src = src[:s_idx] + src[e_idx:]

# Also clean any stray lines from earlier attempts
stray_markers = (
    "const LOWER_TERMS =",
    "function isLowerLeague(",
    "const origFetch =",
    "window.fetch =",
    "(function(){",
    "})();",
    "_LOWER_JS_SAFE_ =",
)
cleaned_lines = [
    ln for ln in src.splitlines(keepends=True)
    if not any(ln.lstrip().startswith(m) for m in stray_markers)
]
src = "".join(cleaned_lines)

# Build JavaScript with doubled braces {{ / }} so it is 100% safe even inside f-strings
safe_js = """
<script>
(function(){{
  const LOWER_TERMS = ["championship","league one","league two","national league","2. bundesliga","3. liga","serie b","ligue 2","segunda","laliga 2","eerste divisie","liga portugal 2","allsvenskan","eliteserien","belgian pro","austrian bundesliga","scottish championship","scottish league","superettan","obos-ligaen","challenge league"];
  function isLowerLeague(lg){{
    const s = String(lg || "").toLowerCase();
    return LOWER_TERMS.some(k => s.includes(k));
  }}
  const origFetch = window.fetch;
  window.fetch = async function(...args){{
    const res = await origFetch.apply(this, args);
    try {{
      const url = String(args[0] || "");
      if (url.includes("/api/value-slip")) {{
        const clone = res.clone();
        const data = await clone.json();
        const pool = (data.lower_leagues_value && data.lower_leagues_value.length)
          ? data.lower_leagues_value
          : (data.value || data.matches || []).filter(x => Number(x.ev || 0) > 0 && isLowerLeague(x.league));
        setTimeout(() => {{
          const target = document.querySelector("#tab-lower tbody, #lower tbody, #lower-body, #tab-lower, #lower");
          if (!target) return;
          if (target.tagName === "TBODY") {{
            target.innerHTML = pool.length ? pool.map(r => `<tr><td>${{r.date||""}} ${{r.ko||""}}</td><td><strong>${{r.match||""}}</strong></td><td>${{r.league||""}}</td><td>${{r.mk||""}}</td><td>${{Number(r.od||0).toFixed(2)}}</td><td>${{Number(r.pr||0).toFixed(1)}}%</td><td style="color:#16a34a;font-weight:700;">+${{Number(r.ev||0).toFixed(2)}}%</td><td>${{Number(r.kelly_pct||1).toFixed(2)}}%</td></tr>`).join("") : `<tr><td colspan="8">No lower-league +EV selections in current window.</td></tr>`;
          }} else if (!target.querySelector("table")) {{
            target.innerHTML = `<div style="padding:12px;"><h3>Lower League Priority (+EV)</h3><table style="width:100%;border-collapse:collapse;"><thead><tr><th align="left">Kickoff</th><th align="left">Match</th><th align="left">League</th><th align="left">Market</th><th align="left">Odds</th><th align="left">Prob</th><th align="left">EV</th><th align="left">Kelly</th></tr></thead><tbody>` + (pool.length ? pool.map(r => `<tr><td>${{r.date||""}} ${{r.ko||""}}</td><td><strong>${{r.match||""}}</strong></td><td>${{r.league||""}}</td><td>${{r.mk||""}}</td><td>${{Number(r.od||0).toFixed(2)}}</td><td>${{Number(r.pr||0).toFixed(1)}}%</td><td style="color:#16a34a;font-weight:700;">+${{Number(r.ev||0).toFixed(2)}}%</td><td>${{Number(r.kelly_pct||1).toFixed(2)}}%</td></tr>`).join("") : `<tr><td colspan="8">No lower-league +EV selections in current window.</td></tr>`) + `</tbody></table></div>`;
          }}
        }}, 120);
      }}
    }} catch(e) {{}}
    return res;
  }};
}})();
</script>
"""

if "</html>" in src:
    src = src.replace("</html>", safe_js + "\n</html>", 1)
else:
    src = src + "\nLOWER_LEAGUES_SCRIPT = " + repr(safe_js) + "\n"

p.write_text(src, encoding="utf-8")
print("FIXED_FSTRING_BRACES_IN_PART2_UI")
