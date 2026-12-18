import pathlib

p = pathlib.Path("app.py")
txt = p.read_text(encoding="utf-8")

old_block = '''            from espn_quant_upgrade import get_dynamic_team_ratings
            _ratings, _lg_avg = get_dynamic_team_ratings()
            h_att, h_def = _ratings.get(home.lower().strip(), (1.03, 0.98))
            a_att, a_def = _ratings.get(away.lower().strip(), (0.97, 1.02))'''

new_block = '''            from espn_quant_upgrade import get_venue_split_ratings
            _hr, _ar, _lp, _lgh, _lga = get_venue_split_ratings()
            h_att, h_def = _hr.get(home.lower().strip(), (1.02, 0.98))
            a_att, a_def = _ar.get(away.lower().strip(), (0.98, 1.02))'''

assert old_block in txt, "venue block not found"
txt = txt.replace(old_block, new_block, 1)

old_xg = '            exp_goals = max(1.85, min(3.45, (_lg_avg * h_att * a_def * 1.08) + (_lg_avg * a_att * h_def * 0.94)))'
new_xg = '            exp_goals = max(1.85, min(3.45, (_lgh * h_att * a_def) + (_lga * a_att * h_def)))'
assert old_xg in txt, "exp_goals line not found"
txt = txt.replace(old_xg, new_xg, 1)

# Enforce max 1 leg per league per slate day in 3-fold + higher EV bar (5.5%) on synthetic Poisson prices
old_acca = '    state["core_acca"] = approved[:3]'
new_acca = '''    diversified, seen_lk = [], set()
    for m in approved:
        if m.get("price_source") != "Live Book" and float(m.get("ev_pct") or 0) < 5.5:
            continue
        lk = f"{m.get('slate_day','')}|{m.get('league','')}"
        if lk in seen_lk:
            continue
        seen_lk.add(lk)
        diversified.append(m)
        if len(diversified) == 3:
            break
    state["core_acca"] = diversified if len(diversified) == 3 else approved[:3]'''

assert old_acca in txt, "core_acca line not found"
txt = txt.replace(old_acca, new_acca, 1)

p.write_text(txt, encoding="utf-8")
print("GM_V18_9_8_SYNDICATE_UPGRADE_OK")
