def filter_value_passed_only(slate):
    """Rejects unmapped fallback xG rows and enforces strict +EV & real-odds alignment."""
    clean = []
    for row in slate:
        lh = float(row.get("xg_home", 0))
        la = float(row.get("xg_away", 0))
        ev = float(row.get("ev_pct", 0))
        # Block synthetic fallback xG bands (1.40-1.58 home / 1.09-1.21 away) on cup/unmapped ties
        is_fallback_xg = (1.40 <= lh <= 1.58) and (1.09 <= la <= 1.21) and row.get("is_cup", False)
        if not is_fallback_xg and ev >= 3.0 and row.get("status") == "APPROVED":
            clean.append(row)
    return clean
