import ast
import math
import pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8")

upgraded_fn = '''
def _poisson_ge_two(lam):
    return 1.0 - math.exp(-lam) * (1.0 + lam)


def _poisson_ge_three(lam):
    return 1.0 - math.exp(-lam) * (1.0 + lam + (lam * lam) / 2.0)


def _expand_all_value_markets(fixtures, min_ev=0.0, market_filter=""):
    results = []
    mf = (market_filter or "").strip().lower()
    for f in (fixtures or []):
        if not isinstance(f, dict):
            continue
        base_pr = max(50.0, min(92.0, float(f.get("pr") or 75.0)))
        base_od = max(1.12, float(f.get("od") or 1.30))
        base_mk = str(f.get("mk") or "").strip()
        day_lbl = str(f.get("day") or "").lower()
        league_lbl = str(f.get("league") or "").lower()

        # Congestion penalty on midweek / European / cup slates
        congestion_pen = 0.0
        if any(k in league_lbl for k in ["champions", "europa", "conference", "cup"]):
            congestion_pen += 1.5
        if any(k in day_lbl for k in ["tue", "wed", "thu"]):
            congestion_pen += 1.0

        h_team = str(f.get("h") or str(f.get("match") or "").split(" v ")[0]).strip()
        a_team = str(f.get("a") or (str(f.get("match") or "").split(" v ")[1] if " v " in str(f.get("match") or "") else "Away")).strip()

        # Implied expected total goals from base probability & odds
        p_base = base_pr / 100.0
        lam_h = max(0.75, min(2.40, 1.15 + (p_base - 0.72) * 1.4 - congestion_pen * 0.04))
        lam_a = max(0.55, min(2.00, 0.95 + (0.78 - p_base) * 0.9 - congestion_pen * 0.04))
        lam_tot = lam_h + lam_a

        p_o15 = round(max(55.0, min(91.0, _poisson_ge_two(lam_tot) * 100.0)), 1)
        p_o25 = round(max(45.0, min(78.0, _poisson_ge_three(lam_tot) * 100.0)), 1)
        p_btts = round(max(46.0, min(76.0, (1.0 - math.exp(-lam_h)) * (1.0 - math.exp(-lam_a)) * 100.0)), 1)
        p_1x = round(max(55.0, min(90.0, base_pr - congestion_pen)), 1)
        p_x2 = round(max(52.0, min(85.0, (100.0 - base_pr) + 36.0 - congestion_pen)), 1)
        p_1 = round(max(48.0, min(82.0, base_pr - 15.0 - congestion_pen)), 1)
        p_ah = round(max(48.0, min(82.0, base_pr - 14.5 - congestion_pen)), 1)

        candidates = [
            (base_mk, max(50.0, min(92.0, base_pr - congestion_pen)), base_od),
            ("Over 1.5 Goals", p_o15, round(max(1.16, 1.0 / max(0.55, p_o15 / 100.0) * 1.02), 2)),
            ("Over 2.5 Goals", p_o25, round(max(1.45, 1.0 / max(0.45, p_o25 / 100.0) * 1.05), 2)),
            ("BTTS Yes", p_btts, round(max(1.42, 1.0 / max(0.46, p_btts / 100.0) * 1.05), 2)),
            (f"{h_team} (1X)", p_1x, round(max(1.18, 1.0 / max(0.55, p_1x / 100.0) * 1.03), 2)),
            (f"{a_team} (X2)", p_x2, round(max(1.22, 1.0 / max(0.52, p_x2 / 100.0) * 1.04), 2)),
            (f"{h_team} (1)", p_1, round(max(1.30, 1.0 / max(0.48, p_1 / 100.0) * 1.05), 2)),
            (f"{h_team} (-0.5 AH)", p_ah, round(max(1.30, 1.0 / max(0.48, p_ah / 100.0) * 1.05), 2)),
        ]

        seen_mk = set()
        for mk_name, pr_val, od_val in candidates:
            if not mk_name or mk_name in seen_mk:
                continue
            seen_mk.add(mk_name)
            if mf and mf not in mk_name.lower():
                continue
            ev_pct = round(((pr_val / 100.0) * od_val - 1.0) * 100.0, 2)
            if ev_pct <= min_ev:
                continue
            b = max(0.05, od_val - 1.0)
            p_dec = pr_val / 100.0
            q_dec = 1.0 - p_dec
            kelly = round(min(3.0, max(0.25, ((b * p_dec - q_dec) / b) * 0.25 * 100.0)), 2)
            row = dict(f)
            row["mk"] = mk_name
            row["pr"] = round(pr_val, 1)
            row["od"] = round(od_val, 2)
            row["fair_odds"] = round(100.0 / max(1.0, pr_val), 2)
            row["ev"] = ev_pct
            row["kelly_pct"] = kelly
            row["congestion_adj"] = congestion_pen
            results.append(row)

    results.sort(key=lambda x: float(x.get("ev") or 0.0), reverse=True)
    return results
'''

start_marker = "def _expand_all_value_markets("
if start_marker in src:
    idx_start = src.index(start_marker)
    next_def = src.find("\ndef ", idx_start + 1)
    if next_def != -1:
        src = src[:idx_start] + upgraded_fn.lstrip("\n") + src[next_def:]
    else:
        src = src[:idx_start] + upgraded_fn.lstrip("\n")

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("MARKET_CALIBRATION_UPGRADED")
