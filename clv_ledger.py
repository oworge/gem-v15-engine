import json, os
from datetime import datetime, timezone

LEDGER_FILE = "clv_ledger.json"

try:
    from google.cloud import firestore
    db = firestore.Client()
    USE_FIRESTORE = True
except Exception:
    db = None
    USE_FIRESTORE = False

def power_devig(odds_list):
    # Power method removes favorite-longshot bias better than multiplicative normalization
    inv = [1.0 / o for o in odds_list if o > 1.0]
    overround = sum(inv)
    if overround <= 1.0:
        return [round(p, 4) for p in inv], 0.0
    lo, hi = 1.0, 5.0
    for _ in range(40):
        mid = (lo + hi) / 2.0
        s = sum(p ** mid for p in inv)
        if s > 1.0:
            lo = mid
        else:
            hi = mid
    k = (lo + hi) / 2.0
    fair_probs = [round(p ** k, 4) for p in inv]
    return fair_probs, round((overround - 1.0) * 100, 2)

def log_bet(fixture, selection, taken_odds, closing_odds, all_closing_market_odds):
    fair_probs, vig_pct = power_devig(all_closing_market_odds)
    idx = min(range(len(all_closing_market_odds)), key=lambda i: abs(all_closing_market_odds[i] - closing_odds)) if all_closing_market_odds else 0
    fair_close_odds = round(1.0 / fair_probs[idx], 3) if fair_probs else closing_odds
    clv_pct = round(((taken_odds / fair_close_odds) - 1.0) * 100, 2)
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "fixture": fixture,
        "selection": selection,
        "taken_odds": taken_odds,
        "closing_odds": closing_odds,
        "vig_free_close": fair_close_odds,
        "book_vig_pct": vig_pct,
        "clv_pct": clv_pct
    }
    if USE_FIRESTORE:
        db.collection("gem_v15_clv_ledger").add(entry)
    else:
        data = json.load(open(LEDGER_FILE)) if os.path.exists(LEDGER_FILE) else []
        data.append(entry)
        with open(LEDGER_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    return entry

def get_clv_summary():
    if USE_FIRESTORE:
        docs = db.collection("gem_v15_clv_ledger").order_by("timestamp").stream()
        data = [d.to_dict() for d in docs]
    else:
        data = json.load(open(LEDGER_FILE)) if os.path.exists(LEDGER_FILE) else []
    if not data:
        return {"total_bets": 0, "avg_clv_pct": 0.0, "beat_rate_pct": 0.0, "storage": "firestore" if USE_FIRESTORE else "local", "status": "Awaiting 200+ sample"}
    avg_clv = round(sum(x["clv_pct"] for x in data) / len(data), 2)
    beat_rate = round(sum(1 for x in data if x["clv_pct"] > 0) / len(data) * 100, 1)
    return {
        "total_bets": len(data),
        "avg_clv_pct": avg_clv,
        "beat_rate_pct": beat_rate,
        "beats_bookies": avg_clv >= 2.0 and len(data) >= 200,
        "storage": "firestore" if USE_FIRESTORE else "local",
        "recent": data[-10:]
    }
