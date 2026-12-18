import re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read()

# A. Remove ANY line in app.py that appends/creates an AH market
lines = s.splitlines(keepends=True)
cleaned_lines = []
removed = 0
for ln in lines:
    if ("+1.5 AH" in ln or " AH'" in ln or ' AH"' in ln or "Asian Handicap" in ln) and "def " not in ln:
        # Replace tab label if it's an HTML label, otherwise drop the market generator line
        if "Asian Handicap" in ln:
            ln = ln.replace("Asian Handicap &amp; DNB", "Draw No Bet (DNB)").replace("Asian Handicap & DNB", "Draw No Bet (DNB)").replace("Asian Handicap", "Draw No Bet")
            cleaned_lines.append(ln)
        else:
            removed += 1
            continue
    else:
        cleaned_lines.append(ln)

s = "".join(cleaned_lines)
print(f"[OK] Removed {removed} AH generator lines from app.py")

# B. Also add a SQLite-level purge right inside seed() and refresh_daily() so live_picks NEVER stores AH
s = re.sub(
    r'(c\.commit\(\))',
    r'c.execute("DELETE FROM live_picks WHERE market LIKE \'%AH%\'")\n    \1',
    s
)

# C. Inject a hard DOM-level blocker + deduplicator before </body> so even cached/inline rows with AH are stripped & deduplicated per tab
guard_js = """
<script>
(function() {
  function enforceNoAhAndDedupe() {
    const tbl = document.querySelector("table");
    if (!tbl) return;
    const rows = Array.from(tbl.querySelectorAll("tr")).slice(1);
    const seen = new Set();
    rows.forEach(tr => {
      const cells = tr.querySelectorAll("td");
      if (cells.length < 3) return;
      const fix = (cells[1].textContent || "").trim();
      const mkt = (cells[2].textContent || "");
      if (/\\bAH\\b/.test(mkt) || seen.has(fix)) {
        tr.remove();
        return;
      }
      seen.add(fix);
    });
  }
  setInterval(enforceNoAhAndDedupe, 200);
  window.addEventListener("DOMContentLoaded", enforceNoAhAndDedupe);
  window.addEventListener("load", enforceNoAhAndDedupe);
})();
</script>
"""

if "</body>" in s:
    s = s.replace("</body>", guard_js + "\n</body>", 1)
elif "</BODY>" in s:
    s = s.replace("</BODY>", guard_js + "\n</BODY>", 1)

with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
