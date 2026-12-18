import json
import math
import os
from datetime import datetime, timezone


def shin_devig(decimal_odds):
    """Strip bookmaker overround using Shin's exact insider-bias solver."""
    valid = [float(o) for o in decimal_odds if o and float(o) > 1.0]
    if len(valid) < 2:
        return [1.0 / o if o > 1.0 else 0.0 for o in decimal_odds]

    inv = [1.0 / o for o in valid]
    overround = sum(inv)
    if overround <= 1.0:
        return [p / overround for p in inv]

    lo, hi = 0.0, 0.9999
    for _ in range(45):
        z = 0.5 * (lo + hi)
        denom = 2.0 * (1.0 - z)
        total = sum(
            (math.sqrt(z * z + 4.0 * (1.0 - z) * (p * p / overround)) - z) / denom
            for p in inv
        )
        if total > 1.0:
            lo = z
        else:
            hi = z

    z = 0.5 * (lo + hi)
    denom = 2.0 * (1.0 - z)
    probs = [
        (math.sqrt(z * z + 4.0 * (1.0 - z) * (p * p / overround)) - z) / denom
        for p in inv
    ]
    norm = sum(probs)
    return [round(p / norm, 6) for p in probs]


def adjust_lambdas_for_xi(home_lambda, away_lambda, home_missing_impact=0.0, away_missing_impact=0.0, home_gk_backup=False, away_gk_backup=False):
    """T-55m Starting XI shock adjustment for goal expectancies."""
    h_mult = max(0.65, 1.0 - float(home_missing_impact))
    a_mult = max(0.65, 1.0 - float(away_missing_impact))

    adj_home = home_lambda * h_mult * (1.08 if away_gk_backup else 1.0)
    adj_away = away_lambda * a_mult * (1.08 if home_gk_backup else 1.0)
    return round(adj_home, 4), round(adj_away, 4)


def get_brier_throttle(root_path, league="", market=""):
    """Closed-loop Brier audit: cuts Kelly multiplier to 0.5x if calibration drifts."""
    log_fp = os.path.join(root_path, "data", "settlement_log.json")
    if not os.path.exists(log_fp):
        return {"multiplier": 1.0, "brier": None, "status": "uncalibrated_default"}

    try:
        with open(log_fp, "r", encoding="utf-8") as f:
            stats = json.load(f)
    except Exception:
        return {"multiplier": 1.0, "brier": None, "status": "read_fallback"}

    brier = stats.get("brier_score")
    if brier is None:
        return {"multiplier": 1.0, "brier": None, "status": "insufficient_sample"}

    brier = float(brier)
    if brier > 0.245:
        return {"multiplier": 0.5, "brier": brier, "status": "throttled_high_brier"}
    if brier > 0.215:
        return {"multiplier": 0.75, "brier": brier, "status": "caution_brier"}
    return {"multiplier": 1.0, "brier": brier, "status": "optimal"}


def solve_portfolio_kelly(picks, root_path, kelly_fraction=0.25, max_slate_exposure=0.15):
    """Simultaneous slate Kelly optimizer with cross-pick correlation penalties."""
    if not picks:
        return []

    throttle = get_brier_throttle(root_path)["multiplier"]
    league_counts = {}
    for p in picks:
        lg = str(p.get("league", "unknown"))
        league_counts[lg] = league_counts.get(lg, 0) + 1

    sized = []
    raw_total = 0.0
    for p in picks:
        prob = float(p.get("prob", 0.0))
        odds = float(p.get("bookie_odds", 0.0))
        if odds <= 1.0 or prob <= 0.0:
            item = dict(p, kelly_stake_pct=0.0, ev_pct=0.0)
            sized.append(item)
            continue

        ev = (prob * odds) - 1.0
        full_kelly = max(0.0, ev / (odds - 1.0))
        lg = str(p.get("league", "unknown"))
        corr_penalty = 1.0 / (1.0 + 0.35 * (league_counts[lg] - 1))

        stake = full_kelly * kelly_fraction * throttle * corr_penalty
        raw_total += stake
        sized.append(dict(p, _raw_stake=stake, ev_pct=round(ev * 100.0, 2)))

    scale = min(1.0, max_slate_exposure / raw_total) if raw_total > 0 else 1.0
    for item in sized:
        final_pct = round(item.pop("_raw_stake", 0.0) * scale * 100.0, 2)
        item["kelly_stake_pct"] = final_pct
        item["brier_multiplier"] = throttle
    return sized


def record_t60_snapshot(root_path, snapshots):
    """Persist T-60s pre-kickoff closing prices for true CLV auditing."""
    data_dir = os.path.join(root_path, "data")
    os.makedirs(data_dir, exist_ok=True)
    fp = os.path.join(data_dir, "t60_closing_lines.json")

    existing = []
    if os.path.exists(fp):
        try:
            with open(fp, "r", encoding="utf-8") as f:
                existing = json.load(f)
        except Exception:
            existing = []

    stamp = datetime.now(timezone.utc).isoformat()
    for s in snapshots:
        entry = dict(s, captured_at=stamp)
        if "closing_odds" in entry and isinstance(entry["closing_odds"], list):
            entry["shin_true_probs"] = shin_devig(entry["closing_odds"])
        existing.append(entry)

    with open(fp, "w", encoding="utf-8") as f:
        json.dump(existing[-2000:], f, indent=2)
    return {"ok": True, "saved": len(snapshots), "total_logged": len(existing[-2000:])}
