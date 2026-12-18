import ast, pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8-sig")

src = src.replace("def _save_persisted_slate(payload):\n", "def _save_persisted_slate(payload):\n    import json, os, tempfile, urllib.parse, urllib.request\n", 1)
src = src.replace("def _load_persisted_slate():\n", "def _load_persisted_slate():\n    import json, os, tempfile, urllib.parse, urllib.request\n", 1)

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("LOCAL_IMPORTS_OK")
