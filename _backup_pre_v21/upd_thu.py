t = open("v154_engine.py", encoding="utf-8").read()
if "uefa.europa.conf" not in t:
    t = t.replace('("uefa.europa","UEFA Europa League",2.85),', '("uefa.europa","UEFA Europa League",2.85),("uefa.europa.conf","UEFA Conference League",2.75),("eng.3","EFL League One",2.65),')
    open("v154_engine.py", "w", encoding="utf-8").write(t)
import app
r = app.app.test_client().post("/cron/midnight-refresh?key=gem-v15-midnight")
print("LOCAL_STATUS:", r.status_code, r.get_json())
assert r.status_code == 200