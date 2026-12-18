import json
from datetime import datetime
from pathlib import Path

HISTORY_FILE = Path("prediction_history.json")

def record_pick(fixture, market, selection, model_prob, fair_odds, 
                bookie_odds, ev_pct, xg_h=None, xg_a=None, league=None):
    """
    Record every prediction for accuracy tracking and calibration
    Returns: index ID of the recorded pick
    """
    # Load existing history
    if HISTORY_FILE.exists():
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            history = json.load(f)
    else:
        history = []
    
    # Build pick record
    pick_id = len(history) + 1
    pick = {
        "pick_id": pick_id,
        "timestamp": datetime.utcnow().isoformat(),
        "fixture": fixture,
        "league": league,
        "market": market,
        "selection": selection,
        "model_prob": round(model_prob, 4),
        "fair_odds": round(fair_odds, 2),
        "bookie_odds": round(bookie_odds, 2) if bookie_odds else None,
        "ev_pct": round(ev_pct, 2),
        "xg_h": round(xg_h, 2) if xg_h else None,
        "xg_a": round(xg_a, 2) if xg_a else None,
        "result": None,       # "win", "loss", "draw", "void"
        "actual_score": None, # "2-1" format
        "closing_odds": None, # filled later for CLV tracking
    }
    
    history.append(pick)
    
    # Save
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)
    
    print(f"📝 [{pick_id}] RECORDED: {fixture} — {selection} | +{ev_pct:.1f}% EV")
    return pick_id


def update_result(pick_id, result, actual_score=None, closing_odds=None):
    """Update a pick with its final result — call after match finishes"""
    if not HISTORY_FILE.exists():
        return False
    
    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
        history = json.load(f)
    
    for pick in history:
        if pick.get("pick_id") == pick_id:
            pick["result"] = result
            pick["actual_score"] = actual_score
            if closing_odds:
                pick["closing_odds"] = closing_odds
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(history, f, indent=2, ensure_ascii=False)
            print(f"✅ Updated #{pick_id}: {result}")
            return True
    return False


if __name__ == "__main__":
    print("=" * 55)
    print("   📊 PREDICTION RECORDER — READY")
    print("=" * 55)
    print(f"📂 History file: {HISTORY_FILE.resolve()}")
    print(f"📈 Total picks recorded: {len(json.load(open(HISTORY_FILE)))}" if HISTORY_FILE.exists() else "⏳ No picks yet")
    print("\n👉 Usage:")
    print("   record_pick(fixture, market, selection, model_prob, fair_odds, bookie_odds, ev_pct)")
    print("   update_result(pick_id, 'win', '2-1', closing_odds=1.95)")
