from pathlib import Path
import shutil

app_p = Path("app.py")
bak_p = Path("app.py.bak_v21")
shutil.copy2(app_p, "app.py.bak_pre_restore")

# Extract original _gem_recalibrate_all_markets from backup if available
bak_txt = bak_p.read_text(encoding="utf-8-sig") if bak_p.exists() else ""
fn_code = ""
if "def _gem_recalibrate_all_markets(" in bak_txt:
    b_lines = bak_txt.splitlines()
    s_i = next(i for i, l in enumerate(b_lines) if l.startswith("def _gem_recalibrate_all_markets("))
    e_i = next((i for i, l in enumerate(b_lines) if i > s_i and (l.startswith("def ") or l.startswith("@app."))), len(b_lines))
    fn_code = "\n".join(b_lines[s_i:e_i])

# Patch candidate selection inside the extracted function for diversified 1.70-3.15 markets
if fn_code and "candidates = [" in fn_code:
    f_lines = fn_code.splitlines()
    c1 = next(i for i, l in enumerate(f_lines) if "candidates = [" in l)
    c2 = next(i for i, l in enumerate(f_lines) if i > c1 and "pg_out = predigoal_predict(" in l)
    nb = [
        '    dom_diff = xg_h - xg_a',
        '    candidates = [',
        '        (f"{home_team} Win (1X2)", dc["home"], 0.36 if (0.35 <= dom_diff <= 0.85 and xg_a <= 1.25) else 0.22),',
        '        (f"{away_team} Win (1X2)", dc["away"], 0.36 if (-0.85 <= dom_diff <= -0.30 and xg_h <= 1.25) else 0.22),',
        '        ("Over 2.5 Match Goals", dc["o25"], 0.36 if xg_sum >= 2.85 else 0.20),',
        '        ("Under 2.5 Match Goals", dc["u25"], 0.36 if xg_sum <= 2.25 else 0.14),',
        '        ("Both Teams to Score (BTTS Yes)", dc["btts_yes"], 0.34 if (xg_h >= 1.25 and xg_a >= 1.15 and abs(dom_diff) <= 0.40) else 0.18),',
        '        (f"{home_team} Result & Over 1.5", dc["home_wtn"], 0.33 if (dom_diff >= 0.75 and xg_a <= 0.85) else 0.14),',
        '        (f"{away_team} Result & Over 1.5", dc["away_wtn"], 0.33 if (dom_diff <= -0.70 and xg_h <= 0.85) else 0.14),',
        '        ("Over 3.5 Match Goals", dc["o35"], 0.28 if xg_sum >= 3.35 else 0.10),',
        '        ("Match Draw (1X2)", dc["draw"], 0.26 if (abs(dom_diff) <= 0.18 and xg_sum <= 2.40) else 0.10),',
        '    ]',
        '    all_markets, best_score = [], -999.0',
        '    orig_pk = str(item.get("_orig_pk") or "").strip()',
        '    orig_odds = float(item.get("_orig_odds") or 0)',
        '    best_label = orig_pk if (orig_pk and 1.70 <= orig_odds <= 3.15 and "1.5" not in orig_pk) else f"{home_team} Win (1X2)"',
        '    best_cal_p = min(0.72, _calibrate_and_adjust(devig_prob + 0.02, devig_prob, item))',
        '    for label, m_prob, bonus in candidates:',
        '        safe_prob = min(0.76, max(0.32, float(m_prob or 0.48)))',
        '        market_p = min(0.588, max(0.315, safe_prob * 0.945))',
        '        c_p = min(0.72, _calibrate_and_adjust(safe_prob, market_p, item))',
        '        est_odds = round(1.0 / max(0.315, market_p), 2)',
        '        if not (1.70 <= est_odds <= 3.15):',
        '            continue',
        '        ev_cand = round(((c_p * est_odds) - 1.0) * 100.0, 2)',
        '        all_markets.append({"market": label, "prob": round(c_p * 100.0, 1), "odds": est_odds, "ev": ev_cand})',
        '        score = ((c_p * est_odds - 1.0) * 2.5) + bonus + ((c_p - 0.48) * 0.30)',
        '        if score > best_score:',
        '            best_score, best_label, best_cal_p, raw_odds = score, label, c_p, est_odds',
    ]
    fn_code = "\n".join(f_lines[:c1] + nb + f_lines[c2:])

# Insert def _gem_recalibrate_all_markets right before _gem_direct_tab_picks_bypass
cur_txt = app_p.read_text(encoding="utf-8-sig")
if "def _gem_recalibrate_all_markets(" not in cur_txt:
    anchor = "def _gem_direct_tab_picks_bypass("
    if anchor in cur_txt and fn_code:
        cur_txt = cur_txt.replace(anchor, fn_code + "\n\n\n" + anchor, 1)
    else:
        cur_txt = cur_txt + "\n\n" + fn_code
    app_p.write_text(cur_txt, encoding="utf-8")
    print("SUCCESS: Restored _gem_recalibrate_all_markets into app.py")
else:
    print("INFO: _gem_recalibrate_all_markets already present")