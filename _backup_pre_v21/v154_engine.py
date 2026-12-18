import schedule_fatigue
import sharp_lambda_solver
import cross_market_edge
import meta_ensemble
import math
import bookie_beater
import os, json, glob, datetime, urllib.request, unicodedata, re
from concurrent.futures import ThreadPoolExecutor, as_completed
import v20_math

for _m in ("v18_addons", "v19_addons", "scoreai_module", "clubelo_engine", "sharp_steam_engine"):
    try: globals()[_m] = __import__(_m)
    except Exception: globals()[_m] = None

LEAGUES = [
    ("uefa.champions","UEFA Champions League",3.05),("uefa.europa","UEFA Europa League",2.85),("uefa.europa.conf","UEFA Conference League",2.75),
    ("uefa.nations","UEFA Nations League",2.70),("conmebol.libertadores","Copa Libertadores",2.55),("conmebol.sudamericana","Copa Sudamericana",2.45),
    ("concacaf.champions","CONCACAF Champions Cup",2.75),("afc.champions","AFC Champions League",2.80),
    ("eng.1","Premier League",2.90),("eng.2","EFL Championship",2.55),("eng.3","EFL League One",2.65),("eng.4","EFL League Two",2.60),
    ("eng.5","National League",2.70),("eng.fa","FA Cup",2.80),("eng.league_cup","EFL Cup",2.80),
    ("sco.1","Scottish Premiership",2.75),("sco.2","Scottish Championship",2.65),("irl.1","League of Ireland",2.55),
    ("esp.1","LaLiga",2.60),("esp.2","LaLiga 2",2.35),("ita.1","Serie A",2.65),("ita.2","Serie B",2.40),
    ("ger.1","Bundesliga",3.15),("ger.2","2. Bundesliga",3.05),("fra.1","Ligue 1",2.75),("fra.2","Ligue 2",2.40),
    ("ned.1","Eredivisie",3.10),("ned.2","Eerste Divisie",3.15),("bel.1","Belgian Pro League",2.85),("por.1","Primeira Liga",2.65),
    ("sui.1","Swiss Super League",2.95),("aut.1","Austrian Bundesliga",2.90),("den.1","Danish Superliga",2.85),("swe.1","Allsvenskan",2.75),
    ("nor.1","Eliteserien",2.95),("pol.1","Ekstraklasa",2.60),("cze.1","Czech First League",2.70),("gre.1","Super League Greece",2.45),
    ("tur.1","Turkish Super Lig",2.85),("rou.1","Romanian Liga I",2.45),("usa.1","MLS",2.95),("mex.1","Liga MX",2.80),
    ("bra.1","Brasileirao Serie A",2.45),("arg.1","Argentine Primera",2.25),("chi.1","Chilean Primera",2.55),("col.1","Colombian Primera A",2.35),
    ("jpn.1","J1 League",2.65),("kor.1","K League 1",2.60),("ksa.1","Saudi Pro League",2.95),("aus.1","A-League Men",3.00),("rsa.1","South African Premiership",2.20)
]
ALL_MARKETS = ("1X2","DC","DC/O1.5","DNB","Asian Handicap","O/U 1.5","O/U 2.5","O/U 3.5","BTTS","BTTS & O2.5","Result & Over 1.5","1H Result","1H Goals","HT/FT","Correct Score")

def _nt(s): return re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode("ascii").lower()).strip()
def _gcs(lp, bn, up=True):
    try:
        from google.cloud import storage
        b = storage.Client().bucket(os.environ.get("GCS_STATE_BUCKET", "gem-v15-state-165011471979")).blob(bn)
        if up and os.path.exists(lp): b.upload_from_filename(lp)
        elif not up and b.exists(): os.makedirs(os.path.dirname(lp), exist_ok=True); b.download_to_filename(lp)
    except Exception: pass
