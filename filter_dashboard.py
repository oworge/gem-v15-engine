import json
from datetime import datetime

MIN_EV_DISPLAY = 5.0
INPUT_FILE = "dashboard-data.json"   # Your dashboard reads THIS one
OUTPUT_FILE = "dashboard_picks.json" # Clean filtered version

print("=" * 60)
print("   FILTERING DASHBOARD — Showing +{}%+ EV ONLY".format(MIN_EV_DISPLAY))
print("=" * 60)

with open(INPUT_FILE, "r", encoding="utf-8") as f:
    content = f.read()

# Parse the raw text output since it's not JSON format
lines = [ln.strip() for ln in content.split("\n") if ln.strip() and "|" in ln and "GMT" in ln]

filtered = []
for ln in lines:
    if "+APPROVED" in ln or "APPROVED" in ln:
        parts = [p.strip() for p in ln.split("|")]
        ev_text = None
        for p in parts:
            if "+" in p and "%" in p and "APPROVED" in p:
                try:
                    ev_text = p.split("+")[1].split("%")[0].strip()
                    ev_value = float(ev_text)
                    if ev_value >= MIN_EV_DISPLAY:
                        filtered.append({"line": ln, "ev_pct": ev_value})
                except:
                    pass

filtered.sort(key=lambda x: -x["ev_pct"])

print("Total listed: {}".format(len(lines)))
print("Qualified (+{}%+): {}".format(MIN_EV_DISPLAY, len(filtered)))
print()
print("=" * 60)
print("   🟢 YOUR VALUE PICKS — +{}%+ EV ONLY".format(MIN_EV_DISPLAY))
print("=" * 60)
for p in filtered:
    print("   {}".format(p["line"]))

output = {
    "generated_utc": datetime.utcnow().isoformat(),
    "min_ev_filter": MIN_EV_DISPLAY,
    "total_scanned": len(lines),
    "value_count": len(filtered),
    "value_picks": filtered
}

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(output, f, indent=2)

print()
print("Saved to: {}".format(OUTPUT_FILE))
