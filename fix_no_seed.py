with open("app.py", "r", encoding="utf-8") as f:
    s = f.read()

s = s.replace("        db_init()\n        seed()", "        db_init()")
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Removed seed() wipe from gem_api_audit_picks")
