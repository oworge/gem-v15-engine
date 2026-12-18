import unicodedata, re as _re
def _norm_team(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode("ascii").lower()
    s = _re.sub(r"\b(fc|cf|sk|nk|ac|as|fk|bk|ik|sc|sv|vfb|vfl|rc|cd|ud|sd|real|athletic|sporting|club|de|st|saint)\b", " ", s)
    return _re.sub(r"[^a-z0-9]+", " ", s).strip()

import datetime, json, os, re, urllib.request
OMAP = {"uefa.champions":"soccer_uefa_champs_league","uefa.europa":"soccer_uefa_europa_league","eng.1":"soccer_epl","eng.2":"soccer_efl_champ","esp.1":"soccer_spain_la_liga","ita.1":"soccer_italy_serie_a","ger.1":"soccer_germany_bundesliga","fra.1":"soccer_france_ligue_one"}
def _get(u, t=5):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent":"Mozilla/5.0"}), timeout=t) as r: return json.loads(r.read().decode())
def _nm(s): return " ".join(re.sub(r"\b(fc|cf|afc|sc|fk|kv|as|ac|sv|vfb|club|united|city)\b", "", re.sub(r"[^a-z0-9 ]","",str(s).lower())).split())
def get_rest_map(dd, now, leagues, gcs):
    fp = os.path.join(dd, "last_played.json"); gcs(fp, "last_played.json", False)
    st = json.load(open(fp, encoding="utf-8")) if os.path.exists(fp) else {"t":{}, "d":[]}
    tm, dn = st.setdefault("t",{}), set(st.setdefault("d",[])); ch = False
    for off in range(6 if not dn else 2, 0, -1):
        dt = now - datetime.timedelta(days=off); ds = dt.strftime("%Y-%m-%d")
        if ds in dn: continue
        for sl, _, _ in leagues:
            try: raw = _get(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{sl}/scoreboard?dates={dt.strftime('%Y%m%d')}", 4)
            except Exception: continue
            for ev in raw.get("events",[]):
                cp = (ev.get("competitions") or [{}])[0]
                if not cp.get("status",{}).get("type",{}).get("completed"): continue
                for c in (cp.get("competitors") or []):
                    n = c.get("team",{}).get("displayName","")
                    if n and ds > tm.get(n,""): tm[n] = ds
        dn.add(ds); ch = True
    if ch: st["d"] = sorted(dn)[-30:]; json.dump(st, open(fp,"w",encoding="utf-8")); gcs(fp, "last_played.json", True)
    return tm
def rest_fatigue(hn, an, ts, tm):
    tn = datetime.date.fromisoformat(ts); hp = ap = 0.0; tg = []
    if hn in tm and (tn - datetime.date.fromisoformat(tm[hn])).days <= 2: hp = 0.11; tg.append("H-rest")
    if an in tm and (tn - datetime.date.fromisoformat(tm[an])).days <= 2: ap = 0.15; tg.append("A-rest")
    return hp, ap, (f" | Fatigue:{','.join(tg)}" if tg else "")
def lineup_and_health(sl, eid, hid, aid):
    if not eid: return 0.0, 0.0, ""
    try: s = _get(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{sl}/summary?event={eid}", 4)
    except Exception: return 0.0, 0.0, ""
    hp = ap = 0.0; nt = []
    for g in (s.get("injuries") or []):
        tid = str(g.get("team",{}).get("id",""))
        cnt = sum(1 for i in (g.get("injuries") or []) if any(k in str(i.get("status","")).lower() for k in ("out","suspend","doubt")))
        if tid == str(hid) and cnt: hp = min(0.24, cnt*0.05); nt.append(f"H-{cnt}inj")
        elif tid == str(aid) and cnt: ap = min(0.24, cnt*0.05); nt.append(f"A-{cnt}inj")
    if len(s.get("rosters") or []) >= 2: nt.append("XI-OK")
    return hp, ap, (f" | {','.join(nt)}" if nt else "")
def fetch_live_odds(leagues):
    k = os.environ.get("ODDS_API_KEY","").strip()
    if not k: return {}
    bm = {}
    for sl, _, _ in leagues:
        sp = OMAP.get(sl)
        if not sp: continue
        try: evs = _get(f"https://api.the-odds-api.com/v4/sports/{sp}/odds/?apiKey={k}&regions=uk,eu&markets=h2h,totals&oddsFormat=decimal", 5)
        except Exception: continue
        for ev in evs:
            hk, ak = _nm(ev.get("home_team","")), _nm(ev.get("away_team","")); b = {"h":0.0,"d":0.0,"a":0.0,"o25":0.0,"u25":0.0}
            for bk in (ev.get("bookmakers") or []):
                for m in (bk.get("markets") or []):
                    for o in m.get("outcomes",[]):
                        pr = float(o.get("price",0)); on = _nm(o.get("name",""))
                        if m.get("key")=="h2h":
                            if on==hk and pr>b["h"]: b["h"]=pr
                            elif on==ak and pr>b["a"]: b["a"]=pr
                            elif o.get("name")=="Draw" and pr>b["d"]: b["d"]=pr
                        elif m.get("key")=="totals" and float(o.get("point",0))==2.5:
                            if o.get("name")=="Over" and pr>b["o25"]: b["o25"]=pr
                            elif o.get("name")=="Under" and pr>b["u25"]: b["u25"]=pr
            bm[(hk,ak)] = b
    return bm
def lookup_odds(hn, an, bm):
    if not bm: return None
    hk, ak = _nm(hn), _nm(an)
    return bm.get((hk,ak)) or next((v for (bh,ba),v in bm.items() if (hk in bh or bh in hk) and (ak in ba or ba in ak)), None)
def rest_fatigue(hn, an, ts, tm):
    tn = datetime.date.fromisoformat(ts); hp = ap = 0.0; tg = []
    if hn in tm and (tn - datetime.date.fromisoformat(tm[hn])).days <= 2: hp = 0.11; tg.append("H-rest")
    if an in tm and (tn - datetime.date.fromisoformat(tm[an])).days <= 2: ap = 0.15; tg.append("A-rest")
    return hp, ap, (f" | Fatigue:{','.join(tg)}" if tg else "")
def lineup_and_health(sl, eid, hid, aid):
    if not eid: return 0.0, 0.0, ""
    try: s = _get(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{sl}/summary?event={eid}", 4)
    except Exception: return 0.0, 0.0, ""
    hp = ap = 0.0; nt = []
    for g in (s.get("injuries") or []):
        tid = str(g.get("team",{}).get("id",""))
        cnt = sum(1 for i in (g.get("injuries") or []) if any(k in str(i.get("status","")).lower() for k in ("out","suspend","doubt")))
        if tid == str(hid) and cnt: hp = min(0.24, cnt*0.05); nt.append(f"H-{cnt}inj")
        elif tid == str(aid) and cnt: ap = min(0.24, cnt*0.05); nt.append(f"A-{cnt}inj")
    if len(s.get("rosters") or []) >= 2: nt.append("XI-OK")
    return hp, ap, (f" | {','.join(nt)}" if nt else "")
def fetch_live_odds(leagues):
    k = os.environ.get("ODDS_API_KEY","").strip()
    return {}
def lookup_odds(hn, an, bm):
    return None