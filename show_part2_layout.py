from pathlib import Path

p2 = Path("part2_ui.py")
lines = p2.read_text(encoding="utf-8").splitlines()
for i, ln in enumerate(lines, 1):
    if i <= 75:
        print(f"{i:02d}: {ln}")
