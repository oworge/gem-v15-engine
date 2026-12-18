
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ACCURACY IMPROVEMENT: Probability Calibration
# Fix overconfidence — model probabilities match real historical frequency
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
import numpy as np
try:
    from sklearn.isotonic import IsotonicRegression
except ImportError:
    class IsotonicRegression:
        """Pure-Python Pool Adjacent Violators Algorithm (PAVA) isotonic regression."""
        def __init__(self, y_min=0.0, y_max=1.0, increasing=True, out_of_bounds="clip"):
            self.y_min = y_min
            self.y_max = y_max
            self.increasing = increasing
            self.out_of_bounds = out_of_bounds
            self.X_thresholds_ = []
            self.y_thresholds_ = []

        def fit(self, X, y):
            pairs = sorted(zip([float(x) for x in X], [float(v) for v in y]), key=lambda t: t[0])
            if not pairs:
                return self
            blocks = [[p[0], p[0], p[1], 1.0] for p in pairs]  # [x_min, x_max, mean_y, weight]
            i = 0
            while i < len(blocks) - 1:
                cond = blocks[i][2] > blocks[i + 1][2] if self.increasing else blocks[i][2] < blocks[i + 1][2]
                if cond:
                    w = blocks[i][3] + blocks[i + 1][3]
                    mean_y = (blocks[i][2] * blocks[i][3] + blocks[i + 1][2] * blocks[i + 1][3]) / w
                    blocks[i] = [blocks[i][0], blocks[i + 1][1], mean_y, w]
                    blocks.pop(i + 1)
                    if i > 0:
                        i -= 1
                else:
                    i += 1
            self.X_thresholds_ = [(b[0] + b[1]) / 2.0 for b in blocks]
            self.y_thresholds_ = [
                min(self.y_max if self.y_max is not None else 1.0,
                    max(self.y_min if self.y_min is not None else 0.0, b[2]))
                for b in blocks
            ]
            return self

        def predict(self, X):
            if not self.X_thresholds_:
                return [float(x) for x in X]
            out = []
            xs, ys = self.X_thresholds_, self.y_thresholds_
            for x in X:
                x = float(x)
                if x <= xs[0]:
                    out.append(ys[0])
                elif x >= xs[-1]:
                    out.append(ys[-1])
                else:
                    for j in range(len(xs) - 1):
                        if xs[j] <= x <= xs[j + 1]:
                            t = (x - xs[j]) / max(1e-9, xs[j + 1] - xs[j])
                            out.append(ys[j] + t * (ys[j + 1] - ys[j]))
                            break
            return out

        def fit_transform(self, X, y):
            return self.fit(X, y).predict(X)

import pickle
import os

CALIBRATOR_FILE = "calibrator_model.pkl"

def calibrate_probability(raw_prob: float, calibrator=None) -> float:
    """
    Map raw model probability to real-world frequency.
    Example: model says 75% → actually happens 65% of the time → returns 0.65
    """
    if calibrator is None:
        if os.path.exists(CALIBRATOR_FILE):
            with open(CALIBRATOR_FILE, "rb") as f:
                calibrator = pickle.load(f)
        else:
            return max(0.01, min(0.99, raw_prob))
    
    calibrated = calibrator.transform(np.array([[raw_prob]]))[0]
    return float(max(0.01, min(0.99, calibrated)))

def fit_calibrator(historical_model_probs, actual_outcomes):
    """
    Train calibrator on settled historical data.
    probs: list of model probabilities (0-1)
    actuals: list of 0 or 1 (did outcome happen?)
    """
    ir = IsotonicRegression(out_of_bounds="clip")
    ir.fit(np.array(historical_model_probs), np.array(actual_outcomes))
    
    with open(CALIBRATOR_FILE, "wb") as f:
        pickle.dump(ir, f)
    
    return ir
