import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

# Find any @app.after_request block that injects the Auditor UI and neutralize it
pattern = r'(@app\.after_request\s+def\s+([a-zA-Z0-9_]+)\s*\([^)]*\):)([\s\S]*?)(?=\n@app\.|\ndef [a-zA-Z_]|\nif __name__|\Z)'
found = 0
def _disable_auditor(m):
    global found
    header, fname, body = m.group(1), m.group(2), m.group(3)
    if any(k in body for k in ("picks audited", "GEM LIVE TAB AUDITOR", "Filter Status:", "Engine Audit Notes")):
        found += 1
        print(f"[FOUND] Disabling Auditor hook: {fname}")
        return f"{header}\n    return resp\n"
    return m.group(0)

s = re.sub(pattern, _disable_auditor, s)

if found == 0:
    print("[INFO] No Auditor text matched inside @app.after_request — checking raw line 1502 area.")
else:
    ast.parse(s)
    with open("app.py", "w", encoding="utf-8") as f:
        f.write(s)
    print(f"[OK] Permanently disabled {found} Auditor hook(s) & syntax-verified app.py!")