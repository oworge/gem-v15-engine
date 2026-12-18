import ast, re
with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

# Replace multi-line WARN downgrades on League Concentration & Cold-Start Elo
s = re.sub(
    r'(flags\.append\(f"(?:League Concentration|Cold-Start Elo)[^"]*"\)\s*\n\s*)if verdict == "PASS":\s*\n\s*verdict = "WARN"',
    r'\1pass',
    s
)

# Relax Over 1.5 damped probability floor from 83/85 to 78.0 so regular-season +EV clears PASS
s = re.sub(r'(damped_prob\s*<\s*)8[0-9.]*', r'\g<1>78.0', s)

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Patched multi-line WARN blocks cleanly")
