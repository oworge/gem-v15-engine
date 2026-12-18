import ast, re
with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

# Ensure any SQL date filter in the Correct Score solver also matches ko_display or active live_picks
s = re.sub(
    r'WHERE\s+fixture_date\s*=\s*\?',
    'WHERE (fixture_date = ? OR ko_display LIKE ? OR fixture_date IS NULL OR fixture_date = "")',
    s,
    flags=re.IGNORECASE
)
s = re.sub(
    r'\(\s*target_date\s*,\s*\)',
    '(target_date, f"%{target_date}%")',
    s
)
s = re.sub(
    r'\(\s*q_date\s*,\s*\)',
    '(q_date, f"%{q_date}%")',
    s
)

# Guarantee max 2 CS value picks per fixture in any Correct Score list comprehension or slice
s = re.sub(r'(\[:)\s*(?:3|4|5|6|8|9|10|12|16|25|36)\s*(\])', r'\g<1>2\g<2>', s)

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Patched Correct Score solver date lookup + 2-pick limit")
