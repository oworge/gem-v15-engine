import ast
import pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8")

lines = src.splitlines()
if not any(ln.strip() == "import math" for ln in lines):
    insert_at = 0
    for idx, ln in enumerate(lines):
        s = ln.strip()
        if s.startswith("import ") or s.startswith("from "):
            insert_at = idx + 1
    lines.insert(insert_at, "import math")
    src = "\n".join(lines) + "\n"

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("MATH_IMPORT_ADDED")
