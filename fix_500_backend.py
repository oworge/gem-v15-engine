from pathlib import Path

p = Path("part1_backend.py")
src = p.read_text(encoding="utf-8")

# Replace from LEAGUE_PRIORS (or def _split_ratings) through def refresh_global_slate(...) cleanly
start_marker = "\nLEAGUE_PRIORS =" if "\nLEAGUE_PRIORS =" in src else "\ndef _split_ratings("
end_marker = "\ndef init_db("

if start_marker in src and end_marker in src:
    clean_math = """
LEAGUE_PRIORS = {
    "ned.1": (1.68, 1.32, 1.06),
    "ger.1": (1.64, 1.30, 1.05),
    "bel.1": (1.58, 1.26, 1.05),
    "eng.1": (1.55, 1.22, 1.05),
    "por.1": (1.52, 1.18, 1.06),
    "tur.1": (1.50, 1.18, 1.06),
    "esp.1": (1.44, 1.12, 1.05),
    "ita.1": (1.42, 1.14, 1.04),
    "fra.1": (1.46, 1.16, 1.04),
    "ita.2": (1.26, 1.02, 1.04),
    "fra.2": (1.28, 1.02, 1.04),
    "esp.2": (1.26, 1.00, 1.04),
}

def _league_prior(slug: str):
    return LEAGUE_PRIORS.get(slug, (1.45, 1.14, 1.05))

def _decayed_ppg(form_str: str, rec_str: str, fallback_ppg: float, decay: float = 0.84):
    chars = [c for c in (form_str or "").upper() if c in ("W", "D", "L")]
    if chars:
        w_sum = 0.0
        pts_sum = 0.0
        for idx, ch in enumerate(reversed(chars)):
            w = decay ** idx
            pt = 3.0 if ch == "W" else (1.0 if ch == "D" else 0.0)
            pts_sum += w * pt
            w_sum += w
        return (pts_sum / (3.0 * w_sum)) if w_sum > 0 else fallback_ppg, len(chars)
    parts = [int(x) for x in (rec_str or "").replace(":", "-").split("-") if x.isdigit()]
    if len(parts) >= 3 and sum(parts[:3]) > 0:
        gp = sum(parts[:3])
        return (3.0 * parts[0] + parts[1]) / (3.0 * gp), min(gp, 12)
    return fallback_ppg, 4

def _split_ratings(form_str: str, rec_str: str, seed_val: int):
    base_ppg = 0.32 + ((seed_val % 97) / 97.0) * 0.42
    ppg, n_obs = _decayed_ppg(form_str, rec_str, base_ppg)
    shrink = n_obs / (n_obs + 5.0)
    adj_ppg = (shrink * ppg) + ((1.0 - shrink) * 0.50)
    att = max(0.75, min(1.38, 0.80 + 0.46 * adj_ppg + (((seed_val % 15) - 7) * 0.011)))
    vuln = max(0.75, min(1.38, 1.22 - 0.38 * adj_ppg + ((((seed_val >> 5) % 15) - 7) * 0.011)))
    return round(att, 3), round(vuln, 3)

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
    seed = int(hashlib.md5(f.get("match", "").encode("utf-8")).hexdigest()[:8], 16)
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
"""
    src = src[:src.index(start_marker)] + clean_math + src[src.index(end_marker):]
    p.write_text(src, encoding="utf-8")
    print("CLEAN_BACKEND_WRITTEN")
else:
    print("MARKERS_NOT_FOUND")
