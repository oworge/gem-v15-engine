import os
t = open("v154_engine.py", encoding="utf-8").read()

# 1. Block sub-1.28 synthetic filler odds on O/U 1.5 & 1H Goals
t = t.replace('if pr["p_over15"] >= 0.76:', 'if 0.70 <= pr["p_over15"] <= 0.78:')
t = t.replace('if pr["p_1h_o05"] >= 0.72:', 'if 0.68 <= pr["p_1h_o05"] <= 0.78:')

# 2. Enforce minimum odds >= 1.50 (1/2 fractional) and max <= 3.40 on Perfect Value (must_bet)
old_mb = '"must_bet": ("[Model-Only]" not in rsn) and ("Drift" not in rsn) and (evp >= 3.0) and (lnd >= 55),'
new_mb = '"must_bet": (1.50 <= do <= 3.40) and ("[Model-Only]" not in rsn) and ("Drift" not in rsn) and (evp >= 3.0) and (lnd >= 55),'
if old_mb in t:
    t = t.replace(old_mb, new_mb)

open("v154_engine.py", "w", encoding="utf-8").write(t)

# 3. Also enforce odds >= 1.50 in app.py fallback for must_bet_picks
a = open("app.py", encoding="utf-8").read()
a = a.replace(
    '[p for p in data.get("picks", []) if "Drift" not in p.get("reason", "")][:8]',
    '[p for p in data.get("picks", []) if 1.50 <= float(p.get("odds", 0)) <= 3.40 and "Drift" not in p.get("reason", "")][:8]'
)
open("app.py", "w", encoding="utf-8").write(a)

from v154_engine import generate_v154_daily_slate
pay = generate_v154_daily_slate(os.getcwd())
pv = [p for p in pay["picks"] if p.get("must_bet")] or [p for p in pay["picks"] if 1.50 <= p["odds"] <= 3.40][:8]
print("PERFECT_VALUE_SLIP_COUNT:", len(pv))
for p in pv:
    print(f" - {p['match']} | {p['market']}: {p['selection']} @ {p['odds']} | EV +{p['ev_pct']}%")
