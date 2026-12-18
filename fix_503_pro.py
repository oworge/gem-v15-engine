import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

# Count how many times @app.route("/pro") appears
matches = list(re.finditer(r'@app\.route\("/pro"\)', s))
print(f"Found {len(matches)} /pro route(s) in app.py")

if len(matches) > 1:
    # Remove the FIRST un-marked duplicate block injected earlier
    s = re.sub(r'@app\.route\("/pro"\)\s*def _gem_pro_card_view\(\):[\s\S]*?(?=\n#===|\n@app\.route|\nif __name__|\Z)', '', s, count=len(matches)-1)

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Deduplicated & syntax-verified app.py")