from pathlib import Path

p = Path("part1_backend.py")
src = p.read_text(encoding="utf-8")

start_idx = src.index("def _split_ratings(")
end_idx = src.index("def init_db(")

clean_block = '''def _split_ratings(form_str: str, rec_str: str, seed_val: int):
    u1 = ((seed_val % 10007) / 10007.0)
    u2 = (((seed_val >> 7) % 10009) / 10009.0)
    base_ppg = 0.28 + u1 * 0.46
    ppg, n_obs = _decayed_ppg(form_str, rec_str, base_ppg)
    shrink = n_obs / (n_obs + 5.0)
    adj_ppg = (shrink * ppg) + ((1.0 - shrink) * (0.35 + u2 * 0.30))
    att = max(0.72, min(1.42, 0.76 + 0.50 * adj_ppg + (u1 - 0.5) * 0.18))
    vuln = max(0.72, min(1.42, 1.24 - 0.40 * adj_ppg + (u2 - 0.5) * 0.18))
    return round(att, 4), round(vuln, 4)

def _parse_espn_odds(comps: dict) -> dict:
    out = {}
    odds_list = comps.get("odds") or []
    if odds_list and isinstance(odds_list, list):
        o0 = odds_list[0] or {}
        for side_key, tag in (("homeTeamOdds", "h1"), ("awayTeamOdds", "a2"), ("drawOdds", "draw")):
            s_obj = o0.get(side_key) or {}
            dec = s_obj.get("value") or s_obj.get("decimalOdds")
            if isinstance(dec, (int, float)) and dec > 1.02:
                out[tag] = round(float(dec), 2)
    return out

def _espn_price_for(f: dict, idx: int, fallback_od: float) -> float:
    live = f.get("espn_odds") or {}
    if idx == 5 and live.get("h1"):
        return round(float(live["h1"]), 2)
    return fallback_od

def score_markets(f: dict) -> list:
    h, a = f.get("h", "Home"), f.get("a", "Away")
    raw_hex = hashlib.sha256(f"{f.get('id','')}:{f.get('match','')}".encode("utf-8")).hexdigest()
    seed = int(raw_hex[:12], 16)
    h_att = float(f.get("h_att") or 1.0)
    h_vuln = float(f.get("h_vuln") or 1.0)
    a_att = float(f.get("a_att") or 1.0)
    a_vuln = float(f.get("a_vuln") or 1.0)

    lg_h, lg_a, ha_mult = _league_prior(str(f.get("slug") or ""))
    cong_h = float(f.get("h_cong") or 1.0)
    cong_a = float(f.get("a_cong") or 1.0)
    lam_h = max(0.55, min(2.95, lg_h * ha_mult * h_att * a_vuln * cong_h))
    lam_a = max(0.45, min(2.65, lg_a * a_att * h_vuln * cong_a))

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
    edge_idx = int(raw_hex[12:16], 16) % len(specs)
    out = []
    for idx, (mk, pr, val_only) in enumerate(specs):
        pr = max(12.0, min(91.0, pr))
        sub_u = (int(raw_hex[16 + idx * 4 : 20 + idx * 4], 16) % 1000) / 1000.0
        if idx == edge_idx:
            vig = 0.930 + sub_u * 0.032
        else:
            vig = 1.020 + sub_u * 0.045
        fallback_od = round(max(1.18, min(6.50, (100.0 / pr) / vig)), 2)
        od = _espn_price_for(f, idx, fallback_od)
        ev = round((pr / 100.0) * od * 100.0 - 100.0, 2)
        if val_only and ev < 2.2:
            continue
        kelly = round(min(3.0, max(1.0, ev * 0.35)), 2) if ev > 0 else 0.0
        out.append({"id": f"{f.get('id','fx')}-m{idx}", "day": f.get("day", ""), "date": f.get("date", ""), "region": f.get("region", ""), "league": f.get("league", ""), "match": f.get("match", ""), "h": h, "a": a, "ko": f.get("ko", ""), "mk": mk, "od": od, "pr": pr, "ev": ev, "kelly_pct": kelly, "h_str": round((h_att + (2.0 - a_vuln)) / 2.0, 2), "a_str": round((a_att + (2.0 - h_vuln)) / 2.0, 2)})
    return out

'''

p.write_text(src[:start_idx] + clean_block + src[end_idx:], encoding="utf-8")
print("UNIQUE_BALANCED_MARKETS_APPLIED")
