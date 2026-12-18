from pathlib import Path

p2 = Path("part2_ui.py")
lines = p2.read_text(encoding="utf-8").splitlines()
print(f"TOTAL_LINES: {len(lines)}")
for i, ln in enumerate(lines, 1):
    if i <= 55 or i >= len(lines) - 25:
        print(f"{i:03d}: {ln}")
