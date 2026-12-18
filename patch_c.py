import ast, re
with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")
s = re.sub(r'\n?#===GEM_COUNTRY_START===.*?#===GEM_COUNTRY_END===\n?', '', s, flags=re.S)
code = """
#===GEM_COUNTRY_START===
import json as _gc_j
_GC_MAP = {
    "premier league":"England","championship":"England","league one":"England",
    "league two":"England","efl":"England","fa cup":"England","epl":"England",
    "premiership":"Scotland","spfl":"Scotland","scotland":"Scotland",
    "la liga":"Spain","segunda":"Spain","copa del rey":"Spain","spain":"Spain",
    "serie a":"Italy","serie b":"Italy","coppa italia":"Italy","italy":"Italy",
    "bundesliga":"Germany","dfb":"Germany","germany":"Germany",
    "ligue 1":"France","ligue 2":"France","coupe de france":"France","france":"France",
    "eredivisie":"Netherlands","knvb":"Netherlands","netherlands":"Netherlands",
    "pro league":"Belgium","challenger pro":"Belgium","belgium":"Belgium",
    "primeira liga":"Portugal","portugal":"Portugal",
    "super lig":"Turkey","turkey":"Turkey",
    "greece":"Greece","ekstraklasa":"Poland","poland":"Poland",
    "saudi":"Saudi Arabia","roshn":"Saudi Arabia",
    "mls":"USA","usa":"USA","liga mx":"Mexico","brazil":"Brazil","argentina":"Argentina",
    "champions league":"Europe (UEFA)","europa league":"Europe (UEFA)",
    "conference league":"Europe (UEFA)","uefa":"Europe (UEFA)",
    "fifa":"International","intercontinental":"International"
}
def _gc_country(lg, exp=""):
    cl = re.sub(r'[ _-]+', ' ', str(lg or "")).strip()
    if exp and str(exp).strip(): return str(exp).strip(), cl
    low = cl.lower()
    for k, v in _GC_MAP.items():
        if k in low: return v, cl
    return "International", cl
def _gc_tag(o):
    if isinstance(o, list):
        for x in o: _gc_tag(x)
    elif isinstance(o, dict):
        for v in o.values():
            if isinstance(v, (dict, list)): _gc_tag(v)
        lg = o.get("league") or o.get("competition") or o.get("sport_key")
        if lg and isinstance(lg, str):
            cn, cl = _gc_country(lg, o.get("country", ""))
            o["country"] = cn
            if f"[{cn}]" not in lg:
                tg = f"[{cn}] {cl}"
                if "league" in o: o["league"] = tg
                if "competition" in o: o["competition"] = tg
@app.after_request
def gem_country_hook(resp):
    try:
        if "application/json" in (resp.content_type or "").lower() and resp.status_code == 200:
            d = _gc_j.loads(resp.get_data(as_text=True))
            _gc_tag(d)
            resp.set_data(_gc_j.dumps(d))
    except Exception:
        pass
    return resp
#===GEM_COUNTRY_END===
"""
s = s.replace('if __name__ == "__main__":', code + '\nif __name__ == "__main__":', 1) if 'if __name__ == "__main__":' in s else (s + "\n" + code)
ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Country tags installed")
