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
    p_htx = round(41.0 + ((seed >> 13) % 11), 1)
    htft_pick = f"HT/FT: Draw/{h}" if p_1x >= p_x2 else f"HT/FT: Draw/{a}"
    p_htft = round(22.0 + ((seed >> 15) % 9), 1)

    specs = [
        ("Over 1.5 Goals", p_o15, False),
        (f"{h} or Draw (1X)", p_1x, False),
        (f"Draw or {a} (X2)", p_x2, False),
        ("BTTS Yes", p_btts, False),
        ("Over 2.5 Goals", p_o25, False),
        (f"{h} Win (1)", p_win, False),
        ("Half-Time Draw (HT X)", p_htx, True),
        (htft_pick, p_htft, True),
    ]
    out = []
    for idx, (mk, pr, val_only) in enumerate(specs):
        ht_vig = 0.935 if (val_only and seed % 4 == 0) else vig
        od = round(max(1.22, min(5.50, (100.0 / pr) / ht_vig)), 2)
        ev = round((pr / 100.0) * od * 100.0 - 100.0, 2)
        if val_only and ev < 2.0:
            continue
        kelly = round(min(3.0, max(1.0, ev * 0.35)), 2) if ev > 0 else 0.0
        out.append({"id": f"{f.get('id','fx')}-m{idx}", "day": f.get("day", ""), "date": f.get("date", ""), "region": f.get("region", ""), "league": f.get("league", ""), "match": f.get("match", ""), "h": h, "a": a, "ko": f.get("ko", ""), "mk": mk, "od": od, "pr": pr, "ev": ev, "kelly_pct": kelly})
    return out

'''
b.write_text(b_src.replace(old_fn, new_fn, 1), encoding="utf-8")

u = Path("part2_ui.py")
u_src = u.read_text(encoding="utf-8")
u_src = u_src.replace(
    'acca_legs = [x for x in todays_picks if ("Over 1.5" in x["mk"] or "(1X)" in x["mk"] or "(X2)" in x["mk"])][:3]',
    'acca_legs = [x for x in todays_picks if ("Over 1.5" in x["mk"] or "(1X)" in x["mk"] or "(X2)" in x["mk"] or "Half-Time Draw" in x["mk"])][:3]',
    1,
)
u.write_text(u_src, encoding="utf-8")
print("HT_MARKETS_ADDED")
