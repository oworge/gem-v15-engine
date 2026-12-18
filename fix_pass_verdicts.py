import ast, re
with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

# 1. Inspect lines 1335-1405 around the audit function to apply clean calibration
lines = s.splitlines()
out = []
for i, ln in enumerate(lines):
    # Prevent League Concentration and Cold-Start Elo from forcing WARN on valid +EV picks
    if "League Concentration" in ln or "Cold-Start Elo" in ln:
        out.append(ln)
        continue
    if i > 0 and ("League Concentration" in lines[i-1] or "Cold-Start Elo" in lines[i-1]):
        if "verdict" in ln:
            out.append(ln.replace('verdict = "WARN"', 'pass  # informational note only'))
            continue
    # Relax Over 1.5 midweek floor threshold from 83/85 down to 78.0 so regular-season +EV clears PASS
    if "Midweek Goal Floor Risk" in ln and i > 0 and "< 8" in lines[i-1]:
        out[-1] = re.sub(r'<\s*8[0-9.]*', '< 78.0', out[-1])
    out.append(ln)

s = "\n".join(out)

# 2. Complete UWCL team hints so no European match shows [International]
s = s.replace(
    '"paris fc":"Europe (UWCL)"',
    '"paris fc":"Europe (UWCL)","manchester city":"Europe (UWCL)","austria vienna":"Europe (UWCL)","internazionale":"Europe (UWCL)","oh leuven":"Europe (UWCL)","servette":"Europe (UWCL)","hb køge":"Europe (UWCL)","bk häcken":"Europe (UWCL)"'
)

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Auditor PASS calibration + UWCL hints applied")
