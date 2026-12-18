# ==========================================================
# validate_picks.py — Run ALL upgrade checks on your daily slip
# ==========================================================
import json
from gem_upgrades import vet_selection

print("=" * 60)
print("   🔍 GM V15 PRO — ENHANCED PICK VALIDATION")
print("=" * 60)

# Load your slip
with open("daily_auto_slip.json", "r", encoding="utf-8") as f:
    data = json.load(f)

picks = data.get("slip", [])
print(f"📊 Picks loaded: {len(picks)}")

approved = []
rejected = []

for i, pick in enumerate(picks, 1):
    print(f"\n─── PICK #{i}: {pick.get('fixture', 'Unknown')} ───")
    fixture = {
        "ev_pct": pick.get("ev_pct", pick.get("ev", 0)),
        "odds": pick.get("odds", 1.0),
        "model_prob": pick.get("model_prob", 0.5),
        "book_implied": 1.0 / pick.get("odds", 2.0) if pick.get("odds", 0) > 0 else 0.5,
        "clv_pct": pick.get("clv_pct", 0),
        "minutes_to_kickoff": None
    }
    
    ok, status, score, msgs = vet_selection(fixture)
    for m in msgs:
        print(m)
    
    if ok:
        pick["gem_score"] = round(score, 2)
        approved.append(pick)
    else:
        pick["rejected_reason"] = status
        rejected.append(pick)

# Sort approved by confidence score
approved.sort(key=lambda x: x.get("gem_score", 0), reverse=True)

# Save results
output = {
    "engine": "GEM-V15.0-ENHANCED",
    "approved_count": len(approved),
    "rejected_count": len(rejected),
    "top_picks": approved[:6],
    "all_approved": approved,
    "rejected": rejected
}

with open("daily_auto_slip.validated.json", "w", encoding="utf-8") as f:
    json.dump(output, f, indent=2)

# Summary
print("\n" + "=" * 60)
print("   📈 VALIDATION COMPLETE")
print("=" * 60)
print(f"✅ Approved:   {len(approved)}")
print(f"❌ Rejected:   {len(rejected)}")
print(f"📂 Saved:      daily_auto_slip.validated.json")

if approved:
    print("\n🏆 TOP PICKS BY CONFIDENCE SCORE:")
    for i, p in enumerate(approved[:5], 1):
        print(f"   #{i} +{p.get('ev_pct',0):.1f}% EV — {p.get('fixture','')}")
        print(f"      {p.get('selection','')} @ {p.get('odds',0)}")
else:
    print("\n📌 No selections passed all gates today — quality > quantity")

print("\n👉 Use daily_auto_slip.validated.json for your Value tab\n")
