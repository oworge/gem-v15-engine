p = open("v154_engine.py", encoding="utf-8").read()
p = p.replace('[0].get("moneyline")', '[0] or {}).get("moneyline"')
p = p.replace('((comp.get("odds") or [{}])', '(((comp.get("odds") or [{}])')
open("v154_engine.py", "w", encoding="utf-8").write(p)
import v154_engine
r = v154_engine.generate_v154_daily_slate(".")
print("LOCAL_V20_OK:", r["engine"], len(r["picks"]), [(x["market"], x["selection"]) for x in r["picks"][:7]])