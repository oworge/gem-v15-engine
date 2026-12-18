import json
from datetime import datetime
from pathlib import Path

def record_pick(fixture, market, selection, model_prob, fair_odds, bookie_odds, ev_pct):
    """Save every pick to history for accuracy tracking"""
    history_file = Path("prediction_history.json")
    
    # Load existing history
    if history_file.exists():
        with open(history_file, "r", encoding="utf-8") as f:
            history = json.load(f)
    else:
        history = []
    
    # Add new pick
    pick = {
        "timestamp": datetime.utcnow().isoformat(),
        "fixture": fixture,
        "market": market,
        "selection": selection,
        "model_prob": model_prob,
        "fair_odds": fair_odds,
        "bookie_odds": bookie_odds,
        "ev_pct": ev_pct,
        "result": None,      # "win", "loss", or "void" — filled later
        "actual_result": None  # home_score-away_score
    }
    
    history.append(pick)
    
    # Save back
    with open(history_file, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)
    
    print(f"📝 Recorded: {fixture} — {selection} @ +{ev_pct:.1f}% EV")
    return len(history)

if __name__ == "__main__":
    print("✅ Pick recorder ready — call record_pick() when generating picks")
