from pathlib import Path

# 1. Add pred_outcome helper to part1_backend.py if not already present
p1 = Path("part1_backend.py")
s1 = p1.read_text(encoding="utf-8")

helper_fn = """
def attach_predicted_outcome(row: dict) -> dict:
    if not isinstance(row, dict):
        return row
    raw_p = row.get("prob_pct", row.get("model_prob", row.get("prob", 0.0)))
    try:
        p = float(raw_p)
        if p <= 1.0:
            p = p * 100.0
    except Exception:
        p = 0.0
    row["prob_pct"] = round(p, 1)
    row["pred_outcome"] = "WIN" if p >= 50.0 else "LOSS"
    return row
"""

if "def attach_predicted_outcome" not in s1:
    s1 = s1 + "\n" + helper_fn
    p1.write_text(s1, encoding="utf-8")
    print("PART1_HELPER_ADDED")

# 2. Wire Pred Out into main prediction rows & tables in part2_ui.py
p2 = Path("part2_ui.py")
s2 = p2.read_text(encoding="utf-8")

if "attach_predicted_outcome" not in s2:
    s2 = (
        "try:\n"
        "    from part1_backend import attach_predicted_outcome\n"
        "except Exception:\n"
        "    def attach_predicted_outcome(row):\n"
        "        p = float(row.get('prob_pct', 0.0) or 0.0)\n"
        "        row['pred_outcome'] = 'WIN' if p >= 50.0 else 'LOSS'\n"
        "        return row\n\n"
        + s2
    )

# Add Pred Out column header in main/lower-league prediction tables if Prob header exists
if "<th>Prob</th><th>Pred Out</th>" not in s2 and "<th>Prob</th>" in s2:
    s2 = s2.replace("<th>Prob</th>", "<th>Prob</th><th>Pred Out</th>")

# Ensure row dicts in main predictions carry pred_outcome
if '"pred_outcome"' not in s2 and "prob_pct" in s2:
    s2 = s2.replace(
        "'prob_pct'",
        "'pred_outcome': ('WIN' if float(x.get('prob_pct', 0) or 0) >= 50 else 'LOSS'), 'prob_pct'"
    )

p2.write_text(s2, encoding="utf-8")
print("PART2_MAIN_PREDS_UPDATED")
