import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

pattern = r'(@app\.after_request\s+def\s+([a-zA-Z0-9_]+)\s*\(\s*([a-zA-Z0-9_]+)\s*\):)([\s\S]*?)(?=\n@app\.|\ndef [a-zA-Z_]|\nif __name__|\Z)'
removed = []
def _strip_legacy_cal(m):
    header, fname, argname, body = m.group(1), m.group(2), m.group(3), m.group(4)
    if fname == "_gem_pro_ui_inject":
        return m.group(0)
    if any(k in body for k in ("Calendar Filter", "GEM Calendar Filter", "gem-calendar-bar", "Seeded DB dates", "core standalone picks")):
        removed.append(f"{fname}({argname})")
        return f"{header}\n    return {argname}\n"
    return m.group(0)

s = re.sub(pattern, _strip_legacy_cal, s)

# Also strip any matching DOM blocks on legacy pages just in case they're rendered statically in HTML
if 'id="gem-8tab-css"' in s and 'gem-cal-kill' not in s:
    s = s.replace(
        "#gem-live-audit-bar,#gem-audit-drawer,#gem-audit-counts,#gem-calendar-bar{display:none!important}",
        "#gem-live-audit-bar,#gem-audit-drawer,#gem-audit-counts,#gem-calendar-bar,.gem-cal-kill{display:none!important}"
    )

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)

print("[OK] Disabled legacy hooks:", removed if removed else "None matched by name (check root route)")