import ast, re

# 1. Make sure /pro has the exact same 8-tab header in app.py
with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

old_pro_nav = (
    '<div class="nav">'
    '<a href="/pro" class="active">Today&#39;s picks</a>'
    '<a href="/">Classic Board</a>'
    '<a href="/pro#accas">Accumulator</a>'
    '<a href="/api/tab-counts" target="_blank">Tab Counts</a>'
)
new_pro_nav = (
    '<div class="nav">'
    '<a href="/matches">Matches</a>'
    '<a href="/pro" class="active">Today&#39;s picks</a>'
    '<a href="/likely">Likely</a>'
    '<a href="/pro#ai">AI predictions</a>'
    '<a href="/pro#value">Value</a>'
    '<a href="/pro#arbs">Arbs</a>'
    '<a href="/pro#accas">Accumulator</a>'
    '<a href="/pro#bets">Bets</a>'
)
if old_pro_nav in s:
    s = s.replace(old_pro_nav, new_pro_nav, 1)
    print("[OK] /pro header updated to all 8 tabs")
else:
    print("[INFO] /pro nav already updated or custom")

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] app.py syntax-verified")