import ast, pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8-sig")

imp = "import json, os, tempfile, urllib.parse, urllib.request\n"
if "import json" not in src:
    src = imp + src

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("IMPORTS_FIXED_OK")
