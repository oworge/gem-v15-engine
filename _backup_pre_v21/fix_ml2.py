lines = open("v154_engine.py", encoding="utf-8").readlines()
for i, ln in enumerate(lines):
    if "moneyline" in ln:
        ind = ln[:len(ln) - len(ln.lstrip())]
        lines[i] = ind + '_o0 = (comp.get("odds") or [{}])[0] or {}\n' + ind + 'ml = (_o0.get("moneyline") or {}) if isinstance(_o0, dict) else {}\n'
open("v154_engine.py", "w", encoding="utf-8").writelines(lines)

import app
r = app.app.test_client().post("/cron/midnight-refresh?key=gem-v15-midnight")
print("LOCAL_TEST_STATUS:", r.status_code, r.get_json())
assert r.status_code == 200