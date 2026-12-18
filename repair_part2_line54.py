from pathlib import Path

p = Path("part2_ui.py")
lines = p.read_text(encoding="utf-8").splitlines(keepends=True)

# Remove lines belonging to the broken injected JS snippet (including around line 54)
bad_tokens = (
    "LOWER_TERMS",
    "isLowerLeague",
    "origFetch",
    "/api/value-slip",
    "#tab-lower",
    "No lower-league +EV selections",
    "Lower League Priority (+EV)",
)

out = []
in_js = False
for ln in lines:
    st = ln.strip()
    if "<script>" in st and ("LOWER_TERMS" in "".join(lines[max(0, lines.index(ln)):min(len(lines), lines.index(ln)+25)])):
        in_js = True
        continue
    if in_js:
        if "</script>" in st:
            in_js = False
        continue
    if any(tok in ln for tok in bad_tokens):
        continue
    out.append(ln)

p.write_text("".join(out), encoding="utf-8")
print("CLEANED_PART2_UI")
