import datetime as dt
import json
import math
import urllib.request
from concurrent.futures import ThreadPoolExecutor

LEAGUE_SLUGS = [
    "eng.1", "eng.2", "eng.3", "eng.4", "eng.fa", "sco.1", "esp.1", "esp.2", "ger.1", "ger.2", "ita.1", "ita.2", "fra.1", "fra.2", "ned.1", "por.1", "bel.1", "tur.1", "uefa.champions", "uefa.europa", "uefa.europa.conf", "usa.1", "bra.1", "arg.1", "mex.1", "jpn.1", "aus.1", "sau.1"
]
_CACHE = {"ts": None, "home_r": {}, "away_r": {}, "last_played": {}, "lg_h": 1.48, "lg_a": 1.18}

def _fetch_one(args):
    d_back, d_str, slug = args
    url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard?dates={d_str}&limit=100"
    out = []
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "GEM-V18-Syndicate/1.0"})
        with urllib.request.urlopen(req, timeout=2.5) as r:
            data = json.loads(r.read().decode("utf-8"))
        for ev in data.get("events") or []:
            comp = (ev.get("competitions") or [{}])[0]
            if not comp.get("status", {}).get("type", {}).get("completed"): continue
            cs = comp.get("competitors") or []
            if len(cs) < 2: continue
            h = next((c for c in cs if c.get("homeAway") == "home"), cs[0])
            a = next((c for c in cs if c.get("homeAway") == "away"), cs[1])
            hn = (h.get("team") or {}).get("displayName", "").lower().strip()
            an = (a.get("team") or {}).get("displayName", "").lower().strip()
            if hn and an:
                out.append((d_back, hn, an, float(h.get("score", 0)), float(a.get("score", 0))))
    except Exception:
        pass
    return out

def get_venue_split_ratings():
    now = dt.datetime.now(dt.timezone.utc)
    if _CACHE["ts"] and (now - _CACHE["ts"]).total_seconds() < 3600:
        return _CACHE["home_r"], _CACHE["away_r"], _CACHE["last_played"], _CACHE["lg_h"], _CACHE["lg_a"]
    tasks = [(d, (now - dt.timedelta(days=d)).strftime("%Y%m%d"), s) for d in range(1, 22) for s in LEAGUE_SLUGS]
    hgf, hga, hwt, agf, aga, awt, last_dt = {}, {}, {}, {}, {}, {}, {}
    tot_h = tot_a = tot_m = 0.0
    with ThreadPoolExecutor(max_workers=24) as ex:
        for rows in ex.map(_fetch_one, tasks):
            for d_back, hn, an, hg, ag in rows:
                w = math.exp(-0.04 * d_back)
                day_dt = now - dt.timedelta(days=d_back)
                hgf[hn] = hgf.get(hn, 0.0) + hg * w; hga[hn] = hga.get(hn, 0.0) + ag * w; hwt[hn] = hwt.get(hn, 0.0) + w
                agf[an] = agf.get(an, 0.0) + ag * w; aga[an] = aga.get(an, 0.0) + hg * w; awt[an] = awt.get(an, 0.0) + w
                if hn not in last_dt or day_dt > last_dt[hn]: last_dt[hn] = day_dt
                if an not in last_dt or day_dt > last_dt[an]: last_dt[an] = day_dt
                tot_h += hg * w; tot_a += ag * w; tot_m += w
    lg_h = max(1.15, min(1.85, (tot_h / tot_m) if tot_m > 0 else 1.48))
    lg_a = max(0.88, min(1.50, (tot_a / tot_m) if tot_m > 0 else 1.18))
    home_r, away_r = {}, {}
    for t, ws in hwt.items():
        home_r[t] = (round(max(0.55, min(1.90, (hgf[t] + 2.0 * lg_h) / ((ws + 2.0) * lg_h))), 3), round(max(0.55, min(1.90, (hga[t] + 2.0 * lg_a) / ((ws + 2.0) * lg_a))), 3))
    for t, ws in awt.items():
        away_r[t] = (round(max(0.55, min(1.90, (agf[t] + 2.0 * lg_a) / ((ws + 2.0) * lg_a))), 3), round(max(0.55, min(1.90, (aga[t] + 2.0 * lg_h) / ((ws + 2.0) * lg_h))), 3))
    _CACHE.update({"ts": now, "home_r": home_r, "away_r": away_r, "last_played": last_dt, "lg_h": round(lg_h, 3), "lg_a": round(lg_a, 3)})
    return home_r, away_r, last_dt, round(lg_h, 3), round(lg_a, 3)

