import json
from datetime import datetime

def calibration_check():
    """Check if predicted probabilities match actual results"""
    try:
        with open("historical_results.json", "r") as f:
            history = json.load(f)
    except:
        print("⚠️ No history file yet — it builds over time")
        return
    
    bins = {}
    for pick in history:
        p_bin = f"{int(pick['model_prob']//10)*10}%"
        if p_bin not in bins:
            bins[p_bin] = {"total":0, "correct":0}
        bins[p_bin]["total"] += 1
        if pick.get("won"): bins[p_bin]["correct"] += 1
    
    print("📊 CALIBRATION CHECK — Predicted vs Actual")
    for b in sorted(bins.keys()):
        actual = bins[b]["correct"] / bins[b]["total"] * 100
        print(f"  {b}  →  Actual: {actual:.0f}%  ({bins[b]['correct']}/{bins[b]['total']})")

calibration_check()
