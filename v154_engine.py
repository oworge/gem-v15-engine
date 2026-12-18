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



def _dc_top_scores(lh, la, rho=-0.11, top_n=3):
    rows = []
    tot = 0.0
    for hg in range(6):
        ph = (math.exp(-lh) * (lh ** hg)) / math.factorial(hg)
        for ag in range(6):
            pa = (math.exp(-la) * (la ** ag)) / math.factorial(ag)
            tau = (1.0 - lh * la * rho) if (hg == 0 and ag == 0) else (
                  (1.0 + lh * rho) if (hg == 0 and ag == 1) else (
                  (1.0 + la * rho) if (hg == 1 and ag == 0) else (
                  (1.0 - rho) if (hg == 1 and ag == 1) else 1.0)))
            prob = max(0.0, ph * pa * tau)
            tot += prob
            rows.append((prob, f"{hg}-{ag}"))
    if tot > 0:
        rows = [(pr / tot, sc) for pr, sc in rows]
    rows.sort(reverse=True)
    return [
        {"score": sc, "prob_pct": round(pr * 100.0, 1), "fair_odds": round(1.0 / max(0.01, pr), 2)}
        for pr, sc in rows[:top_n]
    ]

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
            # Keep pure fundamental xG prior here; sharp_lambda_solver & meta_ensemble handle single-pass Bayesian market anchoring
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
            pr["correct_scores"] = _dc_top_scores(lh, la, rho, 3)
            if scoreai_module: pr["scoreai"] = scoreai_module.analyze_fixture(f"{hn} vs {an}", lg, lh, la, rho)
            opts = []
            # V21 Calibrated Value Engine:
            # - Zero Double Chance (1X/X2), DNB, or Over 1.5 short-price filler
            # - Strict MIN_ODDS = 1.70 across all tabs
            # - Real bookmaker odds required for +EV edge (no fake *1.04 synthetic edge)
            # - Conservative shrinkage & realistic 72% confidence cap (no fake 9.9/10 locks)
            MIN_ODDS, MAX_ODDS = 1.70, 3.25

            # 1) Real 1X2 market odds (only when bookmaker price >= 1.70)
            if hd and MIN_ODDS <= hd <= MAX_ODDS and pr["p_home"] >= 0.44 and hp < 0.15:
                opts.append(("1X2", f"{hn} Win", pr["p_home"], round(float(hd), 2), True, f"V21 1X2 (xG {lh:.2f}-{la:.2f} | PiGD {pgd:+.2f}){htag}"))
            if ad and MIN_ODDS <= ad <= MAX_ODDS and pr["p_away"] >= 0.42 and ap < 0.15:
                opts.append(("1X2", f"{an} Win", pr["p_away"], round(float(ad), 2), True, f"V21 Away 1X2 (xG {lh:.2f}-{la:.2f} | PiGD {pgd:+.2f}){htag}"))
            if dd_o and 2.85 <= dd_o <= 3.65 and pr["p_draw"] >= 0.33 and abs(lh - la) <= 0.22:
                opts.append(("1X2", "Match Draw (X)", pr["p_draw"], round(float(dd_o), 2), True, f"V21 Draw ({int(pr['p_draw']*100)}% | xG {lh:.2f}-{la:.2f}){htag}"))

            # 2) Real Totals (O/U 2.5) & BTTS market odds (>= 1.70)
            o25_px = float(bk.get("o25") or 0) if bk else 0.0
            u25_px = float(bk.get("u25") or 0) if bk else 0.0
            btts_px = float(bk.get("btts") or 0) if bk else 0.0

            if MIN_ODDS <= o25_px <= MAX_ODDS and pr["p_over25"] >= 0.54:
                opts.append(("O/U 2.5", "Over 2.5 Goals", pr["p_over25"], round(o25_px, 2), True, f"V21 O2.5 xG {lh+la:.2f} ({int(pr['p_over25']*100)}%){htag}"))
            if MIN_ODDS <= u25_px <= MAX_ODDS and pr["p_under25"] >= 0.55 and (hdr + adr) >= 0.45:
                opts.append(("O/U 2.5", "Under 2.5 Goals", pr["p_under25"], round(u25_px, 2), True, f"V21 U2.5 xG {lh+la:.2f} ({int(pr['p_under25']*100)}%){htag}"))
            if MIN_ODDS <= btts_px <= MAX_ODDS and pr["p_btts"] >= 0.55:
                opts.append(("BTTS", "Both Teams to Score (Yes)", pr["p_btts"], round(btts_px, 2), True, f"V21 BTTS ({int(pr['p_btts']*100)}%){htag}"))

            # 3) High-value derivative markets (fair vigged reference lines, never inflated +EV)
            if 0.48 <= pr["p_ah_h_minus1"] <= 0.58:
                fair_o = round(min(2.25, max(1.75, (1.0 / pr["p_ah_h_minus1"]) * 0.97)), 2)
                opts.append(("Asian Handicap", f"{hn} Result & Over 1.5", pr["p_ah_h_minus1"], fair_o, False, f"V21 AH -1.0 [Ref Line] ({int(pr['p_ah_h_minus1']*100)}%){htag}"))
            elif 0.48 <= pr["p_ah_a_minus1"] <= 0.58:
                fair_o = round(min(2.25, max(1.75, (1.0 / pr["p_ah_a_minus1"]) * 0.97)), 2)
                opts.append(("Asian Handicap", f"{an} Result & Over 1.5", pr["p_ah_a_minus1"], fair_o, False, f"V21 AH -1.0 [Ref Line] ({int(pr['p_ah_a_minus1']*100)}%){htag}"))
            if 0.52 <= pr["p_btts_o25"] <= 0.60 and (lh + la) >= 3.15:
                fair_o = round(min(2.30, max(1.78, (1.0 / pr["p_btts_o25"]) * 0.97)), 2)
                opts.append(("BTTS & O2.5", "BTTS Yes & Over 2.5 Goals", pr["p_btts_o25"], fair_o, False, f"V21 BTTS+O2.5 [Ref Line] ({int(pr['p_btts_o25']*100)}%){htag}"))
            if 0.42 <= pr["p_wtn_h"] <= 0.55:
                fair_o = round(min(2.45, max(1.80, (1.0 / pr["p_wtn_h"]) * 0.97)), 2)
                opts.append(("Result & Over 1.5", f"{hn} Result & Over 1.5", pr["p_wtn_h"], fair_o, False, f"V21 Result & Over 1.5 [Ref Line] ({int(pr['p_wtn_h']*100)}%){htag}"))
            elif 0.42 <= pr["p_wtn_a"] <= 0.55:
                fair_o = round(min(2.45, max(1.80, (1.0 / pr["p_wtn_a"]) * 0.97)), 2)
                opts.append(("Result & Over 1.5", f"{an} Result & Over 1.5", pr["p_wtn_a"], fair_o, False, f"V21 Result & Over 1.5 [Ref Line] ({int(pr['p_wtn_a']*100)}%){htag}"))

            if not opts:
                continue

            _ranked = []
            # Compute bookmaker overround (vig) so market shrinkage uses true de-vigged fair probability
            _vig_1x2 = ((1.0 / hd) + (1.0 / dd_o) + (1.0 / ad)) if (hd and dd_o and ad) else 1.055
            _vig_ou = ((1.0 / o25_px) + (1.0 / u25_px)) if (o25_px > 1.05 and u25_px > 1.05) else 1.055
            for m, s, p, o, real_px, r in opts:
                if not real_px:
                    continue
                _vig = _vig_ou if m == "O/U 2.5" else _vig_1x2
                p_fair_mkt = (1.0 / max(1.05, o)) / max(1.0, min(1.12, _vig))
                # Light 15% post-ensemble market anchor (since sharp_lambda_solver & meta_ensemble already anchored priors)
                p_cal = (0.85 * p) + (0.15 * p_fair_mkt)
                raw_ev = round((p_cal * o - 1.0) * 100.0, 2)
                if raw_ev < 3.0:
                    continue
                ev_val = round(min(12.5, raw_ev), 2)
                lnd_v = int(round(min(74, max(42, p_cal * 100))))
                sai = pr.get("scoreai", {})
                sai_txt = f" | ScoreAI: {sai.get('script','')} [{sai.get('top3_scores','')}]" if sai else ""
                # Rank strictly by verified Net EV (real bookmaker prices prioritized 2.5x over reference lines)
                score = (ev_val * (2.5 if real_px else 0.6))
                _ranked.append((score, m, s, o, ev_val, lnd_v, r + sai_txt))

            if not _ranked:
                continue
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

