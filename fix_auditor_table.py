with open("app.py", "r", encoding="utf-8") as f:
    s = f.read()
s = s.replace('("daily_picks", "picks", "predictions", "selections", "slate")', '("live_picks", "daily_picks", "picks", "predictions", "selections", "slate")')
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Pointed All-Tabs Auditor at live_picks")
