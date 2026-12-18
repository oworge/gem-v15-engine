import json
from datetime import datetime

MIN_EV = 5.0
MIN_ODDS = 1.50
MAX_ODDS = 4.50
DATA_FILE = "dashboard_global.json"
OUTPUT_FILE = "dashboard_picks.json"  # Dashboard reads THIS file

print("=" * 60)
print("   UPDATING DASHBOARD — +{}%+ EV FILTER".format(MIN_EV))
print("=" * 60)

# Load fresh data
with open(DATA_FILE, "r", encoding="utf-8") as f:
    raw = json.load(f)

all_picks = raw.get("picks", raw) if isinstance(raw, dict) else raw
if not isinstance(all_picks, list):
    all_picks = [all_picks]

all_picks = [p for p in all_picks if isinstance(p, dict)]
print("Total loaded: {}".format(len(all_picks)))

# Filter for value picks
value_picks = []
for p in all_picks:
    ev = float(p.get("ev_pct", p.get("ev", 0)) or 0)
    odds = float(p.get("odds", 0))
    if ev >= MIN_EV and MIN_ODDS <= odds <= MAX_ODDS:
        value_picks.append(p)

value_picks.sort(key=lambda x: -float(x.get("ev_pct", x.get("ev", 0)) or 0))

print("Value picks (+{}%+): {}".format(MIN_EV, len(value_picks)))

# Write in format your dashboard expects
output = {
    "generated_utc": datetime.utcnow().isoformat(),
    "min_ev_threshold": MIN_EV,
    "total_scanned": len(all_picks),
    "value_count": len(value_picks),
    "data": value_picks
}

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(output, f, indent=2)

print("Saved to: {}".format(OUTPUT_FILE))
print("Refresh your dashboard page now!")
