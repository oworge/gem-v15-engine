import ast, pathlib, re

p = pathlib.Path("app.py")
src = p.read_text(encoding="utf-8-sig")

# Collapse duplicate "from flask import jsonify" lines
lines = src.splitlines()
seen_jsonify = False
cleaned_lines = []
for ln in lines:
    if ln.strip() == "from flask import jsonify":
        if seen_jsonify:
            continue
        seen_jsonify = True
    cleaned_lines.append(ln)
src = "\n".join(cleaned_lines)

# Keep only the first occurrence of the safe probability clamping block
clamp_block = '''# SAFE PROBABILITY CLAMPING — Prevents log(0) and math domain errors
PROB_CLAMP_EPS = 1e-6

def safe_p(p: float) -> float:
    """Clamp probability to safe range before log/division operations."""
    return max(PROB_CLAMP_EPS, min(1.0 - PROB_CLAMP_EPS, float(p)))

def _final_market_clamp(market: str, p: float) -> float:
    """Prevent mathematically valid but absurd probabilities."""
    sane_ranges = {
        "1x2": (0.10, 0.80),
        "over_under": (0.15, 0.85),
        "double_chance": (0.20, 0.90)
    }
    lo, hi = sane_ranges.get(market, (0.05, 0.95))
    return max(lo, min(hi, p))
'''

dup_pattern = re.compile(
    r"(?:^[^\n]*SAFE PROBABILITY CLAMPING[^\n]*\n)?\s*PROB_CLAMP_EPS\s*=\s*1e-6\s*\ndef safe_p\(p: float\) -> float:.*?def _final_market_clamp\(market: str, p: float\) -> float:.*?(?=\n(?:\S|\Z))",
    re.M | re.S,
)
matches = list(dup_pattern.finditer(src))
if len(matches) > 1:
    first_end = matches[0].end()
    head = src[:first_end]
    tail = src[first_end:]
    tail = dup_pattern.sub("", tail)
    src = head + tail

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("APP_DEDUP_OK | clamp_occurrences_after:", len(re.findall(r"def safe_p\(", src)))
