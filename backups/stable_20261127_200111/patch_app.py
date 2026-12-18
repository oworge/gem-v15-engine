import glob
a = open("app.py", encoding="utf-8").read()
old = '"dashboard_tabs_2026_11_25.json"'
new = 'f"dashboard_tabs_{__import__(\'datetime\').datetime.now().strftime(\'%Y_%m_%d\')}.json"'
if old in a:
    open("app.py", "w", encoding="utf-8").write(a.replace(old, new))
print("APP_LINE_5548:", open("app.py", encoding="utf-8").readlines()[5547].strip())
print("---V154_ENGINE---")
print(open("v154_engine.py", encoding="utf-8").read())