def compute_quarter_kelly_treble(legs, bankroll=1000.0):
    if len(legs) < 3:
        return {"stake": 10.0, "kelly_pct": 1.0, "comb_odds": 0.0, "comb_ev_pct": 0.0, "est_return": 0.0}
    p_comb, o_comb = 1.0, 1.0
    for lg in legs[:3]:
        p_comb *= float(lg.get("prob_pct", 50.0)) / 100.0
        o_comb *= float(lg.get("odds", 1.0))
    b = max(0.01, o_comb - 1.0)
    q_k = min(0.05, max(0.0, ((p_comb * o_comb) - 1.0) / b) * 0.25)
    stake = round(max(5.0, bankroll * q_k), 2)
    return {"stake": stake, "singles_each": round((stake * 0.70) / 3.0, 2), "treble_stake": round(stake * 0.30, 2), "kelly_pct": round(q_k * 100.0, 2), "comb_odds": round(o_comb, 2), "comb_ev_pct": round(((p_comb * o_comb) - 1.0) * 100.0, 1), "est_return": round(stake * o_comb, 2)}

def fetch_espn_injury_and_rest_penalty(event_id, home_name, away_name, last_played):
    hm, am, notes = 1.0, 1.0, []
    now = dt.datetime.now(dt.timezone.utc)
    for is_h, nm in [(True, home_name.lower().strip()), (False, away_name.lower().strip())]:
        lp = last_played.get(nm)
        if lp and (now - lp).total_seconds() < 3.2 * 86400:
            if is_h: hm *= 0.94
            else: am *= 0.94
            notes.append(f"{nm.title()} <72h rest")
    if event_id:
        try:
            req = urllib.request.Request(f"https://site.api.espn.com/apis/site/v2/sports/soccer/all/summary?event={event_id}", headers={"User-Agent": "GEM-V18/1.0"})
            with urllib.request.urlopen(req, timeout=2.5) as r:
                data = json.loads(r.read().decode("utf-8"))
            for grp in data.get("injuries") or []:
                tn = ((grp.get("team") or {}).get("displayName") or "").lower().strip()
                oc = sum(1 for x in (grp.get("injuries") or []) if "out" in str(x.get("status") or "").lower())
                if oc > 0:
                    pen = max(0.84, 1.0 - 0.03 * min(oc, 5))
                    if tn and tn in home_name.lower(): hm *= pen; notes.append(f"{home_name}: {oc} out")
                    elif tn and tn in away_name.lower(): am *= pen; notes.append(f"{away_name}: {oc} out")
        except Exception: pass
    return round(hm, 3), round(am, 3), (" | ".join(notes) if notes else "Full squad")


def compute_ht_and_htft_probs(lh, la, rho=-0.11):
    def hg(x_l, y_l):
        g, tot = [], 0.0
        for x in range(5):
            px = math.exp(-x_l) * (x_l ** x) / math.factorial(x)
            for y in range(5):
                py = math.exp(-y_l) * (y_l ** y) / math.factorial(y)
                tau = (1 - x_l * y_l * rho) if (x == 0 and y == 0) else ((1 + x_l * rho) if (x == 0 and y == 1) else ((1 + y_l * rho) if (x == 1 and y == 0) else ((1 - rho) if (x == 1 and y == 1) else 1.0)))
                c = max(0.0, px * py * tau); tot += c; g.append((x, y, c))
        return [(x, y, c / max(1e-9, tot)) for x, y, c in g]
    g1, g2 = hg(lh * 0.43, la * 0.43), hg(lh * 0.57, la * 0.57)
    ht_d = sum(p for x, y, p in g1 if x == y)
    htft = {}
    for x1, y1, p1 in g1:
        s1 = 'H' if x1 > y1 else ('D' if x1 == y1 else 'A')
        for x2, y2, p2 in g2:
            xf, yf = x1 + x2, y1 + y2
            sf = 'H' if xf > yf else ('D' if xf == yf else 'A')
            k = f'{s1}/{sf}'
            htft[k] = htft.get(k, 0.0) + p1 * p2
    return {'ht_draw': ht_d, 'htft': htft}
