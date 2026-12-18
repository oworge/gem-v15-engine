from pathlib import Path

b = Path("part1_backend.py")
b_src = b.read_text(encoding="utf-8")
if "SEED_FIXTURES" not in b_src:
    seed_block = '''SEED_FIXTURES = [
    {"id": "uel-1", "day": "Thu 10", "date": "2026-12-10", "region": "Europe", "league": "UEFA Europa League", "match": "Hapoel Be\\'er Sheva v Juventus", "h": "Hapoel Be\\'er Sheva", "a": "Juventus", "ko": "17:45"},
    {"id": "uecl-1", "day": "Thu 10", "date": "2026-12-10", "region": "Europe", "league": "UEFA Conference League", "match": "Lincoln Red Imps v FC Midtjylland", "h": "Lincoln Red Imps", "a": "FC Midtjylland", "ko": "17:45"},
    {"id": "uel-3", "day": "Thu 10", "date": "2026-12-10", "region": "Europe", "league": "UEFA Europa League", "match": "S.L. Benfica v OFI Crete", "h": "S.L. Benfica", "a": "OFI Crete", "ko": "20:00"},
]
'''
    b_src = b_src.replace("def score_markets(", seed_block + "\ndef score_markets(", 1)
    b_src = b_src.replace(
        '    payload = {"status": "ok", "updated": now.strftime("%d %b %Y %H:%M GMT"), "source": "esn_cron", "leagues_polled": len(GLOBAL_LEAGUES), "leagues_with_events": len(hit), "live_api_count": len(rows), "count": len(rows), "fixtures": rows}',
        '    merged = list(rows) if rows else [max(score_markets(s), key=lambda m: m["ev"]) for s in SEED_FIXTURES]\n    payload = {"status": "ok", "updated": now.strftime("%d %b %Y %H:%M GMT"), "source": "esn_cron", "leagues_polled": len(GLOBAL_LEAGUES), "leagues_with_events": len(hit), "live_api_count": len(rows), "count": len(merged), "fixtures": merged}',
        1,
    )
    b.write_text(b_src, encoding="utf-8")

u = Path("part2_ui.py")
u_src = u.read_text(encoding="utf-8")
old_cron = '''    @app.route("/cron/global-daily-update", methods=["GET", "POST"])
    def gem_cron():
        days = int(request.args.get("days", 3))
        threading.Thread(target=_bg, args=(days,), daemon=True).start()
        return jsonify({"status": "started", "days": days}), 202'''
new_cron = '''    @app.route("/cron/global-daily-update", methods=["GET", "POST"])
    def gem_cron():
        days = int(request.args.get("days", 2))
        p = refresh_global_slate(days)
        return jsonify({k: v for k, v in p.items() if k != "fixtures"}), 200'''
u_src = u_src.replace(old_cron, new_cron, 1)
u.write_text(u_src, encoding="utf-8")
print("SYNC_SLATE_UPDATED")
