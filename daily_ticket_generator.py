import json
from datetime import datetime
from itertools import combinations

MIN_EV = 5.0
MIN_ODDS = 1.50
MAX_ODDS = 4.50
MAX_PER_FIXTURE = 2
BANKROLL = 500.00
KELLY_FRAC = 0.40
MAX_STAKE = 15.00
DATA_FILE = "dashboard_global.json"

print("=" * 65)
print("   GEM-V15 DAILY VALUE TICKET GENERATOR — ALL MARKETS")
print("=" * 65)

with open(DATA_FILE, "r", encoding="utf-8") as f:
    raw = json.load(f)

# ✅ Unwrap ANY structure safely
if isinstance(raw, dict):
    if "data" in raw:
        all_picks = raw["data"]
    elif "picks" in raw:
        all_picks = raw["picks"]
    else:
        all_picks = [raw]  # Single dict wrapped
elif isinstance(raw, list):
    all_picks = raw
else:
    print("ERROR: Unexpected data format:", type(raw).__name__)
    print("Content preview:", str(raw)[:200])
    exit(1)

# Filter out any string items (not proper pick objects)
all_picks = [p for p in all_picks if isinstance(p, dict)]
print("Total fixtures scanned: {} (after cleaning)".format(len(all_picks)))

if len(all_picks) == 0:
    print("No valid picks found. Checked file:", DATA_FILE)
    print("Tip: Run 'python global_all_markets.py' first to get fresh data")
    exit(0)

fixture_map = {}
for p in all_picks:
    fx = p.get("fixture", p.get("f", "Unknown"))
    if fx not in fixture_map:
        fixture_map[fx] = []
    fixture_map[fx].append(p)

value_picks = []
fixture_count = {}

for fx, picks in fixture_map.items():
    picks_sorted = sorted(picks, key=lambda x: -float(x.get("ev_pct", x.get("ev", 0)) or 0))
    added = 0
    for p in picks_sorted:
        ev = float(p.get("ev_pct", p.get("ev", 0)) or 0)
        odds = float(p.get("odds", 0))
        if ev >= MIN_EV and MIN_ODDS <= odds <= MAX_ODDS and added < MAX_PER_FIXTURE:
            value_picks.append(p)
            added += 1
    if added > 0:
        fixture_count[fx] = added

value_picks.sort(key=lambda x: -float(x.get("ev_pct", x.get("ev", 0)) or 0))

for p in value_picks:
    ev = float(p.get("ev_pct", p.get("ev", 0)) or 0)
    odds = float(p.get("odds", 2.0))
    b = odds - 1
    p_win = 1 / odds * (1 + ev/100)
    q_lose = 1 - p_win
    if b > 0:
        kelly = ((b * p_win - q_lose) / b) * KELLY_FRAC
        kelly = max(0.002, min(kelly, 0.08))
    else:
        kelly = 0.01
    stake = min(BANKROLL * kelly, MAX_STAKE)
    p["kelly_pct"] = round(kelly * 100, 2)
    p["stake_gbp"] = round(max(stake, 2.00), 2)

print("QUALIFIED: {} value picks from {} fixtures".format(len(value_picks), len(fixture_count)))
if value_picks:
    min_ev = min(float(p.get("ev_pct",0)) for p in value_picks)
    max_ev = max(float(p.get("ev_pct",0)) for p in value_picks)
    print("EV Range: +{:.1f}% to +{:.1f}%".format(min_ev, max_ev))
print()

tickets = {"singles": [], "doubles": [], "trebles": []}

for i, p in enumerate(value_picks, 1):
    tickets["singles"].append({
        "id": "S{}".format(i),
        "fixture": p.get("fixture", p.get("f", "?")),
        "market": p.get("market", p.get("m", "?")),
        "selection": p.get("selection", p.get("s", "?")),
        "time": p.get("time", p.get("ko", "?")),
        "league": p.get("league", p.get("lg", "?")),
        "odds": p.get("odds", p.get("o", "?")),
        "ev_pct": p.get("ev_pct", p.get("ev", "?")),
        "stake_gbp": p.get("stake_gbp", "?"),
        "return_gbp": round(float(p.get("stake_gbp",0)) * float(p.get("odds",1)), 2)
    })

doubles_list = []
for pair in combinations(value_picks[:12], 2):
    fx1 = pair[0].get("fixture", pair[0].get("f", ""))
    fx2 = pair[1].get("fixture", pair[1].get("f", ""))
    if fx1 != fx2:
        ev1 = float(pair[0].get("ev_pct", 0))
        ev2 = float(pair[1].get("ev_pct", 0))
        avg_ev = (ev1 + ev2) / 2
        combined_odds = float(pair[0].get("odds", 1)) * float(pair[1].get("odds", 1))
        if 2.50 <= combined_odds <= 8.00:
            doubles_list.append({
                "picks": pair,
                "avg_ev": avg_ev,
                "combined_odds": combined_odds,
                "stake_gbp": 5.00,
                "return_gbp": round(5.00 * combined_odds, 2)
            })
doubles_list.sort(key=lambda x: -x["avg_ev"])
tickets["doubles"] = doubles_list[:10]

trebles_list = []
for trio in combinations(value_picks[:15], 3):
    fixtures = set(p.get("fixture", p.get("f", "")) for p in trio)
    if len(fixtures) == 3:
        avg_ev = sum(float(p.get("ev_pct", 0)) for p in trio) / 3
        combined_odds = 1.0
        for p in trio:
            combined_odds *= float(p.get("odds", 1))
        if 5.00 <= combined_odds <= 15.00:
            trebles_list.append({
                "picks": trio,
                "avg_ev": avg_ev,
                "combined_odds": combined_odds,
                "stake_gbp": 3.00,
                "return_gbp": round(3.00 * combined_odds, 2)
            })
trebles_list.sort(key=lambda x: -x["avg_ev"])
tickets["trebles"] = trebles_list[:5]

if tickets["singles"]:
    print("=" * 65)
    print("   SINGLES — EVERY +5%+ VALUE PICK")
    print("=" * 65)
    for s in tickets["singles"][:10]:
        print("   {} | {} | +{}% EV | @ {}".format(s["time"], s["league"], s["ev_pct"], s["odds"]))
        print("      {} -> {}: {}".format(s["fixture"], s["market"], s["selection"]))
        print("      Stake: GBP{} -> Return: GBP{}".format(s["stake_gbp"], s["return_gbp"]))
        print()
    if len(tickets["singles"]) > 10:
        print("   ... and {} more singles picks".format(len(tickets["singles"])-10))
else:
    print("No +5%+ EV picks today. Discipline is your edge!")

output = {
    "generated_utc": datetime.utcnow().isoformat(),
    "source_file": DATA_FILE,
    "summary": {
        "total_scanned": len(all_picks),
        "value_picks": len(value_picks),
        "singles": len(tickets["singles"]),
        "doubles": len(tickets["doubles"]),
        "trebles": len(tickets["trebles"])
    },
    "singles": tickets["singles"],
    "doubles": tickets["doubles"],
    "trebles": tickets["trebles"]
}

with open("daily_all_tickets.json", "w", encoding="utf-8") as f:
    json.dump(output, f, indent=2)

print("=" * 65)
print("   SAVED: daily_all_tickets.json")
print("   Picks found: {}".format(len(value_picks)))
print("=" * 65)
