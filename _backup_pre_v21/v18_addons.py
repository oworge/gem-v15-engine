import datetime, json, math, os, urllib.request
def _get(u, t=5):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent":"Mozilla/5.0"}), timeout=t) as r: return json.loads(r.read().decode())
def pi_exp_gd(rh, ra):
    return (10**(abs(rh)/3)-1)*(1 if rh>=0 else -1) - (10**(abs(ra)/3)-1)*(1 if ra>=0 else -1)
def get_pi_ratings(dd, now, leagues, gcs):
    fp = os.path.join(dd, "pi_ratings.json"); gcs(fp, "pi_ratings.json", False)
    st = json.load(open(fp, encoding="utf-8")) if os.path.exists(fp) else {"r":{}, "d":[]}
    rt, dn = st.setdefault("r",{}), set(st.setdefault("d",[])); ch = False
    for off in range(7 if not dn else 2, 0, -1):
        dt = now - datetime.timedelta(days=off); ds = dt.strftime("%Y-%m-%d")
        if ds in dn: continue
        for sl, _, _ in leagues:
            try: raw = _get(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{sl}/scoreboard?dates={dt.strftime('%Y%m%d')}", 4)
            except Exception: continue
            for ev in raw.get("events",[]):
                cp = (ev.get("competitions") or [{}])[0]; cs = cp.get("competitors") or []
                if not cp.get("status",{}).get("type",{}).get("completed") or len(cs)<2: continue
                h = next((c for c in cs if c.get("homeAway")=="home"), cs[0]); a = next((c for c in cs if c.get("homeAway")=="away"), cs[1])
                hn, an = h.get("team",{}).get("displayName",""), a.get("team",{}).get("displayName","")
                if not (hn and an): continue
                rh, ra = rt.setdefault(hn,{"h":0.0,"a":0.0}), rt.setdefault(an,{"h":0.0,"a":0.0})
                egd, agd = pi_exp_gd(rh["h"], ra["a"]), float(int(h.get("score",0))-int(a.get("score",0)))
                d = (3*math.log10(1+abs(agd-egd))) * (1 if agd>=egd else -1)
                rh["h"]+=0.045*d; rh["a"]+=0.0315*d; ra["a"]-=0.045*d; ra["h"]-=0.0315*d
        dn.add(ds); ch = True
    if ch: st["d"] = sorted(dn)[-45:]; json.dump(st, open(fp,"w",encoding="utf-8")); gcs(fp, "pi_ratings.json", True)
    return rt