from pathlib import Path
import re

p2 = Path("part2_ui.py")
src = p2.read_text(encoding="utf-8")

print("API_ROUTES_IN_UI:", sorted(set(re.findall(r'/api/[a-zA-Z0-9_/-]+', src))))
for i, ln in enumerate(src.splitlines(), 1):
    if any(k in ln.lower() for k in ("tab", "slate", "fetch(", "switchtab", "opentab", "settab", "lower")):
        print(f"L{i}: {ln.strip()[:120]}")
