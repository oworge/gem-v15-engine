import ast
s = open("app.py", "r", encoding="utf-8").read()

# 1. Remove synchronous seed() from gem_feed() and daily_slips()
s = s.replace(
    "c.commit(); c.close(); seed(); c = sqlite3.connect(DB, timeout=15.0); c.row_factory = sqlite3.Row",
    "c.commit()"
)
s = s.replace("seed(); c = sqlite3.connect", "c = sqlite3.connect")

# 2. Ensure ESPN date slice is [:16] instead of [:2]
s = s.replace('ev.get("date", "")[:2].replace("T", " ")', 'ev.get("date", "")[:16].replace("T", " ")')

# 3. Clean up any leftover mojibake warning glyph
s = s.replace("\u26a0\ufe0f Conf. Lg. Slate", "&#9888; Conf. Lg. Slate").replace("\u00e2\u0161 \u00ef\u00b8\u008f Conf. Lg. Slate", "&#9888; Conf. Lg. Slate")

ast.parse(s)
open("app.py", "w", encoding="utf-8").write(s)
print("[OK] seed() decoupled from /api/gem-feed & syntax-verified")