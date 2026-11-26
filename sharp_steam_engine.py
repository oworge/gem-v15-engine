def _am(v):
    try:
        x = float(v)
        return round(1 + x / 100.0, 3) if x > 0 else (round(1 + 100.0 / abs(x), 3) if x < 0 else None)
    except Exception:
        return None

def evaluate_steam(comp, side="home"):
    odds_list = comp.get("odds") or []
    if not odds_list or not isinstance(odds_list[0], dict):
        return 0.0, ""
    ml = odds_list[0].get("moneyline") or {}
    node = ml.get(side) or {}
    op = _am((node.get("open") or {}).get("odds"))
    cl = _am((node.get("close") or {}).get("odds"))
    if not op or not cl or op <= 1.01 or cl <= 1.01:
        return 0.0, ""
    # Positive move = price shortened (sharp backing); negative = price drifted
    p_open, p_close = 1.0 / op, 1.0 / cl
    delta_pct = (p_close - p_open) * 100.0
    if delta_pct >= 3.5:
        return 1.8, f" | Steam +{delta_pct:.1f}% ({op:.2f}->{cl:.2f})"
    elif delta_pct <= -4.0:
        return -2.5, f" | Drift {delta_pct:.1f}% ({op:.2f}->{cl:.2f})"
    return 0.0, ""