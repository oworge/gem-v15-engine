import ast, re
with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

# Tighten PASS verdict: require odds >= 1.24, V200 allowed markets, and non-cup competition
old_ret = '    return {\n        "fixture": fx,'
strict_guard = '''    if odds < 1.24 or "under" in mkt or any(c in lg.lower() for c in ("cup", "copa", "coppa", "beker", "pokal", "trophy")):
        if odds < 1.24: flags.append(f"Below 1.24 Odds Floor ({odds})")
        if "under" in mkt: flags.append("Non-V200 Under Market")
        if any(c in lg.lower() for c in ("cup", "copa", "coppa", "beker", "pokal", "trophy")): flags.append("Domestic Cup Rotation Risk")
        if verdict == "PASS": verdict = "WARN"

    return {
        "fixture": fx,'''

assert old_ret in s, "Return block not found"
s = s.replace(old_ret, strict_guard, 1)

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Locked strict V200 rules (Odds >= 1.24, No Cups, No Unders) into PASS")
