import ast
import math
import pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8")

v95_block = '''
LEAGUE_TEMPO = {
    "bundesliga": 1.12,
    "2. bundesliga": 1.08,
    "eredivisie": 1.14,
    "mls": 1.08,
    "premier league": 1.05,
    "ligue 1": 1.03,
    "serie a": 0.98,
    "laliga": 0.96,
    "segunda division": 0.95,
    "serie b": 0.95,
    "efl championship": 1.02,
    "sky bet championship": 1.02,
}


def _league_tempo_mult(league_name: str) -> float:
    low = (league_name or "").strip().lower()
    for key, mult in LEAGUE_TEMPO.items():
        if key in low:
            return mult
    return 1.0


def _no_vig_prob_and_odds(raw_prob_pct: float, book_odds: float, overround: float = 1.06):
    # Strip bookmaker margin to get fair market benchmark alongside model probability
    p_model = max(0.01, min(0.96, raw_prob_pct / 100.0))
    implied_raw = 1.0 / max(1.01, book_odds)
    fair_implied = min(0.95, implied_raw / max(1.01, overround))
    fair_odds = round(1.0 / max(0.05, p_model), 2)
    edge_vs_fair = round((p_model - fair_implied) * 100.0, 2)
    return fair_odds, edge_vs_fair


def _poisson_ge_two(lam: float) -> float:
    return 1.0 - math.exp(-lam) * (1.0 + lam)


def _poisson_ge_three(lam: float) -> float:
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
        league_lbl = str(f.get("league") or "")
        lg_low = league_lbl.lower()
        tempo = _league_tempo_mult(league_lbl)

        congestion_pen = 0.0
        if any(k in lg_low for k in ["champions", "europa", "conference", "cup"]):
            congestion_pen += 1.5
        if any(k in day_lbl for k in ["tue", "wed", "thu"]):
            congestion_pen += 1.0

        h_team = str(f.get("h") or str(f.get("match") or "").split(" v ")[0]).strip()
        a_team = str(f.get("a") or (str(f.get("match") or "").split(" v ")[1] if " v " in str(f.get("match") or "") else "Away")).strip()
        match_key = str(f.get("id") or f.get("match") or "")

        p_base = base_pr / 100.0
        xg_h = float(f.get("xg_h") or max(0.75, min(2.40, (1.15 + (p_base - 0.72) * 1.4 - congestion_pen * 0.04) * tempo)))
        xg_a = float(f.get("xg_a") or max(0.55, min(2.00, (0.95 + (0.78 - p_base) * 0.9 - congestion_pen * 0.04) * tempo)))
        lam_tot = xg_h + xg_a

        p_o15 = round(max(55.0, min(91.0, _poisson_ge_two(lam_tot) * 100.0)), 1)
        p_o25 = round(max(45.0, min(78.0, _poisson_ge_three(lam_tot) * 100.0)), 1)
        p_btts = round(max(46.0, min(76.0, (1.0 - math.exp(-xg_h)) * (1.0 - math.exp(-xg_a)) * 100.0)), 1)
        p_1x = round(max(55.0, min(90.0, base_pr - congestion_pen)), 1)
        p_x2 = round(max(52.0, min(85.0, (100.0 - base_pr) + 36.0 - congestion_pen)), 1)
        p_1 = round(max(48.0, min(82.0, base_pr - 15.0 - congestion_pen)), 1)
        p_ah = round(max(48.0, min(82.0, base_pr - 14.5 - congestion_pen)), 1)

        candidates = [
            (base_mk, max(50.0, min(92.0, base_pr - congestion_pen)), base_od, "result_or_goals"),
            ("Over 1.5 Goals", p_o15, round(max(1.16, 1.0 / max(0.55, p_o15 / 100.0) * 1.02), 2), "goals"),
            ("Over 2.5 Goals", p_o25, round(max(1.45, 1.0 / max(0.45, p_o25 / 100.0) * 1.05), 2), "goals"),
            ("BTTS Yes", p_btts, round(max(1.42, 1.0 / max(0.46, p_btts / 100.0) * 1.05), 2), "goals"),
            (f"{h_team} (1X)", p_1x, round(max(1.18, 1.0 / max(0.55, p_1x / 100.0) * 1.03), 2), "home_side"),
            (f"{a_team} (X2)", p_x2, round(max(1.22, 1.0 / max(0.52, p_x2 / 100.0) * 1.04), 2), "away_side"),
            (f"{h_team} (1)", p_1, round(max(1.30, 1.0 / max(0.48, p_1 / 100.0) * 1.05), 2), "home_side"),
            (f"{h_team} (-0.5 AH)", p_ah, round(max(1.30, 1.0 / max(0.48, p_ah / 100.0) * 1.05), 2), "home_side"),
        ]

        seen_mk = set()
        for mk_name, pr_val, od_val, corr_tag in candidates:
            if not mk_name or mk_name in seen_mk:
                continue
            seen_mk.add(mk_name)
            if mf and mf not in mk_name.lower():
                continue
            ev_pct = round(((pr_val / 100.0) * od_val - 1.0) * 100.0, 2)
            if ev_pct <= min_ev:
                continue
            fair_od, edge_vs_fair = _no_vig_prob_and_odds(pr_val, od_val)
            b = max(0.05, od_val - 1.0)
            p_dec = pr_val / 100.0
            q_dec = 1.0 - p_dec
            # Quarter-Kelly capped at 3.0%, scaled slightly if edge vs fair implied is thin
            raw_kelly = ((b * p_dec - q_dec) / b) * 0.25 * 100.0
            if edge_vs_fair < 1.0:
                raw_kelly *= 0.75
            kelly = round(min(3.0, max(0.25, raw_kelly)), 2)
            row = dict(f)
            row["mk"] = mk_name
            row["pr"] = round(pr_val, 1)
            row["od"] = round(od_val, 2)
            row["fair_odds"] = fair_od
            row["edge_vs_fair_pct"] = edge_vs_fair
            row["ev"] = ev_pct
            row["kelly_pct"] = kelly
            row["congestion_adj"] = congestion_pen
            row["corr_group"] = f"{match_key}:{corr_tag}"
            results.append(row)

    results.sort(key=lambda x: float(x.get("ev") or 0.0), reverse=True)
    return results
'''

start_marker = "LEAGUE_TEMPO =" if "LEAGUE_TEMPO =" in src else "def _poisson_ge_two("
if start_marker in src:
    idx_start = src.index(start_marker)
    next_def = src.find("\ndef _expand_all_value_markets(", idx_start)
    if next_def != -1:
        end_fn = src.find("\n\n", next_def)
        end_pos = end_fn if end_fn != -1 else len(src)
        src = src[:idx_start] + v95_block.lstrip("\n") + src[end_pos:]
    else:
        src = v95_block.lstrip("\n") + "\n" + src
else:
    src = v95_block.lstrip("\n") + "\n" + src

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("V95_CALIBRATION_APPLIED")
