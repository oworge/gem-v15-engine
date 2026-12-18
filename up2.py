import pathlib

p = pathlib.Path("app.py")
txt = p.read_text(encoding="utf-8")

# 1. Replace deterministic seed heuristic in _fetch_from_espn with live ESPN time-decayed attack/defense xG
old_str = '            seed = sum(ord(ch) for ch in f"{home}:{away}") % 17'
new_str = '''            from espn_quant_upgrade import get_dynamic_team_ratings
            _ratings, _lg_avg = get_dynamic_team_ratings()
            h_att, h_def = _ratings.get(home.lower().strip(), (1.03, 0.98))
            a_att, a_def = _ratings.get(away.lower().strip(), (0.97, 1.02))
            seed = sum(ord(ch) for ch in f"{home}:{away}") % 17'''

assert old_str in txt, "seed line not found"
txt = txt.replace(old_str, new_str, 1)

old_xg = '            exp_goals = 2.15 + (h_str + a_str - 0.85) * 1.15 + ((seed % 5) - 2) * 0.12'
new_xg = '            exp_goals = max(1.85, min(3.45, (_lg_avg * h_att * a_def * 1.08) + (_lg_avg * a_att * h_def * 0.94)))'
assert old_xg in txt, "exp_goals line not found"
txt = txt.replace(old_xg, new_xg, 1)

# 2. Compute Quarter-Kelly Treble sizing inside index() and show on dashboard
old_idx = '    state["core_acca"] = approved[:3]'
new_idx = '''    from espn_quant_upgrade import compute_quarter_kelly_treble
    state["core_acca"] = approved[:3]
    state["kelly"] = compute_quarter_kelly_treble(state["core_acca"], bankroll=1000.0)'''
assert old_idx in txt, "core_acca line not found"
txt = txt.replace(old_idx, new_idx, 1)

old_ret = '£10 Stake Return:'
new_ret = '¼-Kelly Recommended Stake: <strong>£{{ "%.2f"|format((state.kelly or {}).get("stake", 10.0)) }}</strong> ({{ (state.kelly or {}).get("kelly_pct", 1.0) }}% of £1k • +{{ (state.kelly or {}).get("comb_ev_pct", 0.0) }}% Treble EV) • £10 Flat Return:'
if old_ret in txt:
    txt = txt.replace(old_ret, new_ret, 1)

p.write_text(txt, encoding="utf-8")
print("GM_V17_ESPN_QUANT_OK")
