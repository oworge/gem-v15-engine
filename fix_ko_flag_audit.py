import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read()

# 1. Fix Kickoff TBD / truncated ESPN date slicing
s = s.replace('ev.get("date", "")[:2].replace("T", " ")', 'ev.get("date", "")[:16].replace("T", " ")')
s = s.replace('ev.get("date","")[:2]', 'ev.get("date","")[:16]')

# 2. Strip wrong Belgium flag prefix from Saudi Pro League
s = s.replace('🇧🇪 Belgium · [Saudi Arabia]', '[Saudi Arabia]')
s = s.replace('Belgium · [Saudi Arabia]', '[Saudi Arabia]')
s = re.sub(r'🇧🇪\s*Belgium\s*·\s*(?=\[?Saudi)', '', s)

# Also add runtime display cleanup inside _gem_pro_ui_inject if present
if 'id="gem-pro-v2"' in s and 'Saudi Pro League' not in s[s.find('id="gem-pro-v2"'):]:
    s = s.replace(
        'tds[1].innerHTML=tds[1].innerHTML.replace(/\\[International\\]\\s*League Phase/gi,"UEFA Conference League");',
        'tds[1].innerHTML=tds[1].innerHTML.replace(/\\[International\\]\\s*League Phase/gi,"UEFA Conference League").replace(/🇧🇪\\s*Belgium\\s*·\\s*/gi,"");'
    )

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Kickoff timestamps & Saudi flag cleaned, syntax-verified")

# 3. Inspect home/away probability mapping inside seed()
print("\n--- HOME / AWAY MAPPING IN app.py ---")
lines = s.splitlines()
for idx, line in enumerate(lines, 1):
    if any(k in line for k in ("def seed(", "1X", "X2", "homeAway", "p_home", "p_away")):
        if idx > 100:  # skip imports/top constants
            print(f"{idx}: {line.strip()[:140]}")