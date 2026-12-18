import ast, re
with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")
s = re.sub(r'\n?#===GEM_STRICT_TAB_START===.*?#===GEM_STRICT_TAB_END===\n?', '', s, flags=re.S)
code = """
#===GEM_STRICT_TAB_START===
import json as _st_j
@app.after_request
def gem_strict_tab_quality_gate(resp):
    try:
        if "application/json" not in (resp.content_type or "").lower() or resp.status_code != 200:
            return resp
        if request.args.get("raw") == "1":
            return resp
        d = _st_j.loads(resp.get_data(as_text=True))
        if not isinstance(d, dict):
            return resp
        for k in ("picks", "selections", "data"):
            if isinstance(d.get(k), list) and d[k]:
                seen_lg, clean = set(), []
                for r in d[k]:
                    if not isinstance(r, dict): continue
                    mkt = str(r.get("market") or "").lower()
                    lg = str(r.get("league") or "").strip()
                    try: od = float(r.get("odds") or 0)
                    except Exception: od = 0.0
                    try: pr = float(str(r.get("prob") or r.get("model_prob") or 0).replace("%",""))
                    except Exception: pr = 0.0
                    is_cup = bool(re.search(r'(cup|copa|coppa|pokal|knvb|trophy|quarter|semi)', lg, re.I))
                    dpr = round(pr * (0.86 if is_cup else 0.93), 1)
                    dev = round(((dpr / 100.0) * od - 1.0) * 100.0, 2) if (od > 1.0 and dpr > 0) else 0.0
                    if od < 1.24 or dpr < 81.0 or dev < 3.5:
                        continue
                    if lg in seen_lg:
                        continue
                    seen_lg.add(lg)
                    r["damped_prob"] = dpr
                    r["damped_ev"] = dev
                    clean.append(r)
                if clean:
                    d[k] = clean
                    if "count" in d: d["count"] = len(clean)
                    resp.set_data(_st_j.dumps(d))
    except Exception:
        pass
    return resp
#===GEM_STRICT_TAB_END===
"""
s = s.replace('if __name__ == "__main__":', code + '\nif __name__ == "__main__":', 1) if 'if __name__ == "__main__":' in s else (s + "\n" + code)
ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Strict Tab Quality Gate installed")
