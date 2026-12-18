from pathlib import Path
import shutil

p = Path("app.py")
shutil.copy2(p, "app.py.bak_v21")
s = p.read_text(encoding="utf-8-sig")

# 1. Replace Over 1.5 Match Goals & enable strict vetting
s = s.replace("Over 1.5 Match Goals", "Both Teams to Score (BTTS Yes)")
s = s.replace('"vetting_mode"] = "off"', '"vetting_mode"] = "strict"')
s = s.replace('"engine_pass_through"] = True', '"engine_pass_through"] = False')

# 2. Replace legacy candidate list inside _gem_recalibrate_all_markets
lines = s.splitlines()
i1 = next(i for i, l in enumerate(lines) if "candidates = [" in l)
i2 = next(i for i, l in enumerate(lines) if i > i1 and "pg_out = predigoal_predict(" in l)

nb = [
    '    candidates = [',
    '        ("Both Teams to Score (BTTS Yes)", dc["btts_yes"], 0.34 if balanced_attack else 0.28),',
    '        ("Over 2.5 Match Goals", dc["o25"], 0.33 if high_tempo else 0.27),',
    '        ("Under 2.5 Match Goals", dc["u25"], 0.28 if xg_sum <= 2.35 else 0.16),',
    '        ("Over 3.5 Match Goals", dc["o35"], 0.25 if xg_sum >= 3.10 else 0.14),',
    '        (f"{home_team} Result & Over 1.5", dc["home_wtn"], 0.26 if (xg_h - xg_a) >= 0.65 else 0.18),',
    '        (f"{away_team} Result & Over 1.5", dc["away_wtn"], 0.25 if (xg_a - xg_h) >= 0.55 else 0.16),',
    '        (f"{home_team} Win (1X2)", dc["home"], 0.29),',
    '        ("Match Draw (1X2)", dc["draw"], 0.20 if abs(xg_h - xg_a) <= 0.20 else 0.12),',
    '        (f"{away_team} Win (1X2)", dc["away"], 0.28),',
    '    ]',
    '    all_markets, best_score = [], -999.0',
    '    best_label = item["_orig_pk"] if (item.get("_orig_pk") and float(item.get("_orig_odds") or 0) >= 1.70 and "1.5" not in str(item.get("_orig_pk"))) else "Both Teams to Score (BTTS Yes)"',
    '    best_cal_p = min(0.72, _calibrate_and_adjust(devig_prob + 0.02, devig_prob, item))',
    '    for label, m_prob, bonus in candidates:',
    '        safe_prob = min(0.76, max(0.32, float(m_prob or 0.48)))',
    '        market_p = min(0.588, max(0.315, safe_prob * 0.94))',
    '        c_p = min(0.72, _calibrate_and_adjust(safe_prob, market_p, item))',
    '        est_odds = round(1.0 / max(0.315, market_p), 2)',
    '        if not (1.70 <= est_odds <= 3.15):',
    '            continue',
    '        ev_cand = round(((c_p * est_odds) - 1.0) * 100.0, 2)',
    '        all_markets.append({"market": label, "prob": round(c_p * 100.0, 1), "odds": est_odds, "ev": ev_cand})',
    '        score = ((c_p * est_odds - 1.0) * 3.0) + bonus + ((c_p - 0.50) * 0.25)',
    '        if score > best_score:',
    '            best_score, best_label, best_cal_p, raw_odds = score, label, c_p, est_odds',
]

p.write_text("\n".join(lines[:i1] + nb + lines[i2:]), encoding="utf-8")
print(f"SUCCESS: Patched lines {i1+1} to {i2+1} in app.py")