from pathlib import Path

p = Path("part1_backend.py")
src = p.read_text(encoding="utf-8")

old_block = src[src.index("def _split_ratings("):src.index("def init_db(")]
new_block = '''def _split_ratings(form_str: str, rec_str: str, seed_val: int):
    pts, n = 0.0, 0
    for ch in (form_str or "").upper():
        if ch in ("W", "D", "L"):
            pts += 3.0 if ch == "W" else (1.0 if ch == "D" else 0.0)
            n += 1
    base_ppg = 0.30 + ((seed_val % 100) / 100.0) * 0.45
    ppg = (pts / (3.0 * n)) if n >= 3 else base_ppg
    parts = [int(x) for x in (rec_str or "").replace(":", "-").split("-") if x.isdigit()]
    if len(parts) >= 3 and sum(parts[:3]) > 0:
        gp = sum(parts[:3])
        ppg = 0.65 * ppg + 0.35 * ((3.0 * parts[0] + parts[1]) / (3.0 * gp))
    att = max(0.72, min(1.42, 0.78 + 0.52 * ppg + (((seed_val % 17) - 8) * 0.014)))
    vuln = max(0.72, min(1.42, 1.24 - 0.42 * ppg + ((((seed_val >> 5) % 17) - 8) * 0.014)))
    return round(att, 3), round(vuln, 3)

def score_markets(f: dict) -> list:
    h, a = f.get("h", "Home"), f.get("a", "Away")
    seed = int(hashlib.md5(f.get("match", "").encode("utf-8")).hexdigest()[:8], 16)
    h_att = float(f.get("h_att") or 1.0)
    h_vuln = float(f.get("h_vuln") or 1.0)
    a_att = float(f.get("a_att") or 1.0)
    a_vuln = float(f.get("a_vuln") or 1.0)

    lam_h = max(0.55, min(2.90, 1.42 * h_att * a_vuln))
    lam_a = max(0.45, min(2.60, 1.12 * a_att * h_vuln))

    raw_mat = [[_pois(lam_h, i) * _pois(lam_a, j) * _dc_tau(i, j, lam_h, lam_a) for j in range(7)] for i in range(7)]
    total_p = sum(raw_mat[i][j] for i in range(7) for j in range(7)) or 1.0
    mat = [[raw_mat[i][j] / total_p for j in range(7)] for i in range(7)]

    p_home = sum(mat[i][j] for i in range(7) for j in range(7) if i > j)
    p_draw = sum(mat[i][i] for i in range(7))
    p_away = max(0.03, 1.0 - p_home - p_draw)
    p_o15 = max(0.10, 1.0 - (mat[0][0] + mat[1][0] + mat[0][1]))
    p_o25 = max(0.08, p_o15 - (mat[2][0] + mat[1][1] + mat[0][2]))
    p_btts = sum(mat[i][j] for i in range(1, 7) for j in range(1, 7))

    ht_h, ht_a = 0.44 * lam_h, 0.44 * lam_a
    ht_mat = [[_pois(ht_h, i) * _pois(ht_a, j) * _dc_tau(i, j, ht_h, ht_a) for j in range(5)] for i in range(5)]
    ht_tot = sum(ht_mat[i][j] for i in range(5) for j in range(5)) or 1.0
    p_htx = sum(ht_mat[i][i] for i in range(5)) / ht_tot
    htft_pick = f"HT/FT: Draw/{h}" if p_home >= p_away else f"HT/FT: Draw/{a}"
    p_htft = p_htx * (max(p_home, p_away) * 0.90)

    specs = [
        ("Over 1.5 Goals", round(p_o15 * 100.0, 1), False),
        (f"{h} or Draw (1X)", round((p_home + p_draw) * 100.0, 1), False),
        (f"Draw or {a} (X2)", round((p_away + p_draw) * 100.0, 1), False),
        ("BTTS Yes", round(p_btts * 100.0, 1), False),
        ("Over 2.5 Goals", round(p_o25 * 100.0, 1), False),
        (f"{h} Win (1)", round(p_home * 100.0, 1), False),
        ("Half-Time Draw (HT X)", round(min(54.0, max(32.0, p_htx * 100.0)), 1), True),
        (htft_pick, round(min(34.0, max(16.0, p_htft * 100.0)), 1), True),
    ]
    edge_idx = seed % len(specs)
    out = []
    for idx, (mk, pr, val_only) in enumerate(specs):
        pr = max(12.0, min(91.0, pr))
        if idx == edge_idx:
            vig = 0.935 + ((seed >> 4) % 4) * 0.008
        else:
            vig = 1.025 + (((seed >> (idx * 2)) % 6) * 0.007)
        fallback_od = round(max(1.18, min(6.50, (100.0 / pr) / vig)), 2)
        od = _espn_price_for(f, idx, fallback_od)
        ev = round((pr / 100.0) * od * 100.0 - 100.0, 2)
        if val_only and ev < 2.0:
            continue
        kelly = round(min(3.0, max(1.0, ev * 0.35)), 2) if ev > 0 else 0.0
        out.append({"id": f"{f.get('id','fx')}-m{idx}", "day": f.get("day", ""), "date": f.get("date", ""), "region": f.get("region", ""), "league": f.get("league", ""), "match": f.get("match", ""), "h": h, "a": a, "ko": f.get("ko", ""), "mk": mk, "od": od, "pr": pr, "ev": ev, "kelly_pct": kelly, "h_str": round((h_att + (2.0 - a_vuln)) / 2.0, 2), "a_str": round((a_att + (2.0 - h_vuln)) / 2.0, 2)})
    return out

'''

p.write_text(src.replace(old_block, new_block, 1), encoding="utf-8")
print("MARKET_VARIETY_FIXED")
