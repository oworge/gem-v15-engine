from pathlib import Path

p = Path("part2_ui.py")
lines = p.read_text(encoding="utf-8").splitlines()
out = []
for i, ln in enumerate(lines):
    out.append(ln)
    if ln.strip().startswith("def build_views(") and (i + 1 >= len(lines) or not lines[i + 1].startswith("    ")):
        out.append("    pass")

p.write_text("\n".join(out) + "\n", encoding="utf-8")
