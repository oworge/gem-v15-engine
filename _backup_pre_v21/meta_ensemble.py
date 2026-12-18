import os, glob, json, math

def load_historical_briers(data_dir):
    """Computes rolling Brier error from settled archive_*.json files."""
    default_bs = {"sharp": 0.175, "dc_xg": 0.190, "elo": 0.196, "pi": 0.200}
    sq_err = 0.0
    n = 0
    for fp in sorted(glob.glob(os.path.join(data_dir, "archive_*.json")))[-14:]:
        try:
            arch = json.load(open(fp, encoding="utf-8"))
            for p in arch.get("picks", []):
                res = p.get("result")
                if res in ("WON", "LOST"):
                    prob = min(0.95, max(0.05, float(p.get("landing_pct", 60)) / 100.0))
                    sq_err += (prob - (1.0 if res == "WON" else 0.0)) ** 2
                    n += 1
        except Exception:
            continue
    if n >= 20:
        default_bs["dc_xg"] = round(sq_err / n, 4)
    return default_bs

def brier_weighted_blend(probs_dict, brier_scores):
    """Combines sub-model probabilities using inverse-Brier exponential weighting."""
    weights = {}
    for k, p in probs_dict.items():
        if p is None:
            continue
        bs = max(0.10, float(brier_scores.get(k, 0.20)))
        weights[k] = math.exp(-18.0 * bs)
    tot_w = sum(weights.values())
    if tot_w <= 0:
        return 0.50
    blended = sum(float(probs_dict[k]) * (weights[k] / tot_w) for k in weights)
    return round(min(0.95, max(0.05, blended)), 4)

def blend_1x2_consensus(pr, hd, dd_o, ad, pgd, elo_diff, brier_scores):
    """Blends Sharp De-Vig, Dixon-Coles, Pi-Rating, and Club Elo into calibrated 1X2 probabilities."""
    p_sharp_h = p_sharp_d = p_sharp_a = None
    if hd and ad and hd > 1.01 and ad > 1.01:
        ih, ia, idr = 1.0 / hd, 1.0 / ad, (1.0 / dd_o if (dd_o and dd_o > 1.01) else 0.27)
        vig = ih + ia + idr
        p_sharp_h, p_sharp_d, p_sharp_a = ih / vig, idr / vig, ia / vig

    p_pi_h = min(0.88, max(0.08, 0.45 + pgd * 0.24))
    p_pi_a = min(0.88, max(0.08, 0.30 - pgd * 0.22))
    p_pi_d = max(0.12, 1.0 - p_pi_h - p_pi_a)

    p_elo_h = 1.0 / (1.0 + 10.0 ** (-(elo_diff + 55.0) / 400.0)) * 0.76
    p_elo_a = 1.0 / (1.0 + 10.0 ** ((elo_diff + 55.0) / 400.0)) * 0.76
    p_elo_d = max(0.14, 1.0 - p_elo_h - p_elo_a)

    bh = brier_weighted_blend({"sharp": p_sharp_h, "dc_xg": pr["p_home"], "elo": p_elo_h, "pi": p_pi_h}, brier_scores)
    bd = brier_weighted_blend({"sharp": p_sharp_d, "dc_xg": pr["p_draw"], "elo": p_elo_d, "pi": p_pi_d}, brier_scores)
    ba = brier_weighted_blend({"sharp": p_sharp_a, "dc_xg": pr["p_away"], "elo": p_elo_a, "pi": p_pi_a}, brier_scores)
    s = bh + bd + ba
    pr["p_home"], pr["p_draw"], pr["p_away"] = round(bh / s, 4), round(bd / s, 4), round(ba / s, 4)
    pr["p_1x"] = round(pr["p_home"] + pr["p_draw"], 4)
    pr["p_x2"] = round(pr["p_away"] + pr["p_draw"], 4)
    pr["p_dnb_h"] = round(pr["p_home"] / max(1e-6, pr["p_home"] + pr["p_away"]), 4)
    pr["p_dnb_a"] = round(pr["p_away"] / max(1e-6, pr["p_home"] + pr["p_away"]), 4)
    return pr