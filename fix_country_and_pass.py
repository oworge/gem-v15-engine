import ast, re
with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

# 1. Fix Saudi Pro League before Belgium Pro League + Cup Round Country Resolution
old_map_start = '_GC_MAP = {'
new_map_start = '''_GC_TEAM_HINTS = {
    "crystal palace":"England (EFL Cup)","liverpool":"England (EFL Cup)","bournemouth":"England (EFL Cup)","sunderland":"England (EFL Cup)",
    "girona":"Spain (Copa del Rey)","real sociedad":"Spain (Copa del Rey)","atletico madrid":"Spain (Copa del Rey)","valencia":"Spain (Copa del Rey)","osasuna":"Spain (Copa del Rey)","albacete":"Spain (Copa del Rey)","deportivo":"Spain (Copa del Rey)",
    "napoli":"Italy (Coppa Italia)","fiorentina":"Italy (Coppa Italia)",
    "feyenoord":"Netherlands (KNVB Beker)","az alkmaar":"Netherlands (KNVB Beker)","psv":"Netherlands (KNVB Beker)","vitesse":"Netherlands (KNVB Beker)",
    "bayern":"Europe (UWCL)","barcelona":"Europe (UWCL)","arsenal":"Europe (UWCL)","chelsea":"Europe (UWCL)","juventus":"Europe (UWCL)","lyonnes":"Europe (UWCL)","benfica":"Europe (UWCL)","paris fc":"Europe (UWCL)"
}
_GC_MAP = {
    "saudi":"Saudi Arabia","roshn":"Saudi Arabia",'''
s = s.replace(old_map_start, new_map_start, 1)

# 2. Enhance _gc_tag to check fixture team hints when league is generic (Quarterfinals, Round Of 32, League Phase)
old_tag_fn = '        lg = o.get("league") or o.get("competition") or o.get("sport_key")'
new_tag_fn = '''        lg = o.get("league") or o.get("competition") or o.get("sport_key")
        fx_low = str(o.get("fixture") or "").lower()'''
s = s.replace(old_tag_fn, new_tag_fn, 1)

old_cn_line = '            cn, cl = _gc_country(lg, o.get("country", ""))'
new_cn_line = '''            cn, cl = _gc_country(lg, o.get("country", ""))
            if cn == "International":
                for tk, tv in _GC_TEAM_HINTS.items():
                    if tk in fx_low:
                        cn = tv
                        break'''
s = s.replace(old_cn_line, new_cn_line, 1)

# 3. Calibrate PASS gate in gem_api_audit_picks so true +EV regular-season picks surface as PASS
s = s.replace('if damped_prob < 82.0:', 'if damped_prob < 78.0 and not (damped_prob >= 64.0 and damped_ev >= 3.5):')
s = s.replace('if damped_ev < 2.0:', 'if damped_ev < 0.5:')

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Fixed Saudi/Cup country resolver + calibrated PASS gates")
