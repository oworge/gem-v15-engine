import ast
s = open("fixture_fetcher.py", encoding="utf-8").read().lstrip("\ufeff")
if "save_tab(\"pro\"" not in s and "save_tab(\x27matches\x27" in s or "save_tab(\"matches\"" in s:
    hook = """
    try:
        import daily_refresh
        daily_refresh.save_tab("matches", {"by_date": by_d})
        today_list = by_d.get(d, [])
        potd = today_list[0] if len(today_list) > 0 else None
        enh  = today_list[1] if len(today_list) > 1 else potd
        legs = []
        for m in today_list[:3]:
            legs.append({"pick": f"{m[\"fixture\"]} · Over 1.5 Goals", "odds": 1.15, "prob": 85, "meta": f"{m[\"league\"]} · {d}, {m[\"ko\"]}"})
        pro_data = {
            "pick_of_the_day": potd,
            "enhanced_pick": enh,
            "today_accas": [{"title": "Daily 3-Fold (Auto)", "odds": round(1.15**len(legs), 2) if legs else 1.0, "chance": 61, "legs": legs}] if legs else [],
            "running_accas": []
        }
        daily_refresh.save_tab("pro", pro_data)
    except Exception as e: errs.append(str(e))"""
    s = s.replace("    try: import daily_refresh; daily_refresh.save_tab(\"matches\", {\"by_date\": by_d})\n    except Exception as e: errs.append(str(e))", hook)
    ast.parse(s)
    open("fixture_fetcher.py", "w", encoding="utf-8").write(s)
    print("[OK] fixture_fetcher.py now auto-updates BOTH matches and pro tabs!")
else:
    print("[SKIP] Already wired or pattern not found.")