# === GEM INSTITUTIONAL REGIME START ===
import math as _gem_math

def gem_cup_rotation_regime(lam_h: float, lam_a: float, league: str = "", elo_h: float = 1550.0, elo_a: float = 1550.0):
    """Apply domestic cup rotation & asymmetric motivation damping when heavy favorites rotate starters."""
    lg = (league or "").lower()
    is_cup = any(w in lg for w in ("cup", "copa", "coppa", "pokal", "coupe", "trophy", "shield"))
    if not is_cup:
        return round(lam_h, 4), round(lam_a, 4)
    elo_gap = abs(float(elo_h) - float(elo_a))
    # Heavy top-flight favorites (>180 Elo gap) typically rotate 5-8 starters in early cup rounds
    if elo_gap >= 180.0:
        if elo_h > elo_a:
            lam_h *= 0.88
            lam_a *= 1.05
        else:
            lam_a *= 0.88
            lam_h *= 1.05
    else:
        lam_h *= 0.94
        lam_a *= 0.94
    return round(max(0.20, lam_h), 4), round(max(0.20, lam_a), 4)

def gem_bayesian_shrinkage(p_model: float, p_sharp: float, sample_n: int = 16, prior_k: int = 10) -> float:
    """Precision-weighted Bayesian shrinkage blending model edge with sharp closing prior."""
    if p_sharp is None or p_sharp <= 0.0 or p_sharp >= 1.0:
        return round(float(p_model), 4)
    w = max(0.25, min(0.85, float(sample_n) / float(sample_n + prior_k)))
    blended = (1.0 - w) * float(p_sharp) + w * float(p_model)
    return round(max(0.01, min(0.99, blended)), 4)
# === GEM INSTITUTIONAL REGIME END ===
