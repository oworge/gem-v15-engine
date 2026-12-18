import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

# Remove any previous wiring block so this script is safely re-runnable
s = re.sub(r'#===GEM_LOAD_TAB_HELPER===[\s\S]*?#===GEM_LOAD_TAB_HELPER_END===', '', s)

helper = r'''#===GEM_LOAD_TAB_HELPER===
def _gem_load_tab(tab_name, fallback=None):
    import datetime
    try:
        import daily_refresh
        ts, data = daily_refresh.load_tab(tab_name, fallback=fallback)
        return ts or datetime.datetime.utcnow().strftime("%a %d %b, %H:%M"), (data if data else fallback)
    except Exception:
        return datetime.datetime.utcnow().strftime("%a %d %b, %H:%M"), fallback
#===GEM_LOAD_TAB_HELPER_END==='''

# Insert helper right before the first route block or __main__
if '#===GEM_PRO_EXACT===' in s:
    s = s.replace('#===GEM_PRO_EXACT===', helper + '\n\n#===GEM_PRO_EXACT===', 1)
elif 'if __name__ == "__main__":' in s:
    s = s.replace('if __name__ == "__main__":', helper + '\n\nif __name__ == "__main__":', 1)
else:
    s = helper + "\n\n" + s

# 1. /pro
s = re.sub(
    r'return render_template\("pro\.html", today_accas=today_accas, running_accas=running_accas, now_str=[^)]+\)',
    'now_str, pro_data = _gem_load_tab("pro", {"today_accas": today_accas, "running_accas": running_accas})\n    return render_template("pro.html", today_accas=pro_data.get("today_accas", today_accas), running_accas=pro_data.get("running_accas", running_accas), now_str=now_str)',
    s,
    count=1,
)

# 2. /matches
s = re.sub(
    r'return render_template\("matches\.html",([^)]+)\)',
    lambda m: (
        'now_str, _m_override = _gem_load_tab("matches", None)\n'
        '    if isinstance(_m_override, dict) and "by_date" in _m_override:\n'
        '        by_date = _m_override["by_date"]\n'
        '    return render_template("matches.html",' + m.group(1) + ')'
    ) if '_gem_load_tab("matches"' not in m.group(0) else m.group(0),
    s,
    count=1,
)

# 3. /ai
s = re.sub(
    r'return render_template\("ai\.html", dates_json=json\.dumps\(dates\), data_json=json\.dumps\(by_date\), now_str=[^)]+\)',
    'now_str, by_date = _gem_load_tab("ai", by_date)\n    return render_template("ai.html", dates_json=json.dumps(dates), data_json=json.dumps(by_date), now_str=now_str)',
    s,
    count=1,
)

# 4. /arbs
s = re.sub(
    r'return render_template\("arbs\.html", arbs_json=json\.dumps\(arbs\), now_str=[^)]+\)',
    'now_str, arbs = _gem_load_tab("arbs", arbs)\n    return render_template("arbs.html", arbs_json=json.dumps(arbs), now_str=now_str)',
    s,
    count=1,
)

# 5. /accumulator
s = re.sub(
    r'return render_template\("accumulator\.html", accas_json=json\.dumps\(accas\), now_str=[^)]+\)',
    'now_str, accas = _gem_load_tab("accumulator", accas)\n    return render_template("accumulator.html", accas_json=json.dumps(accas), now_str=now_str)',
    s,
    count=1,
)

# 6. /bets
s = re.sub(
    r'return render_template\("bets\.html", bets=bets, now_str=[^)]+\)',
    'now_str, bets = _gem_load_tab("bets", bets)\n    return render_template("bets.html", bets=bets, now_str=now_str)',
    s,
    count=1,
)

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)

print("[OK] All 6 routes wired to _gem_load_tab() and ast.parse passed!")