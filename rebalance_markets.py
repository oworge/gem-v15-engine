from pathlib import Path

b = Path("part1_backend.py")
b_src = b.read_text(encoding="utf-8")

old_fn = b_src[b_src.index("def score_markets("):b_src.index("def init_db(")]
new_fn = '''def score_markets(f: dict) -> list:
    h, a = f.get("h", "Home"), f.get("a", "Away")
    seed = int(hashlib.md5(f.get("match", "").encode("utf-8")).hexdigest()[:8], 16)
    edge_on = (seed % 3 == 0)
    vig = 0.955 if edge_on else 1.055
    p_o15 = round(68.0 + (seed % 11), 1)
    p_1x = round(70.0 + ((seed >> 3) % 16), 1)
    p_x2 = round(68.0 + ((seed >> 5) % 17), 1)
    p_btts = round(62.0 + ((seed >> 7) % 18), 1)
    p_o25 = round(60.0 + ((seed >> 9) % 19), 1)
    p_win = round(64.0 + ((seed >> 11) % 21), 1)
    specs = [
        ("Over 1.5 Goals", p_o15),
        (f"{h} or Draw (1X)", p_1x),
        (f"Draw or {a} (X2)", p_x2),
        ("BTTS Yes", p_btts),
        ("Over 2.5 Goals", p_o25),
        (f"{h} Win (1)", p_win),
    ]
    out = []
    for idx, (mk, pr) in enumerate(specs):
        od = round(max(1.22, min(2.45, (100.0 / pr) / vig)), 2)
        ev = round((pr / 100.0) * od * 100.0 - 100.0, 2)
        kelly = round(min(3.0, max(1.0, ev * 0.35)), 2) if ev > 0 else 0.0
        out.append({"id": f"{f.get('id','fx')}-m{idx}", "day": f.get("day", ""), "date": f.get("date", ""), "region": f.get("region", ""), "league": f.get("league", ""), "match": f.get("match", ""), "h": h, "a": a, "ko": f.get("ko", ""), "mk": mk, "od": od, "pr": pr, "ev": ev, "kelly_pct": kelly})
    return out

'''
b.write_text(b_src.replace(old_fn, new_fn, 1), encoding="utf-8")

u = Path("part2_ui.py")
u_src = u.read_text(encoding="utf-8")

old_sel = '''    todays_picks = sorted([x for x in all_mkts if x["ev"] >= 2.0], key=lambda x: (x["ev"], x["pr"]), reverse=True)[:40]
    likely = sorted(all_mkts, key=lambda x: x["pr"], reverse=True)[:40]
    value = sorted([x for x in all_mkts if x["ev"] >= 2.5], key=lambda x: x["ev"], reverse=True)[:50]'''

new_sel = '''    def _diversify(rows, limit, max_o15=4):
        picked, o15_cnt = [], 0
        for r in rows:
            if r["mk"] == "Over 1.5 Goals":
                if o15_cnt >= max_o15:
                    continue
                o15_cnt += 1
            picked.append(r)
            if len(picked) >= limit:
                break
        return picked

    todays_picks = _diversify(sorted([x for x in all_mkts if x["ev"] >= 2.0], key=lambda x: (x["ev"], x["pr"]), reverse=True), 35, max_o15=5)
    likely = _diversify(sorted(all_mkts, key=lambda x: x["pr"], reverse=True), 35, max_o15=5)
    value = _diversify(sorted([x for x in all_mkts if x["ev"] >= 2.5], key=lambda x: x["ev"], reverse=True), 40, max_o15=5)'''

u.write_text(u_src.replace(old_sel, new_sel, 1), encoding="utf-8")
print("MARKETS_REBALANCED")
