from pathlib import Path

b = Path("part1_backend.py")
b_src = b.read_text(encoding="utf-8")

# 1. Default to 4 days (Thu-Sun) and sort rows chronologically by date + kickoff
b_src = b_src.replace("def refresh_global_slate(days_ahead: int = 3):", "def refresh_global_slate(days_ahead: int = 4):", 1)
b_src = b_src.replace(
    '    payload = {"status": "ok",',
    '    rows.sort(key=lambda x: (x.get("date", ""), x.get("ko", ""), x.get("league", "")))\n    payload = {"status": "ok",',
    1,
)
b.write_text(b_src, encoding="utf-8")

# 2. Update default days=4 in cron route & Refresh button while keeping the 8-tab layout locked
u = Path("part2_ui.py")
u_src = u.read_text(encoding="utf-8")
u_src = u_src.replace("days = int(request.args.get(\"days\", 2))", "days = int(request.args.get(\"days\", 4))", 1)
u_src = u_src.replace("/cron/global-daily-update?days=3", "/cron/global-daily-update?days=4", 1)
u_src = u_src.replace('v["matches"][:80]', 'v["matches"][:250]', 1)
u.write_text(u_src, encoding="utf-8")
print("GLOBAL_4DAY_SLATE_UPDATED")
