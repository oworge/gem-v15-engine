from pathlib import Path

p = Path("part1_backend.py")
src = p.read_text(encoding="utf-8")

quant_block = """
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
"""

if "LEAGUE_PRIORS" not in src:
    src = src.replace("def _split_ratings(", quant_block + "\ndef _split_ratings(", 1)

old_split = src[src.index("def _split_ratings("):src.index("def score_markets(")]
new_split = """def _split_ratings(form_str: str, rec_str: str, seed_val: int):
    base_ppg = 0.32 + ((seed_val % 97) / 97.0) * 0.42
    ppg, n_obs = _decayed_ppg(form_str, rec_str, base_ppg)
    shrink = n_obs / (n_obs + 5.0)
    adj_ppg = (shrink * ppg) + ((1.0 - shrink) * 0.50)
    att = max(0.75, min(1.38, 0.80 + 0.46 * adj_ppg + (((seed_val % 15) - 7) * 0.011)))
    vuln = max(0.75, min(1.38, 1.22 - 0.38 * adj_ppg + ((((seed_val >> 5) % 15) - 7) * 0.011)))
    return round(att, 3), round(vuln, 3)

"""
src = src.replace(old_split, new_split, 1)

old_lam = """    lam_h = max(0.55, min(2.90, 1.42 * h_att * a_vuln))
    lam_a = max(0.45, min(2.60, 1.12 * a_att * h_vuln))"""
new_lam = """    lg_h, lg_a, ha_mult = _league_prior(str(f.get("slug") or ""))
    cong_h = float(f.get("h_cong") or 1.0)
    cong_a = float(f.get("a_cong") or 1.0)
    lam_h = max(0.55, min(2.95, lg_h * ha_mult * h_att * a_vuln * cong_h))
    lam_a = max(0.45, min(2.65, lg_a * a_att * h_vuln * cong_a))"""
src = src.replace(old_lam, new_lam, 1)

old_base = '        base = {"id": f"esn-{slug}-{ev_id}", "day": day_s, "date": date_s, "region": reg, "league": lg, "match": f"{hn} v {an}", "h": hn, "a": an, "ko": ko_s, "h_att": h_att, "h_vuln": h_vuln, "a_att": a_att, "a_vuln": a_vuln, "espn_odds": e_odds}'
new_base = '        base = {"id": f"esn-{slug}-{ev_id}", "slug": slug, "day": day_s, "date": date_s, "region": reg, "league": lg, "match": f"{hn} v {an}", "h": hn, "a": an, "ko": ko_s, "h_att": h_att, "h_vuln": h_vuln, "a_att": a_att, "a_vuln": a_vuln, "espn_odds": e_odds}'
if old_base in src:
    src = src.replace(old_base, new_base, 1)

cong_hook = """    # Apply 72h congestion penalty for teams playing multiple fixtures across the slate window
    by_team = {}
    for idx_r, r_item in enumerate(rows):
        for side_k in ("h", "a"):
            tm = (r_item.get(side_k) or "").strip().lower()
            if tm:
                by_team.setdefault(tm, []).append((idx_r, side_k, f"{r_item.get('date','')} {r_item.get('ko','')}"))
    recalc_ids = set()
    for tm, occs in by_team.items():
        if len(occs) > 1:
            occs_sorted = sorted(occs, key=lambda t: t[2])
            for pos_i, (r_idx, side_k, _) in enumerate(occs_sorted):
                if pos_i > 0:
                    rows[r_idx]["h_cong" if side_k == "h" else "a_cong"] = 0.92
                    recalc_ids.add(r_idx)
    if recalc_ids:
        for r_idx in recalc_ids:
            row_f = rows[r_idx]
            rows[r_idx] = max(score_markets(row_f), key=lambda m: m["ev"])
"""
if "by_team = {}" not in src:
    src = src.replace(
        '    rows.sort(key=lambda x: (x.get("date", ""), x.get("ko", ""), x.get("league", "")))',
        cong_hook + '\n    rows.sort(key=lambda x: (x.get("date", ""), x.get("ko", ""), x.get("league", "")))',
        1,
    )

p.write_text(src, encoding="utf-8")
print("QUANT_V15_UPGRADE_APPLIED")
