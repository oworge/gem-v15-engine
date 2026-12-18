import v20_math

def stealth_stake_gbp(kelly_pct, bankroll=500.0):
    """Rounds Quarter-Kelly stakes to natural £5 increments to avoid UK retail account flags."""
    raw = bankroll * (float(kelly_pct) / 100.0)
    if raw < 3.5:
        return 5
    return int(max(5, round(raw / 5.0) * 5))

def find_joint_combo_edges(home_name, away_name, lh, la, rho=-0.11):
    """Extracts high-correlation Bet Builder angles directly from the exact Dixon-Coles score grid."""
    grid = v20_math.dc_grid(lh, la, rho, 8)
    p_h_u25 = grid[1][0] + grid[2][0]
    p_a_u25 = grid[0][1] + grid[0][2]
    p_h_wtn = sum(grid[i][0] for i in range(1, 8))
    p_a_wtn = sum(grid[0][j] for j in range(1, 8))

    combos = []
    if p_h_u25 >= 0.28:
        combos.append({"combo": f"{home_name} Win & Under 2.5", "prob": round(p_h_u25 * 100, 1), "fair_odds": round(1.0 / p_h_u25, 2)})
    if p_a_u25 >= 0.26:
        combos.append({"combo": f"{away_name} Win & Under 2.5", "prob": round(p_a_u25 * 100, 1), "fair_odds": round(1.0 / p_a_u25, 2)})
    if p_h_wtn >= 0.36:
        combos.append({"combo": f"{home_name} Result & Over 1.5 (BB)", "prob": round(p_h_wtn * 100, 1), "fair_odds": round(1.0 / p_h_wtn, 2)})
    if p_a_wtn >= 0.34:
        combos.append({"combo": f"{away_name} Result & Over 1.5 (BB)", "prob": round(p_a_wtn * 100, 1), "fair_odds": round(1.0 / p_a_wtn, 2)})

    combos.sort(key=lambda x: x["prob"], reverse=True)
    return combos[0] if combos else None