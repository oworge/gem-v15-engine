from pathlib import Path

p2 = Path("part2_ui.py")
lines = p2.read_text(encoding="utf-8").splitlines()

fixed_lines = []
for line in lines:
    if "'pred_outcome':" in line and "row.get(" in line:
        fixed_lines.append("        p = float(row.get('prob_pct', 0.0) or 0.0)")
    else:
        fixed_lines.append(line)

p2.write_text("\n".join(fixed_lines) + "\n", encoding="utf-8")
print("PART2_SYNTAX_FIXED")
