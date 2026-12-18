import re

with open("app.py", "r", encoding="utf-8") as f:
    lines = f.readlines()

print("--- BEFORE FIX (lines 298-322) ---")
for idx in range(max(0, 297), min(len(lines), 322)):
    print(f"{idx+1}: {lines[idx]}", end="")

fixed = []
i = 0
while i < len(lines):
    line = lines[i]
    # Check if this line starts a try: block
    if line.strip() == "try:":
        try_indent = len(line) - len(line.lstrip(" "))
        block = [line]
        j = i + 1
        has_handler = False
        while j < len(lines):
            nxt = lines[j]
            if not nxt.strip():
                block.append(nxt)
                j += 1
                continue
            nxt_indent = len(nxt) - len(nxt.lstrip(" "))
            if nxt_indent < try_indent:
                break
            if nxt_indent == try_indent:
                if nxt.lstrip().startswith(("except", "finally")):
                    has_handler = True
                    block.append(nxt)
                    j += 1
                    break
                else:
                    # Reached same indentation without except/finally -> orphaned try!
                    break
            block.append(nxt)
            j += 1

        if not has_handler:
            # Ensure try body isn't empty
            body_lines = [b for b in block[1:] if b.strip()]
            if not body_lines:
                block.append(" " * (try_indent + 4) + "pass\n")
            block.append(" " * try_indent + "except Exception:\n")
            block.append(" " * (try_indent + 4) + "pass\n")
        fixed.extend(block)
        i = j
    else:
        fixed.append(line)
        i += 1

s = "".join(fixed)

# Also ensure no AH market can ever be returned by any route or JSON endpoint
if "GEM_AFTER_REQUEST_FILTER" not in s:
    after_req = '''
@app.after_request
def gem_strip_ah_and_dedupe(response):
    # GEM_AFTER_REQUEST_FILTER
    try:
        if response.is_json:
            data = response.get_json(silent=True)
            if isinstance(data, dict) and isinstance(data.get("picks"), list):
                data["picks"] = [p for p in data["picks"] if "AH" not in str(p.get("market", ""))]
                response.set_data(json.dumps(data))
    except Exception:
        pass
    return response
'''
    s = re.sub(r'(if __name__\s*==\s*["\']__main__["\']:)', after_req + r'\n\1', s, count=1)

with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)

print("\n[OK] Repaired orphaned try/except blocks in app.py")
