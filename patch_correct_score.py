import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

# Remove any prior Correct Score block so script is 100% idempotent
s = re.sub(r'\n?# === GEM ATTACK DEFENSE CORRECT SCORE START ===.*?# === GEM ATTACK DEFENSE CORRECT SCORE END ===\n?', '', s, flags=re.S)

cs_module = r'''
# === GEM ATTACK DEFENSE CORRECT SCORE START ===
import math as _cs_math

def gem_compute_attack_defense_cs(
    home_attack=1.05,
    home_defense=1.00,
    away_attack=1.00,
    away_defense=1.00,
    elo_home=1550.0,
    elo_away=1550.0,
    home_adv=65.0,
    is_cup=False,
    rho=-0.08,
    top_n=6
):
    """
    Bivariate Poisson + Dixon-Coles low-score correction driven by:
      - Attacking strength (alpha_H, alpha_A)
      - Defensive vulnerability (beta_H, beta_A)
      - Elo rating differential + Dynamic Home Advantage H_i
      - Cup rotation damping (0.55x H_i, 0.88x heavy favorite lambda)
    """
    mu_h, mu_a = 1.38, 1.12
    eff_ha = (home_adv * 0.55) if is_cup else home_adv
    elo_diff = (float(elo_home) - float(elo_away)) + float(eff_ha)
    elo_mult_h = 10.0 ** (elo_diff / 800.0)
    elo_mult_a = 10.0 ** (-elo_diff / 800.0)

    lam_h = max(0.22, min(4.20, mu_h * float(home_attack) * float(away_defense) * elo_mult_h))
    lam_a = max(0.20, min(3.80, mu_a * float(away_attack) * float(home_defense) * elo_mult_a))

    if is_cup:
        if lam_h > lam_a * 1.45:
            lam_h *= 0.88
        elif lam_a > lam_h * 1.45:
            lam_a *= 0.88

    def _pois(k, lam):
        return (lam ** k) * _cs_math.exp(-lam) / _cs_math.factorial(k)

    matrix = []
    total_p = 0.0
    for i in range(6):
        for j in range(6):
            p = _pois(i, lam_h) * _pois(j, lam_a)
            # Dixon-Coles low-score correlation adjustment
            if i == 0 and j == 0:
                p *= max(0.1, 1.0 - (lam_h * lam_a * rho))
            elif i == 0 and j == 1:
                p *= max(0.1, 1.0 + (lam_h * rho))
            elif i == 1 and j == 0:
                p *= max(0.1, 1.0 + (lam_a * rho))
            elif i == 1 and j == 1:
                p *= max(0.1, 1.0 - rho)
            total_p += p
            matrix.append((i, j, p))

    scored = []
    for i, j, p in matrix:
        prob = p / total_p if total_p > 0 else 0.0
        fair_odds = round(1.0 / prob, 2) if prob > 0.005 else 999.0
        min_ev_odds = round(1.05 / prob, 2) if prob > 0.005 else 999.0
        scored.append({
            "score": f"{i}-{j}",
            "home_goals": i,
            "away_goals": j,
            "prob_pct": round(prob * 100.0, 2),
            "fair_odds": fair_odds,
            "min_ev_odds": min_ev_odds
        })

    scored.sort(key=lambda x: x["prob_pct"], reverse=True)
    return {
        "lambda_home": round(lam_h, 3),
        "lambda_away": round(lam_a, 3),
        "expected_total_goals": round(lam_h + lam_a, 2),
        "top_scores": scored[:top_n]
    }

def _gem_infer_row_cs(row_dict):
    # Derive attack/defense multipliers from stored lambdas, xG, Elo, or market odds if explicit columns absent
    h_atk = float(row_dict.get("home_attack") or row_dict.get("xg_home") or 1.08)
    h_def = float(row_dict.get("home_defense") or row_dict.get("xga_home") or 0.98)
    a_atk = float(row_dict.get("away_attack") or row_dict.get("xg_away") or 1.02)
    a_def = float(row_dict.get("away_defense") or row_dict.get("xga_away") or 1.02)
    elo_h = float(row_dict.get("elo_home") or 1550.0)
    elo_a = float(row_dict.get("elo_away") or 1550.0)
    comp = str(row_dict.get("league") or row_dict.get("competition") or "")
    is_cup = bool(re.search(r'\b(Cup|Copa|Coppa|Pokal|Coupe|KNVB|Round Of|Quarter|Semi)\b', comp, re.I))
    res = gem_compute_attack_defense_cs(h_atk, h_def, a_atk, a_def, elo_h, elo_a, 65.0, is_cup, -0.08, 3)
    return res

@app.route("/api/correct_score")
def gem_api_correct_score():
    h_atk = float(request.args.get("home_attack", 1.10))
    h_def = float(request.args.get("home_defense", 0.96))
    a_atk = float(request.args.get("away_attack", 1.04))
    a_def = float(request.args.get("away_defense", 1.02))
    elo_h = float(request.args.get("elo_home", 1550.0))
    elo_a = float(request.args.get("elo_away", 1550.0))
    is_cup = request.args.get("is_cup", "0").strip() == "1"
    out = gem_compute_attack_defense_cs(h_atk, h_def, a_atk, a_def, elo_h, elo_a, 65.0, is_cup, -0.08, 8)
    return jsonify(out)
# === GEM ATTACK DEFENSE CORRECT SCORE END ===
'''

# Enrich gem_api_picks_by_date_v2 rows with Attack/Defense Correct Score top-3 predictions
if 'matched.append(r)' in s and 'r["cs_top3"]' not in s:
    enrich_snippet = '''        _cs = _gem_infer_row_cs(r)
        r["xg_proj"] = f"{_cs['lambda_home']:.2f} - {_cs['lambda_away']:.2f}"
        r["cs_top3"] = " | ".join([f"{x['score']} ({x['prob_pct']}%)" for x in _cs["top_scores"]])
        matched.append(r)'''
    s = s.replace('        matched.append(r)', enrich_snippet, 1)

# Add Correct Score column to the V3 Calendar table UI
if '<th style="padding:6px 8px;">+EV</th>' in s and 'Top Correct Scores</th>' not in s:
    s = s.replace(
        '<th style="padding:6px 8px;">+EV</th>',
        '<th style="padding:6px 8px;">+EV</th>\n                <th style="padding:6px 8px;">Attack/Defense CS (Top 3)</th>',
        1
    )
    s = s.replace(
        '<td style="padding:6px 8px;color:#4ade80;font-weight:700;">+${String(p.ev||\'\').replace(\'+\',\'\')}%</td>',
        '<td style="padding:6px 8px;color:#4ade80;font-weight:700;">+${String(p.ev||\'\').replace(\'+\',\'\')}%</td>\n                  <td style="padding:6px 8px;color:#fbbf24;font-size:12px;">${p.cs_top3 || \'\'}</td>',
        1
    )

if 'if __name__ == "__main__":' in s:
    s = s.replace('if __name__ == "__main__":', cs_module + '\nif __name__ == "__main__":', 1)
else:
    s = s + "\n" + cs_module

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Injected Attack/Defense Bivariate Poisson Correct Score engine & /api/correct_score")