with open("app.py", "r", encoding="utf-8") as f:
    s = f.read()

target = 'def gem_api_audit_picks():\n    target_date = (request.args.get("date") or "").strip()'
replacement = 'def gem_api_audit_picks():\n    try:\n        db_init()\n        seed()\n    except Exception:\n        pass\n    target_date = (request.args.get("date") or "").strip()'
assert target in s, "Target function not found"
s = s.replace(target, replacement, 1)

with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Added db_init() + seed() inside gem_api_audit_picks")
