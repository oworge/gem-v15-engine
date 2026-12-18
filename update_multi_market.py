from pathlib import Path

p = Path("part2_ui.py")
src = p.read_text(encoding="utf-8")

old_imp = "from part1_backend import LEDGER_DB, GLOBAL_LEAGUES, init_db, load_slate_cache, refresh_global_slate"
new_imp = "from part1_backend import LEDGER_DB, GLOBAL_LEAGUES, init_db, load_slate_cache, refresh_global_slate, score_markets"
src = src.replace(old_imp, new_imp, 1)

old_line = "    todays_picks = sorted([x for x in fx if x[\"ev\"] >= 2.0], key=lambda x: (x[\"ev\"], x[\"pr\"]), reverse=True)[:25]"
new_block = """    all_mkts = [m for f in fx for m in score_markets(f)]
    todays_picks = sorted([x for x in all_mkts if x["ev"] >= 3.5], key=lambda x: (x["ev"], x["pr"]), reverse=True)[:35]"""
src = src.replace(old_line, new_block, 1)
src = src.replace("likely = sorted(fx, key=lambda x: x[\"pr\"], reverse=True)[:25]", "likely = sorted(all_mkts, key=lambda x: x[\"pr\"], reverse=True)[:35]", 1)
src = src.replace("value = sorted([x for x in fx if x[\"ev\"] > 0], key=lambda x: x[\"ev\"], reverse=True)[:30]", "value = sorted([x for x in all_mkts if x[\"ev\"] >= 4.0], key=lambda x: x[\"ev\"], reverse=True)[:40]", 1)

p.write_text(src, encoding="utf-8")
print("MULTI_MARKET_WIRED")
