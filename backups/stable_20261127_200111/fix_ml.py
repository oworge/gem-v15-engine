lines = open("v154_engine.py", encoding="utf-8").readlines()
for i, ln in enumerate(lines):
    if 'get("moneyline")' in ln:
        indent = ln[:len(ln) - len(ln.lstrip())]
        lines[i] = indent + '_o0 = (comp.get("odds") or [{}])[0] or {}\n' + indent + 'ml = (_o0.get("moneyline") or {}) if isinstance(_o0, dict) else {}\n'
open("v154_engine.py", "w", encoding="utf-8").writelines(lines)

import app
c = app.app.test_client()
r = c.post("/cron/midnight-refresh?key=gem-v15-midnight")
print("LOCAL_TEST_STATUS:", r.status_code)
assert r.status_code == 200, r.get_data(as_text=True)