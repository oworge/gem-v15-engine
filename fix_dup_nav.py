import ast

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

old_line = 'if "text/html" in (resp.content_type or "").lower() and resp.status_code == 200:'
new_line = 'if "text/html" in (resp.content_type or "").lower() and resp.status_code == 200 and request.path not in ("/matches", "/likely", "/pro"):'

if new_line in s:
    print("[OK] Already skipped on /matches, /likely, /pro")
elif old_line in s:
    s = s.replace(old_line, new_line, 1)
    ast.parse(s)
    with open("app.py", "w", encoding="utf-8") as f:
        f.write(s)
    print("[OK] Duplicate nav bar disabled on /matches, /likely, and /pro!")
else:
    print("[WARN] Could not find after_request line — check _gem_pro_ui_inject in app.py")