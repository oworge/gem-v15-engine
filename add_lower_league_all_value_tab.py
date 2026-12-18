from pathlib import Path

p2 = Path("part2_ui.py")
src = p2.read_text(encoding="utf-8")

# 1. Expose all_mkts in build_views return dictionary so every +EV lower-league market is available
old_ret = 'return {"matches": fx, "todays_picks": todays_picks, "likely": likely, "value": value, "arbs": arbs, "acca_legs": acca_legs, "acca_odds": acca_odds, "bets": bets, "audit": audit}'
new_ret = 'return {"matches": fx, "todays_picks": todays_picks, "likely": likely, "value": value, "all_mkts": all_mkts, "arbs": arbs, "acca_legs": acca_legs, "acca_odds": acca_odds, "bets": bets, "audit": audit}'
if old_ret in src:
    src = src.replace(old_ret, new_ret, 1)

# 2. Build r_lower_val containing ALL +EV selections in lower divisions & secondary leagues
target_r_lower = '    r_lower = "".join('
if target_r_lower in src and "r_lower_val =" not in src:
    idx = src.find(target_r_lower)
    line_end = src.find("\n", idx) + 1
    add_block = (
        '    _all_lower_val = sorted(\n'
        '        [p for p in v.get("all_mkts", []) if float(p.get("ev") or 0) > 0 and any(t in str(p.get("league") or "").lower() for t in _lower_terms)],\n'
        '        key=lambda x: (-float(x.get("ev") or 0), str(x.get("day") or ""), str(x.get("ko") or ""))\n'
        '    )\n'
        '    r_lower_val = "".join(f"<tr><td>{p[\'day\']} {p[\'ko\']}</td><td>{p[\'league\']}</td><td>{p[\'match\']}</td><td><b>{p[\'mk\']}</b></td><td>{p[\'od\']:.2f}</td><td>{p[\'pr\']:.1f}%</td><td><b>+{p[\'ev\']:.2f}%</b></td><td>{p[\'kelly_pct\']:.2f}%</td></tr>" for p in _all_lower_val)\n'
    )
    src = src[:line_end] + add_block + src[line_end:]

# 3. Add the "Lower League Value" tab button right after "Lower Leagues"
old_btn = '<button class="tab" onclick="st(\'lower\',this)">Lower Leagues</button>'
new_btn = old_btn + '<button class="tab" onclick="st(\'lowerval\',this)">Lower League Value</button>'
if old_btn in src and "st('lowerval',this)" not in src:
    src = src.replace(old_btn, new_btn, 1)

# 4. Add the "p-lowerval" panel right after "p-lower"
old_panel = '<div class="panel" id="p-lower"><table><thead><tr><th>Kickoff</th><th>League</th><th>Match</th><th>Pick</th><th>Odds</th><th>Prob</th><th>EV</th><th>Kelly</th></tr></thead><tbody>{r_lower or \'<tr><td colspan=8>No positive-EV lower-league selections in current window.</td></tr>\'}</tbody></table></div>'
new_panel = (
    old_panel + '\n'
    '<div class="panel" id="p-lowerval"><div class=kpi><span>All Lower-League +EV Selections: {len(_all_lower_val)}</span><span>Sorted by Highest EV%</span></div><table><thead><tr><th>Kickoff</th><th>League</th><th>Match</th><th>Market</th><th>Odds</th><th>Prob</th><th>EV</th><th>Kelly</th></tr></thead><tbody>{r_lower_val or \'<tr><td colspan=8>No positive-EV lower-league selections in current window.</td></tr>\'}</tbody></table></div>'
)
if old_panel in src and 'id="p-lowerval"' not in src:
    src = src.replace(old_panel, new_panel, 1)

p2.write_text(src, encoding="utf-8")
print("LOWER_LEAGUE_ALL_VALUE_TAB_ADDED")
