import ast, os, re

target_file = "v154_engine.py" if os.path.exists("v154_engine.py") else "sharp_lambda_solver.py"
with open(target_file, "r", encoding="utf-8") as f:
    src = f.read()

src = re.sub(r'\n?# === GEM INSTITUTIONAL REGIME START ===.*?# === GEM INSTITUTIONAL REGIME END ===\n?', '', src, flags=re.S)

regime_block = r'''
# === GEM INSTITUTIONAL REGIME START ===
import math as _gem_math

def gem_cup_rotation_regime(lam_h: float, lam_a: float, league: str = "", elo_h: float = 1550.0, elo_a: float = 1550.0):
    """Apply domestic cup rotation & asymmetric motivation damping when heavy favorites rotate starters."""
    lg = (league or "").lower()
    is_cup = any(w in lg for w in ("cup", "copa", "coppa", "pokal", "coupe", "trophy", "shield"))
    if not is_cup:
        return round(lam_h, 4), round(lam_a, 4)
    elo_gap = abs(float(elo_h) - float(elo_a))
    # Heavy top-flight favorites (>180 Elo gap) typically rotate 5-8 starters in early cup rounds
    if elo_gap >= 180.0:
        if elo_h > elo_a:
            lam_h *= 0.88
            lam_a *= 1.05
        else:
            lam_a *= 0.88
            lam_h *= 1.05
    else:
        lam_h *= 0.94
        lam_a *= 0.94
    return round(max(0.20, lam_h), 4), round(max(0.20, lam_a), 4)

def gem_bayesian_shrinkage(p_model: float, p_sharp: float, sample_n: int = 16, prior_k: int = 10) -> float:
    """Precision-weighted Bayesian shrinkage blending model edge with sharp closing prior."""
    if p_sharp is None or p_sharp <= 0.0 or p_sharp >= 1.0:
        return round(float(p_model), 4)
    w = max(0.25, min(0.85, float(sample_n) / float(sample_n + prior_k)))
    blended = (1.0 - w) * float(p_sharp) + w * float(p_model)
    return round(max(0.01, min(0.99, blended)), 4)
# === GEM INSTITUTIONAL REGIME END ===
'''

new_src = src + "\n" + regime_block
ast.parse(new_src)
with open(target_file, "w", encoding="utf-8") as f:
    f.write(new_src)

print(f"[OK] Added cup rotation regime & Bayesian shrinkage helpers to {target_file}")