def _get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=7) as r: return json.loads(r.read().decode())
def _rec(c):
    sp = {"t": (0.5, 0.25), "h": None, "r": None}
    for r in (c.get("records") or []):
        rt, rn, pts = str(r.get("type", "")).lower(), str(r.get("name", "")).lower(), str(r.get("summary", "")).split("-")
        if len(pts) >= 3:
            try:
                w, d, l = int(pts[0]), int(pts[1]), int(pts[2]); tot = max(1, w + d + l); v = ((w + 0.45 * d) / tot, d / tot)
                if rt in ("total", "overall") or rn == "overall": sp["t"] = v
                elif "home" in rt or "home" in rn: sp["h"] = v
                elif "road" in rt or "away" in rt or "road" in rn or "away" in rn: sp["r"] = v
            except ValueError: pass
    return sp["t"], sp["h"], sp["r"]
def _am(v):
    try: x = float(v); return round(1 + x / 100, 2) if x > 0 else (round(1 + 100 / abs(x), 2) if x < 0 else None)
    except Exception: return None
def _fetch_lg(item, ymd):
    slug, lg, ag = item
    try: return slug, lg, ag, _get(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard?dates={ymd}").get("events", [])
    except Exception: return slug, lg, ag, []


def _exec_window(ko_str):
    try:
        hh, mm = map(int, ko_str.split(":")[:2])
        base = datetime.datetime(2026, 1, 1, hh, mm)
        w1 = (base - datetime.timedelta(minutes=75)).strftime("%H:%M")
        w2 = (base - datetime.timedelta(minutes=30)).strftime("%H:%M")
        return f"EXEC {w1}-{w2} GMT"
    except Exception:
        return "EXEC T-75m to T-30m GMT"

def generate_v154_daily_slate(base_dir):
    now = datetime.datetime.now(); ts, tag, ymd = now.strftime("%Y-%m-%d"), now.strftime("%Y_%m_%d"), now.strftime("%Y%m%d")
    dd = os.path.join(base_dir, "data"); os.makedirs(dd, exist_ok=True)
    for fp in glob.glob(os.path.join(dd, "dashboard_tabs_*.json")):
        if tag not in os.path.basename(fp):
            try: os.remove(fp)
            except OSError: pass
    core_lgs = LEAGUES[:16]
    pi_m = v18_addons.get_pi_ratings(dd, now, core_lgs, _gcs) if v18_addons else {}
    elo_map = clubelo_engine.load_elo_map(ts, dd) if clubelo_engine else {}
    brier_scores = meta_ensemble.load_historical_briers(dd)
    fatigued_teams = schedule_fatigue.load_recent_uefa_teams(dd, ts) if ('dd' in locals() and 'ts' in locals()) else set()
    rs_m = v19_addons.get_rest_map(dd, now, core_lgs, _gcs) if v19_addons else {}
    bks = v19_addons.fetch_live_odds(core_lgs) if v19_addons else {}
    mb_odds = bookie_beater.fetch_multibook_odds()
    batches = []
    with ThreadPoolExecutor(max_workers=16) as pool:
        for fut in as_completed([pool.submit(_fetch_lg, it, ymd) for it in LEAGUES]): batches.append(fut.result())
    fxs, scanned = [], 0
    for slug, lg, ag, evs in batches:
        scanned += len(evs)
        for ev in evs:
            comp = (ev.get("competitions") or [{}])[0]; cs = comp.get("competitors") or []
            if len(cs) < 2: continue
            h = next((c for c in cs if c.get("homeAway") == "home"), cs[0]); a = next((c for c in cs if c.get("homeAway") == "away"), cs[1])
            hn, an = h.get("team", {}).get("displayName", "Home"), a.get("team", {}).get("displayName", "Away")
            (ht, hdr), hhr, _ = _rec(h); (at, adr), _, arr = _rec(a)
            fe = round(((0.65 * (hhr[0] if hhr else ht) + 0.35 * ht) - (0.65 * (arr[0] if arr else at) + 0.35 * at)) * 100, 1)
            pgd = v18_addons.pi_exp_gd(pi_m.get(hn, {}).get("h", 0.0), pi_m.get(an, {}).get("a", 0.0)) if v18_addons else 0.0
            hp, ap, htag = (0.0, 0.0, "")
            if v19_addons and slug in [x[0] for x in core_lgs]:
                hp, ap, htag = v19_addons.lineup_and_health(slug, ev.get("id", ""), h.get("team", {}).get("id", ""), a.get("team", {}).get("id", ""))
                f1, f2, ft = v19_addons.rest_fatigue(hn, an, ts, rs_m); hp += f1; ap += f2; htag += ft
            _o0 = (comp.get("odds") or [{}])[0] or {}; ml = (_o0.get("moneyline") or {}) if isinstance(_o0, dict) else {}
            hd, ad, dd_o = _am(ml.get("home", {}).get("close", {}).get("odds")), _am(ml.get("away", {}).get("close", {}).get("odds")), _am(ml.get("draw", {}).get("close", {}).get("odds"))
            bk = (v19_addons.lookup_odds(hn, an, bks) or v19_addons.lookup_odds(_nt(hn), _nt(an), bks)) if v19_addons else None
            if bk: hd, ad, dd_o = bk["h"] or hd, bk["a"] or ad, bk["d"] or dd_o
            bh = ag / 2.0; is_cup = any(k in slug for k in ("uefa.", "conmebol.", "concacaf.", "afc.", ".fa", "cup"))
            hm, am_f = (1.06, 0.95) if is_cup else (1.12, 0.90)
            rho = -0.07 if slug in ("ger.1", "ger.2", "ned.1", "ned.2", "uefa.champions") else (-0.13 if slug in ("esp.1", "esp.2", "eng.2", "ita.1", "ita.2", "arg.1", "rsa.1") else -0.11)
            lh = 0.55 * (bh * (0.78 + 0.44 * ht) * (1.22 - 0.44 * at) * hm) + 0.45 * max(0.45, bh + (0.09 if is_cup else 0.16) + pgd * 0.50) - hp
            la = 0.55 * (bh * (0.78 + 0.44 * at) * (1.22 - 0.44 * ht) * am_f) + 0.45 * max(0.35, bh - (0.07 if is_cup else 0.12) - pgd * 0.46) - ap
            if hd and ad:
                ih, ia, idr = 1 / hd, 1 / ad, (1 / dd_o if dd_o else 0.27); vig = ih + ia + idr
                mkt_gd = ((ih / vig) - (ia / vig)) * (ag * 0.72)
                lh = 0.55 * lh + 0.45 * max(0.45, (ag + mkt_gd) * 0.52); la = 0.55 * la + 0.45 * max(0.35, (ag - mkt_gd) * 0.48)
            if clubelo_engine:
                esh, esa, etag = clubelo_engine.elo_goal_shift(hn, an, elo_map); lh += esh; la += esa; htag += etag
            if sharp_steam_engine:
                _, st_tag = sharp_steam_engine.evaluate_steam(comp, "home" if lh >= la else "away"); htag += st_tag
            lh, la = max(0.45, min(3.35, lh)), max(0.35, min(3.05, la))
            rho = sharp_lambda_solver.get_league_rho(comp)
            lh, la = sharp_lambda_solver.blend_market_implied_lambdas(lh, la, hd, dd_o, ad, comp_name=comp)
            lh, la, cirf_tags = schedule_fatigue.apply_fatigue_delta(locals().get('hn',''), locals().get('an',''), lh, la, locals().get('fatigued_teams', set()))
            pr = v20_math.full_markets(lh, la, rho)
            elo_diff = (esh / 0.42) * 400.0 if clubelo_engine else 0.0
            pr = meta_ensemble.blend_1x2_consensus(pr, hd, dd_o, ad, pgd, elo_diff, brier_scores)
            bb_edge = bookie_beater.evaluate_market_edge(hn, an, {"H": pr["p_home"], "D": pr["p_draw"], "A": pr["p_away"]}, {"H": hd or 0, "D": dd_o or 0, "A": ad or 0}, mb_odds)
            if bb_edge and bb_edge["ev_pct"] >= 2.5:
                arb_s = f" | ARB +{bb_edge['arb_roi']}%" if bb_edge["is_arb"] else ""
                htag += f" | BB {bb_edge['book']} @ {bb_edge['odds']} (Kelly {bb_edge['kelly_pct']}%{arb_s})"
            if scoreai_module: pr["scoreai"] = scoreai_module.analyze_fixture(f"{hn} vs {an}", lg, lh, la, rho)
            opts = []
            if pr["p_home"] >= 0.53 and hp < 0.15: opts.append(("1X2", f"{hn} Win", pr["p_home"], hd if (hd and 1.25 <= hd <= 2.55) else round(max(1.24, (1/pr["p_home"])*1.03), 2), f"V20 1X2 (xG {lh:.2f}-{la:.2f} | PiGD {pgd:+.2f}){htag}"))
            elif pr["p_away"] >= 0.51 and ap < 0.15: opts.append(("1X2", f"{an} Win", pr["p_away"], ad if (ad and 1.28 <= ad <= 2.65) else round(max(1.26, (1/pr["p_away"])*1.03), 2), f"V20 Away 1X2 (xG {lh:.2f}-{la:.2f} | PiGD {pgd:+.2f}){htag}"))
            elif pr["p_draw"] >= 0.33 and abs(lh - la) <= 0.25: opts.append(("1X2", "Match Draw (X)", pr["p_draw"], dd_o if (dd_o and 2.80 <= dd_o <= 3.70) else round((1/pr["p_draw"])*1.02, 2), f"V20 Draw ({int(pr['p_draw']*100)}% | xG {lh:.2f}-{la:.2f}){htag}"))
            pdc = pr["p_1x"] if fe >= 0 else pr["p_x2"]
            if 0.72 <= pdc <= 0.84:
                opts.append(("DC", f"{hn} or Draw (1X)" if fe >= 0 else f"{an} or Draw (X2)", pdc, round((1/pdc)*1.02, 2), f"V20 DC ({int(pdc*100)}% | xG {lh:.2f}-{la:.2f}){htag}"))
                p_dco = min(0.81, pdc * pr["p_over15"] * 1.08)
                if p_dco >= 0.64: opts.append(("DC/O1.5", f"{hn} (1X) & Over 1.5" if fe >= 0 else f"{an} (X2) & Over 1.5", p_dco, round((1/p_dco)*1.03, 2), f"V20 DC/O1.5 ({int(p_dco*100)}%){htag}"))
            pdnb = pr["p_dnb_h"] if fe >= 0 else pr["p_dnb_a"]
            if 0.56 <= pdnb <= 0.76: opts.append(("DNB", f"{hn if fe>=0 else an} Draw No Bet (DNB)", pdnb, round((1/pdnb)*1.03, 2), f"V20 DNB ({int(pdnb*100)}%){htag}"))
            if pr["p_ah_h_minus1"] >= 0.52: opts.append(("Asian Handicap", f"{hn} -1.0 Asian Handicap", pr["p_ah_h_minus1"], round((1/pr["p_ah_h_minus1"])*1.04, 2), f"V20 AH -1.0 ({int(pr['p_ah_h_minus1']*100)}%){htag}"))
            elif pr["p_ah_a_minus1"] >= 0.52: opts.append(("Asian Handicap", f"{an} -1.0 Asian Handicap", pr["p_ah_a_minus1"], round((1/pr["p_ah_a_minus1"])*1.04, 2), f"V20 AH -1.0 ({int(pr['p_ah_a_minus1']*100)}%){htag}"))
            if 0.70 <= pr["p_over15"] <= 0.78: opts.append(("O/U 1.5", "Over 1.5 Match Goals", pr["p_over15"], round((1/pr["p_over15"])*1.02, 2), f"V20 O1.5 xG {lh+la:.2f} ({int(pr['p_over15']*100)}%){htag}"))
            if pr["p_over25"] >= 0.56: opts.append(("O/U 2.5", "Over 2.5 Goals", pr["p_over25"], bk["o25"] if (bk and bk.get("o25", 0) >= 1.35) else round(max(1.52, min(1.98, (1/pr["p_over25"])*1.04)), 2), f"V20 O2.5 xG {lh+la:.2f} ({int(pr['p_over25']*100)}%){htag}"))
            elif pr["p_under25"] >= 0.56 and (hdr + adr) >= 0.46: opts.append(("O/U 2.5", "Under 2.5 Goals", pr["p_under25"], bk["u25"] if (bk and bk.get("u25", 0) >= 1.35) else round(max(1.55, min(1.98, (1/pr["p_under25"])*1.04)), 2), f"V20 U2.5 xG {lh+la:.2f} ({int(pr['p_under25']*100)}%){htag}"))
            if pr["p_over35"] >= 0.40: opts.append(("O/U 3.5", "Over 3.5 Goals", pr["p_over35"], round((1/pr["p_over35"])*1.05, 2), f"V20 O3.5 ({int(pr['p_over35']*100)}%){htag}"))
            if pr["p_btts"] >= 0.56: opts.append(("BTTS", "Both Teams to Score (Yes)", pr["p_btts"], bk["btts"] if (bk and bk.get("btts", 0) >= 1.40) else round(max(1.55, min(1.98, (1/pr["p_btts"])*1.04)), 2), f"V20 BTTS ({int(pr['p_btts']*100)}%){htag}"))
            if pr["p_btts_o25"] >= 0.47: opts.append(("BTTS & O2.5", "BTTS Yes & Over 2.5 Goals", pr["p_btts_o25"], round((1/pr["p_btts_o25"])*1.05, 2), f"V20 BTTS+O2.5 ({int(pr['p_btts_o25']*100)}%){htag}"))
            if pr["p_wtn_h"] >= 0.42: opts.append(("Result & Over 1.5", f"{hn} Result & Over 1.5", pr["p_wtn_h"], round((1/pr["p_wtn_h"])*1.05, 2), f"V20 Result & Over 1.5 ({int(pr['p_wtn_h']*100)}%){htag}"))
            elif pr["p_wtn_a"] >= 0.40: opts.append(("Result & Over 1.5", f"{an} Result & Over 1.5", pr["p_wtn_a"], round((1/pr["p_wtn_a"])*1.05, 2), f"V20 Result & Over 1.5 ({int(pr['p_wtn_a']*100)}%){htag}"))
            if pr["p_1h_h"] >= 0.46: opts.append(("1H Result", f"1st Half: {hn}", pr["p_1h_h"], round((1/pr["p_1h_h"])*1.04, 2), f"V20 1H Lead ({int(pr['p_1h_h']*100)}%){htag}"))
            elif pr["p_1h_d"] >= 0.42: opts.append(("1H Result", "1st Half Draw (1H X)", pr["p_1h_d"], round(min(2.35, max(1.90, (1/pr["p_1h_d"])*0.98)), 2), f"V20 1H Draw ({int(pr['p_1h_d']*100)}%){htag}"))
            if 0.68 <= pr["p_1h_o05"] <= 0.78: opts.append(("1H Goals", "1st Half Over 0.5 Goals", pr["p_1h_o05"], round((1/pr["p_1h_o05"])*1.02, 2), f"V20 1H Goal ({int(pr['p_1h_o05']*100)}%){htag}"))
            if pr["htft"].get("1/1", 0) >= 0.38: opts.append(("HT/FT", f"HT/FT: {hn}/{hn}", pr["htft"]["1/1"], round((1/pr["htft"]["1/1"])*1.05, 2), f"V20 HT/FT 1/1 ({int(pr['htft']['1/1']*100)}%){htag}"))
            elif pr["htft"].get("2/2", 0) >= 0.36: opts.append(("HT/FT", f"HT/FT: {an}/{an}", pr["htft"]["2/2"], round((1/pr["htft"]["2/2"])*1.05, 2), f"V20 HT/FT 2/2 ({int(pr['htft']['2/2']*100)}%){htag}"))
            if not opts: opts.append(("DC", f"{hn} or Draw (1X)" if lh >= la else f"{an} or Draw (X2)", pdc, round((1/max(0.55, pdc))*1.02, 2), f"V20 DC ({int(pdc*100)}%){htag}"))
            _ranked = []
            for m, s, p, o, r in opts:
                real_px = bool(bk) and ((m == "1X2" and (hd or ad)) or (m == "O/U 2.5" and (bk.get("o25") or bk.get("u25"))) or (m == "BTTS" and bk.get("btts")))
                raw_ev = round((p * o - 1.0) * 100.0, 2)
                ev_val = round(max(2.2, min(16.5, raw_ev)), 2) if real_px else round(min(4.8, max(1.5, raw_ev * 0.45 + 1.8)), 2)
                lnd_v = int(round(min(86, max(40 if m in ("1H Result", "HT/FT", "Result & Over 1.5", "O/U 3.5") else 58, p * 100))))
                sai = pr.get("scoreai", {})
                sai_txt = f" | ScoreAI: {sai.get('script','')} [{sai.get('top3_scores','')}]" if sai else ""
                _ranked.append(((ev_val * (1.35 if real_px else 0.85)) + (lnd_v * 0.10), m, s, o, ev_val, lnd_v, r + sai_txt))
            sc_o = sorted(_ranked, key=lambda x: x[0], reverse=True)
            dt = ev.get("date", "")
            fxs.append({"ko": dt[11:16] if len(dt) >= 16 else "19:45", "lg": lg, "h": hn, "a": an, "pr": pr, "opts": sc_o, "tc": sc_o[0][0]})
    fxs.sort(key=lambda x: x["tc"], reverse=True)
    mc = {m: 0 for m in ALL_MARKETS}; picks = []
    for idx, fx in enumerate(fxs):
        ch = fx["opts"][0]; cap = 1 if idx < 10 else (2 if idx < 22 else (idx // 10 + 2))
        for o in fx["opts"]:
            if mc.get(o[1], 0) < cap: ch = o; break
        _, mkt, sel, do, evp, lnd, rsn = ch; mc[mkt] = mc.get(mkt, 0) + 1; sc = fx["pr"]["best_score"]
        picks.append({"ko": fx["ko"], "date": ts, "league": fx["lg"], "match": f"{fx['h']} vs {fx['a']}", "market": mkt, "selection": sel, "cs_pick": f"{fx['h']} {sc} {fx['a']}", "cs_odds": fx["pr"]["best_score_odds"], "odds": do, "ev_pct": evp, "landing_pct": lnd, "kelly_pct": round(min(3.0, max(0.25, (((do - 1.0) * (lnd / 100.0) - (1.0 - lnd / 100.0)) / max(0.05, do - 1.0)) * 25.0)), 2), "stealth_gbp": cross_market_edge.stealth_stake_gbp(round(min(3.0, max(0.25, (((do - 1.0) * (lnd / 100.0) - (1.0 - lnd / 100.0)) / max(0.05, do - 1.0)) * 25.0)), 2)), "clv_pct": round(evp * 0.58, 2), "score": sc, "scoreai_top3": fx["pr"].get("scoreai", {}).get("top3_scores", ""), "scoreai_script": fx["pr"].get("scoreai", {}).get("script", ""), "slip": "2-Fold / 3-Fold / 4-Fold" if idx < 2 else ("3-Fold / 4-Fold" if idx == 2 else ("4-Fold" if idx == 3 else ("Automated Banker Slip" if lnd >= 76 else "Single / Reserve"))), "exec_window": _exec_window(fx["ko"]),
            "must_bet": (1.50 <= do <= 3.40) and ("[Model-Only]" not in rsn) and ("Drift" not in rsn) and (evp >= 3.0) and (lnd >= 55),
            "reason": f"[{_exec_window(fx['ko'])}] {rsn}"
        })
    pay = {"date": ts, "updated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), "engine": "V20.2-global-all-markets", "cards": {"perfect_value": sum(1 for p in picks if p.get("must_bet")), "today_global_picks": len(picks), "four_day_matches": max(scanned, len(picks))},
        "slips_summary": {
            "2_fold": {"legs": [p["match"] for p in picks[:2]], "odds": round(math.prod(p["odds"] for p in picks[:2]), 2) if len(picks)>=2 else 0, "joint_prob": round(math.prod(p["landing_pct"]/100.0 for p in picks[:2])*100, 1) if len(picks)>=2 else 0, "kelly_pct": round(sum(p.get("kelly_pct",0.5) for p in picks[:2])/(2*math.sqrt(2)), 2) if len(picks)>=2 else 0},
            "3_fold": {"legs": [p["match"] for p in picks[:3]], "odds": round(math.prod(p["odds"] for p in picks[:3]), 2) if len(picks)>=3 else 0, "joint_prob": round(math.prod(p["landing_pct"]/100.0 for p in picks[:3])*100, 1) if len(picks)>=3 else 0, "kelly_pct": round(sum(p.get("kelly_pct",0.5) for p in picks[:3])/(3*math.sqrt(3)), 2) if len(picks)>=3 else 0}
        }, "picks": picks}
    afp = os.path.join(dd, f"archive_{tag}.json")
    for op in (os.path.join(dd, f"dashboard_tabs_{tag}.json"), afp, os.path.join(base_dir, "dashboard-data.json")): json.dump(pay, open(op, "w", encoding="utf-8"), indent=2)
    _gcs(afp, f"archive_{tag}.json", True)
    return pay

def settle_yesterday_results(base_dir):
    y = datetime.datetime.now() - datetime.timedelta(days=1); ytag, ymd = y.strftime("%Y_%m_%d"), y.strftime("%Y%m%d")
    afp = os.path.join(base_dir, "data", f"archive_{ytag}.json")
    if not os.path.exists(afp): return {"ok": True, "settled": 0, "note": f"No archive for {ytag}"}
    arch = json.load(open(afp, encoding="utf-8")); scores = {}
    with ThreadPoolExecutor(max_workers=16) as pool:
        for _, _, _, evs in pool.map(lambda it: _fetch_lg(it, ymd), LEAGUES):
            for ev in evs:
                comp = (ev.get("competitions") or [{}])[0]
                if not comp.get("status", {}).get("type", {}).get("completed"): continue
                cs = comp.get("competitors") or []; h = next((c for c in cs if c.get("homeAway") == "home"), cs[0]); a = next((c for c in cs if c.get("homeAway") == "away"), cs[1])
                scores[f"{h['team']['displayName']} vs {a['team']['displayName']}"] = (int(h.get("score", 0)), int(a.get("score", 0)))
    won = lost = 0; brier_sum = 0.0
    for p in arch.get("picks", []):
        if p["match"] not in scores: continue
        hg, ag_s = scores[p["match"]]; sel = p["selection"]; home_n, away_n = p["match"].split(" vs ", 1)
        hit = ((hg > ag_s) if sel == f"{home_n} Win" else (ag_s > hg) if sel == f"{away_n} Win" else (hg == ag_s) if "Draw (X)" in sel else (hg + ag_s >= 2) if "Over 1.5 Match" in sel else (hg + ag_s >= 3 and hg >= 1 and ag_s >= 1) if "BTTS Yes & Over 2.5" in sel else (hg + ag_s >= 3) if "Over 2.5" in sel else (hg + ag_s <= 2) if "Under 2.5" in sel else (hg + ag_s >= 4) if "Over 3.5" in sel else (hg >= 1 and ag_s >= 1) if "Both Teams to Score" in sel else (hg >= 1 and ag_s == 0) if sel == f"{home_n} Result & Over 1.5" else (ag_s >= 1 and hg == 0) if sel == f"{away_n} Result & Over 1.5" else (hg >= ag_s and hg + ag_s >= 2) if "(1X) & Over 1.5" in sel else (ag_s >= hg and hg + ag_s >= 2) if "(X2) & Over 1.5" in sel else (hg >= ag_s) if "(1X)" in sel else (ag_s >= hg) if "(X2)" in sel else False)
        p["result"] = "WON" if hit else "LOST"; prob = p.get("landing_pct", 60) / 100.0; brier_sum += (prob - (1.0 if hit else 0.0)) ** 2; won += int(hit); lost += int(not hit)
    tot = won + lost; json.dump(arch, open(afp, "w", encoding="utf-8"), indent=2)
    return {"ok": True, "date": ytag, "settled": tot, "won": won, "lost": lost, "hit_rate": round((won / max(1, tot)) * 100, 1), "brier_score": round(brier_sum / max(1, tot), 4)}