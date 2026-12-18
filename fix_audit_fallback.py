import ast
import pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8")

if "_GEM_SETTLED_AUDIT =" not in src:
    src = "_GEM_SETTLED_AUDIT = []\n" + src

src = src.replace(
    "settled_list = list(persisted.get(\"settled_audit\") or [])",
    "settled_list = list(persisted.get(\"settled_audit\") or _GEM_SETTLED_AUDIT or [])",
)
src = src.replace(
    "persisted[\"settled_audit\"] = settled_list",
    "_GEM_SETTLED_AUDIT[:] = settled_list\n        persisted[\"settled_audit\"] = settled_list",
)
src = src.replace(
    "settled = list(persisted.get(\"settled_audit\") or [])",
    "settled = list(persisted.get(\"settled_audit\") or _GEM_SETTLED_AUDIT or [])",
)

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("AUDIT_FALLBACK_WIRED")
