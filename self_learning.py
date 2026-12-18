import os, glob, json
from datetime import datetime, timezone

STATE_FILE = "learned_state.json"

DEFAULT_STATE = {
    "version": "v218-self-learn",
    "last_evolved": None,
    "samples_processed": 0,
    "league_weights": {},
    "league_rho": {},
    "beta_cal": {"a": 1.04, "b": 1.04},
    "submodel_weights": {"dc": 0.30, "pi": 0.25, "elo": 0.20, "sharp": 0.25}
}

def load_learned_state(data_dir="."):
    fp = os.path.join(data_dir, STATE_FILE)
    if os.path.exists(fp):
        try:
            st = json.load(open(fp, encoding="utf-8"))
            for k, v in DEFAULT_STATE.items():
                st.setdefault(k, v)
            return st
        except Exception:
            pass
    return json.loads(json.dumps(DEFAULT_STATE))

def save_learned_state(state, data_dir="."):
    fp = os.path.join(data_dir, STATE_FILE)
    json.dump(state, open(fp, "w", encoding="utf-8"), indent=2)

def get_evolved_tier_weights(comp_name, default_mkt=0.55, default_mod=0.45, data_dir="."):
    try:
        st = load_learned_state(data_dir)
        c = (comp_name or "").strip().lower()
        entry = st.get("league_weights", {}).get(c)
        if entry and entry.get("n", 0) >= 15:
            return round(entry["w_mkt"], 4), round(entry["w_mod"], 4)
    except Exception:
        pass
    return default_mkt, default_mod

def get_evolved_rho(comp_name, default_rho=-0.11, data_dir="."):
    try:
        st = load_learned_state(data_dir)
        c = (comp_name or "").strip().lower()
        val = st.get("league_rho", {}).get(c)
        if val is not None:
            return round(float(val), 4)
    except Exception:
        pass
    return default_rho

def evolve_engine_parameters(data_dir="."):
    st = load_learned_state(data_dir)
    lr = 0.05
    new_samples = 0

    for fp in sorted(glob.glob(os.path.join(data_dir, "*.json"))):
        if os.path.basename(fp) == STATE_FILE:
            continue
        try:
            pay = json.load(open(fp, encoding="utf-8"))
            if not isinstance(pay, dict) or "picks" not in pay:
                continue
            modified = False
            for p in pay.get("picks", []):
                if p.get("learned_graded"):
                    continue
                comp = (p.get("competition") or p.get("league") or "unknown").strip().lower()
                prob = float(p.get("prob") or p.get("calibrated_prob") or 0.0)
                odds = float(p.get("odds") or 0.0)
                clv = p.get("clv_pct")
                outcome = p.get("outcome")

                if prob <= 0.01 or odds <= 1.01:
                    continue

                if outcome in (0, 1, "0", "1") or clv is not None:
                    lw = st["league_weights"].setdefault(comp, {
                        "w_mkt": 0.60, "w_mod": 0.40, "brier_ema": 0.195, "clv_ema": 0.0, "n": 0
                    })
                    if outcome in (0, 1, "0", "1"):
                        y = float(outcome)
                        brier = (prob - y) ** 2
                        mkt_p = min(0.95, max(0.05, (1.0 / odds) * 0.96))
                        mkt_brier = (mkt_p - y) ** 2
                        lw["brier_ema"] = round((1 - lr) * lw["brier_ema"] + lr * brier, 5)
                        delta = 0.015 if brier < mkt_brier else -0.015
                        new_mod = min(0.60, max(0.15, lw["w_mod"] + delta))
                        lw["w_mod"] = round(new_mod, 4)
                        lw["w_mkt"] = round(1.0 - new_mod, 4)

                        err = y - prob
                        a_cur = st["beta_cal"]["a"]
                        st["beta_cal"]["a"] = round(min(1.12, max(0.96, a_cur - 0.01 * err)), 4)

                    if clv is not None:
                        clv_val = float(clv)
                        lw["clv_ema"] = round((1 - lr) * lw["clv_ema"] + lr * clv_val, 3)
                        if clv_val > 1.5:
                            new_mod = min(0.60, lw["w_mod"] + 0.008)
                            lw["w_mod"] = round(new_mod, 4)
                            lw["w_mkt"] = round(1.0 - new_mod, 4)

                    lw["n"] += 1
                    p["learned_graded"] = True
                    modified = True
                    new_samples += 1

            if modified:
                json.dump(pay, open(fp, "w", encoding="utf-8"), indent=2)
        except Exception:
            continue

    st["samples_processed"] = int(st.get("samples_processed", 0)) + new_samples
    st["last_evolved"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    save_learned_state(st, data_dir)
    return {
        "status": "ok",
        "new_samples_learned": new_samples,
        "total_samples": st["samples_processed"],
        "beta_cal": st["beta_cal"],
        "leagues_tracked": len(st["league_weights"]),
        "last_evolved": st["last_evolved"]
    }
