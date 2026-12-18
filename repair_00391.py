import re

with open("app.py", "r", encoding="utf-8") as f:
    lines = f.readlines()

# Fix any empty block where a line ending with ":" is followed by same-or-less indentation
fixed = []
for i, line in enumerate(lines):
    fixed.append(line)
    stripped = line.strip()
    if stripped.endswith(":") and not stripped.startswith("#"):
        cur_indent = len(line) - len(line.lstrip(" "))
        # Find next non-blank, non-comment line
        j = i + 1
        while j < len(lines) and (not lines[j].strip() or lines[j].lstrip().startswith("#")):
            j += 1
        if j >= len(lines) or (len(lines[j]) - len(lines[j].lstrip(" "))) <= cur_indent:
            fixed.append(" " * (cur_indent + 4) + "pass\n")

s = "".join(fixed)

# Ensure c.commit() replacement didn't break indentation
s = re.sub(r'^([ \t]*)c\.execute\("DELETE FROM live_picks WHERE market LIKE \'%AH%\'"\)\n[ \t]*c\.commit\(\)',
           r'\1c.execute("DELETE FROM live_picks WHERE market LIKE \'%AH%\'")\n\1c.commit()', s, flags=re.M)

with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
