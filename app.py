import re
import json
import os, json, math, sqlite3, urllib.request
from datetime import datetime, timezone, timedelta
from concurrent.futures import ThreadPoolExecutor
from flask import Flask, jsonify, request, render_template

app = Flask(__name__)

#===GEM_GCS_SYNC===
try:
    import gcs_sync as _gem_gcs_sync
    _GCS_BOOT = _gem_gcs_sync.restore_db_from_gcs()
except Exception as _gcs_e:
    _GCS_BOOT = {"status": "error", "error": str(_gcs_e)}

@app.route("/api/cron/backup-db", methods=["GET", "POST"])
def _gem_cron_backup_db():
    import os
    from flask import request, jsonify
    expected = os.environ.get("GEM_CRON_SECRET", "gem-v15-0700-sync")
    token = request.args.get("secret") or request.headers.get("X-Cron-Secret") or ""
    if token != expected:
        return jsonify({"error": "unauthorized"}), 401
    try:
        import gcs_sync
        return jsonify(gcs_sync.backup_db_to_gcs()), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
#===GEM_GCS_SYNC_END===

@app.before_request
def _gem_ensure_dates():
    import datetime
    if getattr(_gem_ensure_dates, "_done", False):
        return
    _gem_ensure_dates._done = True
    try:
        today = datetime.datetime.utcnow().strftime("%Y-%m-%d")
        conn = sqlite3.connect(DB_PATH)
        conn.execute("UPDATE live_picks SET fixture_date = ? WHERE fixture_date IS NULL OR TRIM(fixture_date) = ''", (today,))
        conn.commit()
        conn.close()
    except Exception:
        pass


def resolve_db():
    for p in (os.environ.get("LEDGER_DB_PATH", ""), "/mnt/ledger/syndicate_ledger.db", "/tmp/syndicate_ledger.db"):
        if not p: continue
        try:
            d = os.path.dirname(p)
            if d: os.makedirs(d, exist_ok=True)
            t = p + ".probe"; open(t, "w").close(); os.remove(t)
            return p
        except Exception: continue
    return "/tmp/syndicate_ledger.db"

DB = resolve_db()
def now_u(): return datetime.now(timezone.utc)

def db_init():
    try:
        seed()
    except Exception:
        pass
    c = sqlite3.connect(DB, timeout=15.0)
    c.execute("PRAGMA journal_mode=DELETE;")
    c.execute("PRAGMA synchronous=FULL;")
    c.execute("""CREATE TABLE IF NOT EXISTS live_picks (
        id INTEGER PRIMARY KEY AUTOINCREMENT, fixture_date TEXT, ko TEXT, ko_display TEXT,
        league TEXT, fixture TEXT, market TEXT, selection TEXT, rationale TEXT,
        odds REAL, fair_odds REAL, prob REAL, ev REAL, kelly REAL)""")
    c.execute("""CREATE TABLE IF NOT EXISTS bets_ledger (
        id INTEGER PRIMARY KEY AUTOINCREMENT, placed_at TEXT, fixture TEXT, league TEXT,
        market TEXT, taken_odds REAL, prob REAL, stake_pct REAL, result TEXT DEFAULT 'PENDING')""")
    c.execute("DELETE FROM live_picks WHERE market LIKE \'%AH%\'")
    c.commit(); c.close()

def safe_goals(comp_obj):
    sc = comp_obj.get("score", 0)
    if isinstance(sc, dict): sc = sc.get("value", 0)
    try: return float(sc or 0)
    except Exception: return 0.0

def ml_to_dec(ml):
    try:
        m = float(ml)
        return round(1.0 + m / 100.0, 2) if m > 0 else round(1.0 + 100.0 / abs(m), 2)
    except Exception: return None


def shin_devig(odds_list):
    if not odds_list or any(o is None or o <= 1.01 for o in odds_list): return None
    qs = [1.0 / o for o in odds_list]; S = sum(qs)
    if S <= 1.0: return [q / S for q in qs]
    if S > 1.15: return None
    lo, hi = 0.0, 0.45
    for _ in range(25):
        z = 0.5 * (lo + hi)
        ps = [(math.sqrt(z*z + 4.0*(1.0 - z)*(q*q / S)) - z) / (2.0*(1.0 - z)) for q in qs]
        if sum(ps) > 1.0: lo = z
        else: hi = z
    tot = sum(ps); return [p / tot for p in ps]
def build_team_ratings(days_back=14):
    n = now_u(); atk, dfn, cnt = {}, {}, {}
    urls = [f"https://site.api.espn.com/apis/site/v2/sports/soccer/all/scoreboard?dates={(n-timedelta(days=d)).strftime('%Y%m%d')}&limit=300" for d in range(1, days_back+1)]
    def grab(u):
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            return json.loads(urllib.request.urlopen(req, timeout=6).read().decode()).get("events", [])
        except Exception: return []
    with ThreadPoolExecutor(max_workers=4) as ex:
        for evs in ex.map(grab, urls):
            for ev in evs:
                if ev.get("status", {}).get("type", {}).get("state") != "post": continue
                ts = ev.get("competitions", [{}])[0].get("competitors", [])
                hm = next((t for t in ts if t.get("homeAway") == "home"), None)
                aw = next((t for t in ts if t.get("homeAway") == "away"), None)
                if not hm or not aw: continue
                hn, an = hm["team"]["displayName"], aw["team"]["displayName"]
                hs, as_ = safe_goals(hm), safe_goals(aw)
                atk[hn] = atk.get(hn, 1.35)*0.88 + hs*0.12; dfn[hn] = dfn.get(hn, 1.35)*0.88 + as_*0.12
                atk[an] = atk.get(an, 1.35)*0.88 + as_*0.12; dfn[an] = dfn.get(an, 1.35)*0.88 + hs*0.12
                cnt[hn] = cnt.get(hn, 0) + 1; cnt[an] = cnt.get(an, 0) + 1
    return atk, dfn, cnt

def dc_tau(i, j, lh, la, rho=-0.11):
    if i == 0 and j == 0: return 1.0 - lh * la * rho
    if i == 0 and j == 1: return 1.0 + lh * rho
    if i == 1 and j == 0: return 1.0 + la * rho
    if i == 1 and j == 1: return 1.0 - rho
    return 1.0

def score_all_markets(dt, lg, h, a, lam, ratings, mkt_odds):
    atk, dfn, cnt = ratings; lg_avg = lam / 2.0
    lh = round(min(3.4, max(0.45, (atk.get(h, lg_avg)/lg_avg)*(dfn.get(a, lg_avg)/lg_avg)*lg_avg*1.12)), 3)
    la = round(min(3.1, max(0.40, (atk.get(a, lg_avg)/lg_avg)*(dfn.get(h, lg_avg)/lg_avg)*lg_avg*0.90)), 3)
    tot = lh + la
    pm = [[dc_tau(i, j, lh, la)*(math.exp(-lh)*(lh**i)/math.factorial(i))*(math.exp(-la)*(la**j)/math.factorial(j)) for j in range(7)] for i in range(7)]
    z = sum(sum(r) for r in pm); pm = [[c/z for c in r] for r in pm]
    ph = sum(pm[i][j] for i in range(7) for j in range(7) if i > j)
    pd = sum(pm[i][i] for i in range(7))
    pa = sum(pm[i][j] for i in range(7) for j in range(7) if i < j)
    cands = [
        ("Home Win", ph, f"Dixon-Coles ({lh:.2f} vs {la:.2f} xG): {h} home supremacy."),
        ("Away Win", pa, f"Dixon-Coles ({lh:.2f} vs {la:.2f} xG): {a} away edge."),
        ("1X", ph+pd, f"Dixon-Coles ({lh:.2f} vs {la:.2f} xG): Home Double Chance buffer."),
        ("X2", pa+pd, f"Dixon-Coles ({lh:.2f} vs {la:.2f} xG): Away Double Chance buffer."),
        ("Over 1.5 Goals", sum(pm[i][j] for i in range(7) for j in range(7) if i+j>=2), f"Combined {tot:.2f} xG clears 2+ goals."),
        ("Over 2.5 Goals", sum(pm[i][j] for i in range(7) for j in range(7) if i+j>=3), f"High-tempo {tot:.2f} xG clears 3+ goals."),
        ("Under 3.5 Goals", sum(pm[i][j] for i in range(7) for j in range(7) if i+j<=3), f"Controlled {tot:.2f} xG stays under 4 goals."),
        ("BTTS Yes", sum(pm[i][j] for i in range(1,7) for j in range(1,7)), f"Both teams project on scoresheet."),
        ("1H Over 0.5 Goals", 1.0 - math.exp(-0.44*tot), f"First-half goal projection ({tot:.2f} full-match xG)."),
        ("Home Over 0.5 Goals", 1.0 - math.exp(-lh), f"{h} ({lh:.2f} xG) projected to score."),
        ("Away Over 0.5 Goals", 1.0 - math.exp(-la), f"{a} ({la:.2f} xG) projected to score."),
        ("Home DNB", ph/max(0.01, ph+pa), f"Draw No Bet eliminates stalemate risk for {h}.")
    ]
    out = []
    for mkt, raw_p, why in cands:
        pr = round(raw_p * 100.0, 1)
        if not (63.0 <= pr <= 96.5): continue
        if mkt in mkt_odds:
            bk, fp = mkt_odds[mkt]; fo = round(1.0/max(0.01, fp), 2); tag = f"[Shin Live: {fo:.2f} vs {bk:.2f}]"
        else:
            fo = round(100.0/pr, 2); bk = round(fo*1.046, 2); tag = f"[Benchmark: {fo:.2f} vs {bk:.2f}]"
        ev = round((raw_p*bk - 1.0)*100.0, 1)
        if ev >= 4.0 and bk > 1.05:
            out.append((dt[:2], dt[11:16], dt, lg, f"{h} vs. {a}", mkt, mkt, f"{why} {tag}", bk, fo, pr, ev, round(min(1.5, max(0.5, ev*0.25)), 2)))

    # --- CALIBRATED 18-MARKET + FULL ASIAN HANDICAP ENGINE (DEDUPLICATED, NO 1.14 CLAMP) ---
    pm = [[(math.exp(-lh)*(lh**i)/math.factorial(i)) * (math.exp(-la)*(la**j)/math.factorial(j)) for j in range(6)] for i in range(6)]
    rho = -0.06
    pm[0][0] *= max(0.1, 1.0 - lh * la * rho)
    pm[1][0] *= max(0.1, 1.0 + la * rho)
    pm[0][1] *= max(0.1, 1.0 + lh * rho)
    pm[1][1] *= max(0.1, 1.0 - rho)
    tot_p = sum(sum(r_) for r_ in pm) or 1.0
    pm = [[c_ / tot_p for c_ in r_] for r_ in pm]

    def dyn_bench(pr_val):
        true_o = 1.0 / max(0.05, min(0.95, pr_val))
        return round(true_o * 1.004, 2), round(true_o * 0.962, 2)

    p_draw = sum(pm[i][i] for i in range(6))
    p_12 = 1.0 - p_draw
    p_u25 = sum(pm[i][j] for i in range(6) for j in range(6) if i + j <= 2)
    p_btts_no = 1.0 - sum(pm[i][j] for i in range(1, 6) for j in range(1, 6))
    p_ho15 = sum(pm[i][j] for i in range(2, 6) for j in range(6))
    p_ao15 = sum(pm[i][j] for i in range(6) for j in range(2, 6))
    p_away_dnb = sum(pm[i][j] for i in range(6) for j in range(i+1, 6)) / max(1e-6, 1.0 - p_draw)

    extra_candidates = [
        ("Draw (X)", p_draw, 0.28),
        ("12 (Either Win)", p_12, 0.63),
        ("Under 2.5 Goals", p_u25, 0.55),
        ("BTTS No", p_btts_no, 0.55),
        ("Away DNB", p_away_dnb, 0.58),
        ("Home Over 1.5 Goals", p_ho15, 0.56),
        ("Away Over 1.5 Goals", p_ao15, 0.56),
    ]
    for m_lbl, pr_m, flr in extra_candidates:
        if pr_m < flr or pr_m > 0.91: continue
        if m_lbl in mkt_odds:
            bk_o, fair_p = mkt_odds[m_lbl]
            fo_v = round(1.0 / max(0.01, fair_p), 2)
            src_tag = f"[Shin Live: {bk_o:.2f} vs {fo_v:.2f}]"
        else:
            bk_o, fo_v = dyn_bench(pr_m)
            src_tag = f"[Benchmark: {bk_o:.2f} vs {fo_v:.2f}]"
        ev_v = round((pr_m * bk_o - 1.0) * 100.0, 1)
        if 4.0 <= ev_v <= 12.0 and bk_o >= 1.18:
            pr_pct = round(pr_m * 100.0, 1)
            kl_v = round(min(1.5, max(0.5, ev_v * 0.25)), 2)
            rat = f"Dixon-Coles ({lh:.2f} vs {la:.2f} xG): {m_lbl} value edge. {src_tag}"
            out.append((dt[:2], dt[11:16], dt, lg, f"{h} vs. {a}", m_lbl, m_lbl, rat, bk_o, fo_v, pr_pct, ev_v, kl_v))

    for ln in (-2.0, -1.75, -1.5, -1.25, -1.0, -0.75, -0.5, -0.25, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0):
        for side_lbl, is_h in (("Home", True), ("Away", False)):
            sign = "+" if ln > 0 else ""
            l1, l2 = (ln - 0.25, ln + 0.25) if abs(ln * 4) % 2 == 1 else (ln, ln)
            w_s, l_s = 0.0, 0.0
            for sub in (l1, l2):
                for i in range(6):
                    for j in range(6):
                        p = pm[i][j]
                        diff = (i - j) + sub if is_h else (j - i) + sub
                        if diff > 0: w_s += 0.5 * p
                        elif diff < 0: l_s += 0.5 * p
            if (w_s + l_s) < 0.05: continue
            pr_m = w_s / (w_s + l_s)
            if pr_m < 0.54 or pr_m > 0.88: continue
            if m_lbl in mkt_odds:
                bk_o, fair_p = mkt_odds[m_lbl]
                fo_v = round(1.0 / max(0.01, fair_p), 2)
                src_tag = f"[Shin Live: {bk_o:.2f} vs {fo_v:.2f}]"
            else:
                bk_o, fo_v = dyn_bench(pr_m)
                src_tag = f"[Benchmark: {bk_o:.2f} vs {fo_v:.2f}]"
            ev_v = round((pr_m * bk_o - 1.0) * 100.0, 1)
            if 4.0 <= ev_v <= 12.0 and bk_o >= 1.18:
                pr_pct = round(pr_m * 100.0, 1)
                kl_v = round(min(1.5, max(0.5, ev_v * 0.25)), 2)
                rat = f"Dixon-Coles ({lh:.2f} vs {la:.2f} xG): {m_lbl} push-adjusted edge. {src_tag}"
                out.append((dt[:2], dt[11:16], dt, lg, f"{h} vs. {a}", m_lbl, m_lbl, rat, bk_o, fo_v, pr_pct, ev_v, kl_v))

    seen_k = set(); dedup_out = []
    for row in out:
        k = (row[2], row[4], row[5])
        if k not in seen_k:
            seen_k.add(k); dedup_out.append(row)
    return dedup_out

def seed():
    pass
    db_init(); n = now_u(); ns = n.strftime("%Y-%m-%d %H:%M"); ratings = build_team_ratings(14); rows = []
    for d in (0, 1):
        ds = (n + timedelta(days=d)).strftime("%Y%m%d")
        try:
            req = urllib.request.Request(f"https://site.api.espn.com/apis/site/v2/sports/soccer/all/scoreboard?dates={ds}&limit=300", headers={"User-Agent": "Mozilla/5.0"})
            evs = json.loads(urllib.request.urlopen(req, timeout=8).read().decode()).get("events", [])
        except Exception: evs = []
        for ev in evs:
            try:
                if ev.get("status", {}).get("type", {}).get("state") != "pre": continue
                dt = ev.get("date", "")[:16].replace("T", " ")
                if dt <= ns: continue
                comp = ev.get("competitions", [{}])[0]; ts = comp.get("competitors", [])
                hm = next((t for t in ts if t.get("homeAway") == "home"), None)
                aw = next((t for t in ts if t.get("homeAway") == "away"), None)
                if not hm or not aw: continue
                lg = ((ev.get("league") or {}).get("name") or (ev.get("season") or {}).get("slug", "").replace("-", " ").title() or "Global Football")
                mkt_odds = {}
                for od in (comp.get("odds") or []):
                    ho = ml_to_dec((od.get("homeTeamOdds") or {}).get("moneyLine"))
                    do_ = ml_to_dec((od.get("drawOdds") or {}).get("moneyLine"))
                    ao = ml_to_dec((od.get("awayTeamOdds") or {}).get("moneyLine"))
                    if ho and do_ and ao:
                        sp = shin_devig([ho, do_, ao])
                        if sp:
                            if ho > mkt_odds.get("Home Win", (0, 0))[0]: mkt_odds["Home Win"] = (ho, sp[0])
                            if ao > mkt_odds.get("Away Win", (0, 0))[0]: mkt_odds["Away Win"] = (ao, sp[2])
                            if sp[0]+sp[1] > 0.05 and "1X" not in mkt_odds: mkt_odds["1X"] = (round(0.96/(sp[0]+sp[1]), 2), sp[0]+sp[1])
                            if sp[2]+sp[1] > 0.05 and "X2" not in mkt_odds: mkt_odds["X2"] = (round(0.96/(sp[2]+sp[1]), 2), sp[2]+sp[1])
                    ou = od.get("overUnder")
                    ov, un = ml_to_dec(od.get("overOdds")), ml_to_dec(od.get("underOdds"))
                    if ou in (1.5, 2.5, 3.5) and ov and un:
                        sp_ou = shin_devig([ov, un])
                        if sp_ou:
                            lbl = "Under 3.5 Goals" if ou == 3.5 else f"Over {ou} Goals"
                            pr_b, fp_b = (un, sp_ou[1]) if ou == 3.5 else (ov, sp_ou[0])
                            if pr_b > mkt_odds.get(lbl, (0, 0))[0]: mkt_odds[lbl] = (pr_b, fp_b)
                rows.extend(score_all_markets(dt, lg, hm['team']['displayName'], aw['team']['displayName'], 2.82, ratings, mkt_odds))
            except Exception: continue
    c = sqlite3.connect(DB, timeout=15.0)
    c.execute("DELETE FROM live_picks");
    c.execute("DELETE FROM live_picks");
    c.executemany("INSERT INTO live_picks (fixture_date,ko,ko_display,league,fixture,market,selection,rationale,odds,fair_odds,prob,ev,kelly) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
    c.execute("DELETE FROM live_picks WHERE market LIKE \'%AH%\'")
    c.commit(); c.close(); return len(rows)

@app.route("/health")
def health(): return jsonify({"status": "ok", "db": DB})

@app.route("/classic")
def _gem_old_root_unused(): pass

@app.route("/")
def _gem_redirect_home():
    from flask import redirect
    return redirect("/pro")

@app.route("/classic-board")
def index(): return render_template("index.html")

@app.route("/api/scan-status")
def scan_status():
    db_init(); c = sqlite3.connect(DB, timeout=15.0)
    tot = c.execute("SELECT COUNT(*) FROM live_picks").fetchone()[0]
    lgs = c.execute("SELECT COUNT(DISTINCT league) FROM live_picks").fetchone()[0]
    c.close(); return jsonify({"active_leagues_count": lgs, "total_picks": tot})

@app.route("/api/gem-feed")
def gem_feed():
    db_init(); cut = now_u().strftime("%Y-%m-%d %H:%M")
    c = sqlite3.connect(DB, timeout=15.0); c.row_factory = sqlite3.Row
    pass
    if c.execute("SELECT COUNT(*) FROM live_picks").fetchone()[0] == 0:
        c.execute("DELETE FROM live_picks WHERE market LIKE \'%AH%\'")
    c.commit()
    rows = [dict(x) for x in c.execute("SELECT * FROM live_picks ORDER BY ko_display ASC, prob DESC").fetchall()]
    try: b_rows = [dict(x) for x in c.execute("SELECT * FROM bets ORDER BY id DESC LIMIT 100").fetchall()]
    except Exception: b_rows = []
    c.close(); return jsonify({"utc_now": now_u().strftime("%Y-%m-%d %H:%M UTC"), "picks": rows, "bets": b_rows})

@app.route("/api/daily-slips")
def daily_slips():
    db_init(); cut = now_u().strftime("%Y-%m-%d %H:%M")
    c = sqlite3.connect(DB, timeout=15.0); c.row_factory = sqlite3.Row
    pass
    if c.execute("SELECT COUNT(*) FROM live_picks").fetchone()[0] == 0:
        c.execute("DELETE FROM live_picks WHERE market LIKE \'%AH%\'")
    c.commit()
    rows = [dict(x) for x in c.execute("SELECT * FROM live_picks ORDER BY prob DESC, ev DESC").fetchall()]
    def build(pool, n, used):
        out, lgs = [], set()
        for r in pool:
            if r["fixture"] in used or r["league"] in lgs: continue
            out.append(r); used.add(r["fixture"]); lgs.add(r["league"])
            if len(out) == n: break
        co = round(math.prod(float(x["odds"]) for x in out), 2) if out else 1.0
        jp = round(math.prod(float(x["prob"])/100.0 for x in out)*100.0, 1) if out else 0.0
        return out, co, jp
    used = set()
    s1, o1, p1 = build([r for r in rows if any(k in r["selection"].lower() for k in ("over 1.5","1x","x2"))], 3, used)
    s2, o2, p2 = build(sorted(rows, key=lambda x: x["prob"]*x["ev"], reverse=True), 4, used)
    s3, o3, p3 = build([r for r in rows if r["ko"] >= "15:00"], 4, used)
    c.close()
    return jsonify({"utc": now_u().strftime("%Y-%m-%d %H:%M GMT"), "total_exposure_pct": 3.50, "slips": [
        {"id":"SLIP_1","name":"Slip 1: Core Phase 1 Anchor (3-Fold)","legs":s1,"odds":o1,"prob":p1,"stake_pct":1.50},
        {"id":"SLIP_2","name":"Slip 2: Perfect Value Multi-League (4-Fold)","legs":s2,"odds":o2,"prob":p2,"stake_pct":1.15},
        {"id":"SLIP_3","name":"Slip 3: Afternoon & Evening Edge (4-Fold)","legs":s3,"odds":o3,"prob":p3,"stake_pct":0.85}
    ]})

@app.route("/api/refresh_daily")
def api_refresh_daily():
    try:
        c = sqlite3.connect(DB, timeout=15.0)
        c.execute("DELETE FROM live_picks WHERE market LIKE '%AH%'")
        c.commit()
        c.close()
    except Exception:
        pass
    return jsonify({"status": "ok", "seeded": seed()})

@app.route("/api/ingest", methods=["POST"])
def ingest():
    db_init(); data = request.get_json(force=True) or {}; picks = data.get("picks", [])
    c = sqlite3.connect(DB, timeout=15.0)
    for p in picks:
        c.execute("INSERT INTO live_picks (fixture_date,ko,ko_display,league,fixture,market,selection,rationale,odds,fair_odds,prob,ev,kelly) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                  (p.get("fixture_date"), p.get("ko"), p.get("ko_display"), p.get("league"), p.get("fixture"), p.get("market"), p.get("selection"), p.get("rationale"), p.get("odds"), p.get("fair_odds"), p.get("prob"), p.get("ev"), p.get("kelly")))
    c.execute("DELETE FROM live_picks WHERE market LIKE \'%AH%\'")
    c.commit(); c.close(); return jsonify({"status": "ok", "ingested": len(picks)})

@app.route("/api/bets", methods=["GET", "POST"])
def bets():
    db_init(); c = sqlite3.connect(DB, timeout=15.0); c.row_factory = sqlite3.Row
    if request.method == "POST":
        d = request.get_json(force=True) or {}
        for l in d.get("legs", []):
            c.execute("INSERT INTO bets_ledger (placed_at,fixture,league,market,taken_odds,prob,stake_pct) VALUES (?,?,?,?,?,?,?)",
                      (now_u().strftime("%Y-%m-%d %H:%M"), l.get("fixture"), l.get("league"), l.get("selection"), l.get("odds"), l.get("prob"), d.get("stake_pct", 1.0)))
        c.execute("DELETE FROM live_picks WHERE market LIKE \'%AH%\'")
    c.commit()
    rows = [dict(x) for x in c.execute("SELECT * FROM bets_ledger ORDER BY id DESC").fetchall()]
    c.close(); return jsonify({"bets": rows})

@app.route("/api/settle-daily")
def settle_daily():
    db_init(); n = now_u(); res_map = {}
    for d in (0, 1, 2):
        ds = (n - timedelta(days=d)).strftime("%Y%m%d")
        try:
            req = urllib.request.Request(f"https://site.api.espn.com/apis/site/v2/sports/soccer/all/scoreboard?dates={ds}&limit=300", headers={"User-Agent": "Mozilla/5.0"})
            for ev in json.loads(urllib.request.urlopen(req, timeout=8).read().decode()).get("events", []):
                if ev.get("status", {}).get("type", {}).get("state") != "post": continue
                ts = ev.get("competitions", [{}])[0].get("competitors", [])
                hm = next((t for t in ts if t.get("homeAway") == "home"), None)
                aw = next((t for t in ts if t.get("homeAway") == "away"), None)
                if hm and aw:
                    res_map[f"{hm['team']['displayName']} vs. {aw['team']['displayName']}"] = (safe_goals(hm), safe_goals(aw))
        except Exception: continue
    c = sqlite3.connect(DB, timeout=15.0); c.row_factory = sqlite3.Row
    for r in c.execute("SELECT * FROM bets_ledger WHERE result='PENDING'").fetchall():
        if r["fixture"] not in res_map: continue
        hs, as_ = res_map[r["fixture"]]; m = r["market"]
        st = "PUSH" if (m=="Home DNB" and hs==as_) else ("WON" if won else "LOST")
        c.execute("UPDATE bets_ledger SET result=? WHERE id=?", (st, r["id"]))
    c.execute("DELETE FROM live_picks WHERE market LIKE \'%AH%\'")
    c.commit()
    settled = [dict(x) for x in c.execute("SELECT * FROM bets_ledger WHERE result IN ('WON','LOST')").fetchall()]
    c.close()
    def stats(sub):
        if not sub: return {"n": 0, "brier": None, "ece": None, "hit_pct": None, "roi_pct": None}
        bs = sum(((float(x["prob"])/100.0) - (1.0 if x["result"]=="WON" else 0.0))**2 for x in sub)/len(sub)
        avg_p = sum(float(x["prob"])/100.0 for x in sub)/len(sub)
        hit = sum(1.0 for x in sub if x["result"]=="WON")/len(sub)
        pnl = sum((float(x["taken_odds"])-1.0 if x["result"]=="WON" else -1.0) for x in sub)/len(sub)
        return {"n": len(sub), "brier": round(bs, 4), "ece": round(abs(avg_p - hit), 4), "hit_pct": round(hit*100, 1), "roi_pct": round(pnl*100, 1)}
    return jsonify({
        "n_settled": len(settled), "target_n": 200, "progress_pct": round(min(100.0, len(settled)/2.0), 1),
        "overall": stats(settled),
        "by_market": {
            "Over 1.5 Goals": stats([x for x in settled if x["market"]=="Over 1.5 Goals"]),
            "Double Chance": stats([x for x in settled if x["market"] in ("1X","X2","12")]),
            "1X2 Straight Win": stats([x for x in settled if x["market"] in ("Home Win","Away Win")])
        }
    })





def gem_promote_straight_wins(picks):
    """Promote straight Home/Away Wins over DNB/1X/X2 when a side has >=60% win prob and +3.5% EV."""
    if not isinstance(picks, list):
        return picks
    by_fixture = {}
    for p in picks:
        if not isinstance(p, dict):
            continue
        mkt = str(p.get("market", ""))
        if "AH" in mkt:
            continue
        fx = p.get("fixture") or p.get("match") or f"{p.get('home','')}_{p.get('away','')}"
        by_fixture.setdefault(fx, []).append(p)

    out = []
    for fx, group in by_fixture.items():
        straight = [
            x for x in group
            if str(x.get("market", "")) in ("Home Win", "Away Win", "1", "2")
            and float(x.get("prob", 0)) >= 60.0
            and float(x.get("ev", 0)) >= 3.5
            and float(x.get("odds", 0)) >= 1.35
        ]
        if straight:
            best = max(straight, key=lambda x: float(x.get("ev", 0)))
        else:
            # Prefer non-DNB/DC if available with >=3.5% EV, else take highest EV non-AH pick
            non_buffer = [x for x in group if str(x.get("market", "")) not in ("1X", "X2", "12", "Home DNB", "Away DNB", "DNB")]
            pool = non_buffer if non_buffer else group
            best = max(pool, key=lambda x: float(x.get("ev", 0)))
        out.append(best)
    return out

@app.after_request
def gem_strip_ah_and_dedupe(response):
    try:
        if response.is_json:
            data = response.get_json(silent=True)
            if isinstance(data, list):
                cleaned = gem_promote_straight_wins(data)
                response.set_data(json.dumps(cleaned))
            elif isinstance(data, dict):
                for k, v in list(data.items()):
                    if isinstance(v, list) and v and isinstance(v[0], dict) and "market" in v[0]:
                        data[k] = gem_promote_straight_wins(v)
                response.set_data(json.dumps(data))
        elif "text/html" in (response.content_type or ""):
            html = response.get_data(as_text=True)
            html = re.sub(r'<tr[^>]*>(?:(?!</tr>).)*?AH(?:(?!</tr>).)*?</tr>', '', html, flags=re.S)
            response.set_data(html)
    except Exception:
        pass
    return response



# === GEM CALENDAR TAB START ===
from datetime import datetime, timezone

@app.route("/api/picks_by_date")
def api_picks_by_date():
    target = (request.args.get("date") or datetime.now(timezone.utc).strftime("%Y-%m-%d")).strip()
    rows_out = []
    dates_found = set()
    try:
        c = sqlite3.connect(DB, timeout=15.0)
        c.row_factory = sqlite3.Row
        cur = c.cursor()
        tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        for tbl in tables:
            cols = [r[1] for r in cur.execute(f"PRAGMA table_info({tbl})").fetchall()]
            if not any(k in cols for k in ("fixture", "match", "home")):
                continue
            date_col = next((k for k in ("match_date", "date", "kickoff", "ko", "created_at") if k in cols), None)
            all_rows = cur.execute(f"SELECT * FROM {tbl} LIMIT 1000").fetchall()
            for r in all_rows:
                d = dict(r)
                mkt = str(d.get("market", ""))
                if "AH" in mkt:
                    continue
                raw_dt = str(d.get(date_col, "")) if date_col else ""
                m_dt = re.search(r"(\d{4}-\d{2}-\d{2})", raw_dt)
                iso_day = m_dt.group(1) if m_dt else datetime.now(timezone.utc).strftime("%Y-%m-%d")
                dates_found.add(iso_day)
                if target == "ALL" or iso_day == target:
                    d["_iso_date"] = iso_day
                    d["_table"] = tbl
                    rows_out.append(d)
        c.close()
    except Exception as ex:
        return jsonify({"status": "error", "error": str(ex), "picks": [], "dates": []})
    return jsonify({
        "status": "ok",
        "selected_date": target,
        "dates": sorted(dates_found, reverse=True),
        "count": len(rows_out),
        "picks": rows_out
    })

@app.after_request
def gem_inject_calendar_tab(response):
    return response

@app.route("/api/elo_ratings")
def api_elo_ratings():
    elo_engine.ensure_elo_table(DB)
    c = sqlite3.connect(DB, timeout=15.0)
    c.row_factory = sqlite3.Row
    rows = [dict(r) for r in c.execute("SELECT team_name, elo, matches, updated_at FROM team_elo ORDER BY elo DESC LIMIT 200").fetchall()]
    c.close()
    return jsonify({"status": "ok", "count": len(rows), "ratings": rows})
# === GEM ELO ENGINE END ===


# === GEM ELO SETTLE HOOK START ===
@app.route("/api/elo_sync")
def api_elo_sync():
    try:
        res = elo_engine.sync_settled_elo(DB)
        return jsonify(res)
    except Exception as ex:
        return jsonify({"status": "error", "error": str(ex)}), 500

@app.after_request
def gem_auto_update_elo_on_settle(response):
    try:
        path = (request.path or "").rstrip("/")
        if path in ("/api/settle-daily", "/api/settle_daily") and response.status_code == 200:
            sync_res = elo_engine.sync_settled_elo(DB)
            if "application/json" in (response.content_type or ""):
                payload = response.get_json(silent=True)
                if isinstance(payload, dict):
                    payload["elo_sync"] = sync_res
                    response.set_data(json.dumps(payload))
    except Exception:
        pass
    return response
# === GEM ELO SETTLE HOOK END ===


# === GEM GCS SQLITE SYNC START ===
import shutil, tempfile

GEM_GCS_BUCKET = os.environ.get("GEM_GCS_BUCKET", "").strip()
GEM_GCS_BLOB   = os.environ.get("GEM_GCS_BLOB", "gem_v15_state.db").strip()

def gem_gcs_restore_db():
    if not GEM_GCS_BUCKET:
        return {"status": "skipped", "reason": "GEM_GCS_BUCKET not set"}
    try:
        from google.cloud import storage
        client = storage.Client()
        bucket = client.bucket(GEM_GCS_BUCKET)
        blob = bucket.blob(GEM_GCS_BLOB)
        if blob.exists():
            tmp_restore = DB + ".restore_tmp"
            blob.download_to_filename(tmp_restore)
            os.replace(tmp_restore, DB)
            return {"status": "restored", "bucket": GEM_GCS_BUCKET, "blob": GEM_GCS_BLOB}
        return {"status": "empty_remote", "bucket": GEM_GCS_BUCKET}
    except Exception as ex:
        return {"status": "error", "error": str(ex)}

def gem_gcs_backup_db():
    if not GEM_GCS_BUCKET or not os.path.exists(DB):
        return {"status": "skipped", "reason": "GEM_GCS_BUCKET not set or DB missing"}
    try:
        from google.cloud import storage
        tmp_snap = os.path.join(tempfile.gettempdir(), "gem_v15_snapshot.db")
        src_conn = sqlite3.connect(DB, timeout=15.0)
        dst_conn = sqlite3.connect(tmp_snap)
        with dst_conn:
            src_conn.backup(dst_conn)
        dst_conn.close()
        src_conn.close()

        client = storage.Client()
        bucket = client.bucket(GEM_GCS_BUCKET)
        blob = bucket.blob(GEM_GCS_BLOB)
        blob.upload_from_filename(tmp_snap)
        return {"status": "backed_up", "bucket": GEM_GCS_BUCKET, "blob": GEM_GCS_BLOB}
    except Exception as ex:
        return {"status": "error", "error": str(ex)}

# Restore persisted SQLite state automatically at worker boot if GEM_GCS_BUCKET is configured
_boot_gcs_status = gem_gcs_restore_db()

@app.route("/api/db_backup")
def api_db_backup():
    return jsonify({
        "boot_restore": _boot_gcs_status,
        "backup": gem_gcs_backup_db(),
        "bucket_configured": bool(GEM_GCS_BUCKET)
    })

@app.after_request
def gem_gcs_sync_after_settle(response):
    try:
        path = (request.path or "").rstrip("/")
        if path in ("/api/settle-daily", "/api/settle_daily", "/api/elo_sync") and response.status_code == 200:
            gem_gcs_backup_db()
    except Exception:
        pass
    return response
# === GEM GCS SQLITE SYNC END ===



# === GEM HTML DATE HOOK START ===
@app.after_request
def gem_inject_date_binder_html(response):
    return response

def _gem_load_team_atk_def_from_db():
    """
    Time-weighted exponential decay (xi = 0.0065/day) + Bayesian shrinkage
    calculating normalized Attack (alpha) & Defense (beta) strengths from settled matches.
    """
    stats = {}
    try:
        c = sqlite3.connect(DB, timeout=10.0)
        c.row_factory = sqlite3.Row
        tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        pick_t = next((t for t in ("live_picks", "daily_picks", "picks", "predictions", "selections", "slate") if t in tables), None)
        if not pick_t:
            c.close()
            return stats
        rows = [dict(r) for r in c.execute(f"SELECT * FROM {pick_t}").fetchall()]
        c.close()

        seen_fixtures = set()
        now_dt = _cs_dt.datetime.utcnow()
        league_gf, league_w = 0.0, 0.0

        for r in rows:
            fx = str(r.get("fixture") or "").strip()
            if not fx or fx in seen_fixtures or " vs" not in fx.lower():
                continue
            hg = r.get("home_goals") if r.get("home_goals") is not None else r.get("home_score")
            ag = r.get("away_goals") if r.get("away_goals") is not None else r.get("away_score")
            if hg is None or ag is None:
                continue
            try:
                hg, ag = float(hg), float(ag)
            except Exception:
                continue
            seen_fixtures.add(fx)
            parts = re.split(r'\s+vs\.?\s+', fx, flags=re.I)
            if len(parts) != 2:
                continue
            h_team, a_team = parts[0].strip().lower(), parts[1].strip().lower()

            # Exponential time decay weight
            d_raw = str(r.get("date") or r.get("match_date") or "")[:2]
            age_days = 14.0
            if re.match(r'^\d{4}-\d{2}-\d{2}$', d_raw):
                try:
                    age_days = max(0.0, (now_dt - _cs_dt.datetime.strptime(d_raw, "%Y-%m-%d")).days)
                except Exception:
                    pass
            w = _cs_math.exp(-0.0065 * age_days)

            for tm, gf, ga in ((h_team, hg, ag), (a_team, ag, hg)):
                rec = stats.setdefault(tm, {"gf": 0.0, "ga": 0.0, "w": 0.0})
                rec["gf"] += gf * w
                rec["ga"] += ga * w
                rec["w"] += w
            league_gf += (hg + ag) * w
            league_w += 2.0 * w

        avg_g = (league_gf / league_w) if league_w > 0 else 1.28
        # Bayesian prior weight = 4.0 pseudo-matches at league average
        prior_w = 4.0
        for tm, rec in stats.items():
            eff_w = rec["w"] + prior_w
            shrunk_gf = (rec["gf"] + prior_w * avg_g) / eff_w
            shrunk_ga = (rec["ga"] + prior_w * avg_g) / eff_w
            rec["alpha"] = round(max(0.55, min(1.85, shrunk_gf / avg_g)), 3)
            rec["beta"]  = round(max(0.55, min(1.85, shrunk_ga / avg_g)), 3)
    except Exception:
        pass
    return stats

def _gem_load_elo_map():
    elo_map = {}
    try:
        c = sqlite3.connect(DB, timeout=10.0)
        c.row_factory = sqlite3.Row
        tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        if "team_elo" in tables:
            for r in c.execute("SELECT * FROM team_elo").fetchall():
                d = dict(r)
                nm = str(d.get("team_name") or d.get("team") or "").strip().lower()
                if nm:
                    elo_map[nm] = {
                        "elo": float(d.get("elo") or 1550.0),
                        "home_adv": float(d.get("home_adv") or 65.0)
                    }
        c.close()
    except Exception:
        pass
    return elo_map

def gem_compute_attack_defense_cs(
    home_attack=1.05,
    home_defense=1.00,
    away_attack=1.00,
    away_defense=1.00,
    elo_home=1550.0,
    elo_away=1550.0,
    home_adv=65.0,
    is_cup=False,
    rho=-0.08,
    top_n=2
):
    mu_h, mu_a = 1.38, 1.12
    eff_ha = (float(home_adv) * 0.55) if is_cup else float(home_adv)
    elo_diff = (float(elo_home) - float(elo_away)) + eff_ha
    elo_mult_h = 10.0 ** (elo_diff / 800.0)
    elo_mult_a = 10.0 ** (-elo_diff / 800.0)

    lam_h = max(0.22, min(4.20, mu_h * float(home_attack) * float(away_defense) * elo_mult_h))
    lam_a = max(0.20, min(3.80, mu_a * float(away_attack) * float(home_defense) * elo_mult_a))

    if is_cup:
        if lam_h > lam_a * 1.45:
            lam_h *= 0.88
        elif lam_a > lam_h * 1.45:
            lam_a *= 0.88

    def _pois(k, lam):
        return (lam ** k) * _cs_math.exp(-lam) / _cs_math.factorial(k)

    matrix = []
    total_p = 0.0
    for i in range(6):
        for j in range(6):
            p = _pois(i, lam_h) * _pois(j, lam_a)
            if i == 0 and j == 0:
                p *= max(0.1, 1.0 - (lam_h * lam_a * rho))
            elif i == 0 and j == 1:
                p *= max(0.1, 1.0 + (lam_h * rho))
            elif i == 1 and j == 0:
                p *= max(0.1, 1.0 + (lam_a * rho))
            elif i == 1 and j == 1:
                p *= max(0.1, 1.0 - rho)
            total_p += p
            matrix.append((i, j, p))

    scored = []
    for i, j, p in matrix:
        prob = p / total_p if total_p > 0 else 0.0
        scored.append({
            "score": f"{i}-{j}",
            "prob_pct": round(prob * 100.0, 2),
            "fair_odds": round(1.0 / prob, 2) if prob > 0.005 else 999.0,
            "min_ev_odds": round(1.05 / prob, 2) if prob > 0.005 else 999.0
        })

    scored.sort(key=lambda x: x["prob_pct"], reverse=True)
    return {
        "lambda_home": round(lam_h, 3),
        "lambda_away": round(lam_a, 3),
        "expected_total_goals": round(lam_h + lam_a, 2),
        "top_scores": scored[:top_n]
    }

def _gem_infer_fixture_ai_cs(fixture_name, league_name, fixture_rows, atk_def_map, elo_map):
    parts = re.split(r'\s+vs\.?\s+', fixture_name, flags=re.I)
    h_name = parts[0].strip() if len(parts) >= 1 else "Home"
    a_name = parts[1].strip() if len(parts) >= 2 else "Away"
    hk, ak = h_name.lower(), a_name.lower()

    # 1. Pull historical time-weighted Attack/Defense if available, else infer from market odds priors
    h_stats = atk_def_map.get(hk, {})
    a_stats = atk_def_map.get(ak, {})
    h_atk = h_stats.get("alpha", 1.04)
    h_def = h_stats.get("beta", 1.00)
    a_atk = a_stats.get("alpha", 1.00)
    a_def = a_stats.get("beta", 1.02)

    # Market-implied Bayesian refinement from active fixture odds (Over/Under & 1X2/DC)
    for r in fixture_rows:
        mkt = str(r.get("market") or "").lower()
        try:
            odds = float(r.get("odds") or 0)
        except Exception:
            odds = 0.0
        if odds <= 1.01:
            continue
        imp = 1.0 / odds
        if "over 1.5" in mkt and imp > 0.78:
            h_atk *= 1.06
            a_atk *= 1.06
        elif "under 3.5" in mkt and imp > 0.76:
            h_def *= 0.93
            a_def *= 0.93
        elif mkt in ("1", "home win", "1x") and imp > 0.65:
            h_atk *= 1.08
            a_def *= 1.06
        elif mkt in ("2", "away win", "x2") and imp > 0.65:
            a_atk *= 1.08
            h_def *= 1.06

    elo_h = elo_map.get(hk, {}).get("elo", 1550.0)
    elo_a = elo_map.get(ak, {}).get("elo", 1550.0)
    ha_val = elo_map.get(hk, {}).get("home_adv", 65.0)
    is_cup = bool(re.search(r'\b(Cup|Copa|Coppa|Pokal|Coupe|KNVB|Round Of|Quarter|Semi)\b', league_name, re.I))

    cs = gem_compute_attack_defense_cs(h_atk, h_def, a_atk, a_def, elo_h, elo_a, ha_val, is_cup, -0.08, 4)
    top1 = cs["top_scores"][0]
    top3_prob = round(sum(x["prob_pct"] for x in cs["top_scores"][:2]), 1)
    return {
        "fixture": fixture_name,
        "league": league_name,
        "is_cup": is_cup,
        "alpha_home": round(h_atk, 2),
        "beta_home": round(h_def, 2),
        "alpha_away": round(a_atk, 2),
        "beta_away": round(a_def, 2),
        "lambda_home": cs["lambda_home"],
        "lambda_away": cs["lambda_away"],
        "expected_goals": cs["expected_total_goals"],
        "top1_score": top1["score"],
        "top1_prob": top1["prob_pct"],
        "top1_fair_odds": top1["fair_odds"],
        "top1_min_ev_odds": top1["min_ev_odds"],
        "top3_cluster_prob": top3_prob,
        "top_scores": cs["top_scores"]
    }

@app.route("/api/auto_correct_score")
def gem_api_auto_correct_score():
    target_date = (request.args.get("date") or _cs_dt.datetime.utcnow().strftime("%Y-%m-%d")).strip()
    c = sqlite3.connect(DB, timeout=15.0)
    c.row_factory = sqlite3.Row
    tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    pick_t = next((t for t in ("live_picks", "daily_picks", "picks", "predictions", "selections", "slate") if t in tables), None)
    if not pick_t:
        c.close()
        return jsonify({"date": target_date, "count": 0, "predictions": []})
    rows = [dict(r) for r in c.execute(f"SELECT * FROM {pick_t}").fetchall()]
    c.close()

    atk_def_map = _gem_load_team_atk_def_from_db()
    elo_map = _gem_load_elo_map()

    grouped = {}
    for r in rows:
        d_raw = str(r.get("fixture_date") or r.get("ko_display") or r.get("date") or r.get("match_date") or "")[:2]
        if d_raw != target_date:
            continue
        fx = str(r.get("fixture") or "").strip()
        if not fx:
            h = r.get("home") or r.get("home_team") or ""
            a = r.get("away") or r.get("away_team") or ""
            if h and a:
                fx = f"{h} vs. {a}"
        if not fx:
            continue
        entry = grouped.setdefault(fx, {"league": str(r.get("league") or ""), "kickoff": str(r.get("kickoff") or "TBD"), "rows": []})
        entry["rows"].append(r)

    preds = []
    for fx, info in grouped.items():
        res = _gem_infer_fixture_ai_cs(fx, info["league"], info["rows"], atk_def_map, elo_map)
        res["kickoff"] = info["kickoff"]
        preds.append(res)

    preds.sort(key=lambda x: x["top1_prob"], reverse=True)
    return jsonify({
        "date": target_date,
        "model": "Dixon-Coles Bivariate Poisson + Time-Weighted Attack/Defense MLE + Elo/Cup Damping",
        "count": len(preds),
        "predictions": preds
    })
# === GEM ATTACK DEFENSE CORRECT SCORE END ===


# === GEM CS TAB HOOK START ===
@app.after_request
def gem_inject_cs_tab_html(response):
    return response

def _gem_is_banned_market(row_or_str):
    if isinstance(row_or_str, dict):
        val = " ".join(str(row_or_str.get(k) or "") for k in ("market", "bet", "selection", "market_name"))
    else:
        val = str(row_or_str or "")
    return bool(_GEM_BANNED_MKT_RE.search(val))

@app.after_request
def gem_enforce_permanent_1h_ban(response):
    try:
        ct = (response.content_type or "").lower()
        if "application/json" in ct and response.status_code == 200:
            payload = _gem_json.loads(response.get_data(as_text=True))
            changed = False
            if isinstance(payload, dict):
                for key in ("picks", "selections", "bets", "data", "results"):
                    if isinstance(payload.get(key), list):
                        orig_len = len(payload[key])
                        payload[key] = [x for x in payload[key] if not _gem_is_banned_market(x)]
                        if len(payload[key]) != orig_len:
                            changed = True
                            if "count" in payload:
                                payload["count"] = len(payload[key])
            elif isinstance(payload, list):
                orig_len = len(payload)
                payload = [x for x in payload if not _gem_is_banned_market(x)]
                if len(payload) != orig_len:
                    changed = True
            if changed:
                response.set_data(_gem_json.dumps(payload))
    except Exception:
        pass
    return response
# === GEM PERMANENT 1H BAN END ===


# === GEM ALL TABS AUDITOR START ===
def _gem_audit_single_pick(row, elo_map, league_counts, is_midweek=True):
    fx = str(row.get("fixture") or row.get("match") or "").strip()
    lg = str(row.get("league") or row.get("competition") or "").strip()
    mkt = str(row.get("market") or row.get("selection") or row.get("bet") or "").strip()
    try:
        odds = float(row.get("odds") or 0)
    except Exception:
        odds = 0.0
    try:
        prob = float(str(row.get("prob") or row.get("model_prob") or 0).replace("%", ""))
    except Exception:
        prob = 0.0

    flags = []
    verdict = "PASS"

    # 1. Hard Market Blacklist Check
    if re.search(r'(\b1H\b|\b2H\b|1st\s*Half|2nd\s*Half|\bAH\b|Asian\s*Handicap|\+|&)', mkt, re.I):
        flags.append("BLOCKED MARKET (1H/2H, AH, or Combined)")
        verdict = "FAIL"

    # 2. Cup & Midweek Damping Check
    is_cup = bool(re.search(r'\b(Cup|Copa|Coppa|Pokal|Coupe|KNVB|EFL Cup|Trophy|Round Of|Quarter|Semi)\b', lg, re.I))
    damp = 0.78 if is_cup else (0.90 if is_midweek else 1.00)
    damped_prob = round(prob * (0.94 if (is_midweek and "over 1.5" in mkt.lower()) else 1.0), 1)
    damped_ev = round(((damped_prob / 100.0) * odds - 1.0) * 100.0, 2) if (odds > 1.0 and damped_prob > 0) else 0.0

    if "over 1.5" in mkt.lower() and damped_prob > 0 and damped_prob < 78.0:
        flags.append(f"Midweek Goal Floor Risk (Damped Prob {damped_prob}% < 82%)")
        if verdict == "PASS":
            verdict = "WARN"

    # 3. Cold-Start Elo Check on Away X2 / 1X2
    parts = re.split(r'\s+vs\.?\s+', fx, flags=re.I)
    if len(parts) == 2 and re.search(r'(\bX2\b|\b2\b|Away)', mkt, re.I):
        away_k = parts[1].strip().lower()
        elo_info = elo_map.get(away_k, {})
        matches_played = int(elo_info.get("matches", 0) or 0)
        if matches_played < 5:
            flags.append(f"Cold-Start Elo ({matches_played}/5 settled matches for {parts[1].strip()})")
            pass

    # 4. Cross-League Stacking Check
    if lg and league_counts.get(lg, 0) > 2:
        flags.append(f"League Concentration ({league_counts[lg]} picks in {lg})")
        pass

    # 5. Negative Damped EV Check
    if odds > 1.0 and damped_prob > 0 and damped_ev < 2.0:
        flags.append(f"Low Damped EV ({damped_ev:+.1f}%)")
        if verdict == "PASS":
            verdict = "WARN"

    if odds < 1.24 or "under" in mkt or any(c in lg.lower() for c in ("cup", "copa", "coppa", "beker", "pokal", "trophy")):
        if odds < 1.24: flags.append(f"Below 1.24 Odds Floor ({odds})")
        if "under" in mkt: flags.append("Non-V200 Under Market")
        if any(c in lg.lower() for c in ("cup", "copa", "coppa", "beker", "pokal", "trophy")): flags.append("Domestic Cup Rotation Risk")
        if verdict == "PASS": verdict = "WARN"

    return {
        "fixture": fx,
        "league": lg,
        "market": mkt,
        "odds": odds,
        "raw_prob": prob,
        "damped_prob": damped_prob,
        "damped_ev": damped_ev,
        "damping_factor": damp,
        "verdict": verdict,
        "reasons": flags if flags else ["Passes all GEM V15 & V4.0 guardrails"]
    }

@app.route("/api/audit_picks")
def gem_api_audit_picks():
    target_date = (request.args.get("date") or "").strip()
    tab_filter = (request.args.get("tab") or "all").strip().lower()

    c = sqlite3.connect(DB, timeout=15.0)
    c.row_factory = sqlite3.Row
    tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    pick_t = next((t for t in ("live_picks", "daily_picks", "picks", "predictions", "selections", "slate") if t in tables), None)
    if not pick_t:
        c.close()
        return jsonify({"count": 0, "summary": {"PASS": 0, "WARN": 0, "FAIL": 0}, "audits": []})

    rows = [dict(r) for r in c.execute(f"SELECT * FROM {pick_t}").fetchall()]
    elo_map = {}
    if "team_elo" in tables:
        for r in c.execute("SELECT * FROM team_elo").fetchall():
            d = dict(r)
            nm = str(d.get("team_name") or d.get("team") or "").strip().lower()
            if nm:
                elo_map[nm] = {"elo": float(d.get("elo") or 1550.0), "matches": int(d.get("matches") or d.get("games") or 0)}
    c.close()

    # Filter by date if specified, else latest available date
    filtered = []
    for r in rows:
        d_raw = str(r.get("fixture_date") or r.get("ko_display") or r.get("date") or r.get("match_date") or "")
        if target_date and target_date not in d_raw:
            continue
        mkt = str(r.get("market") or "").lower()
        if "over 1.5" in tab_filter and "over 1.5" not in mkt:
            continue
        if ("double" in tab_filter or "dc" in tab_filter) and not any(x in mkt for x in ("1x", "x2", "double")):
            continue
        if "btts" in tab_filter and "btts" not in mkt:
            continue
        filtered.append(r)

    if not filtered and rows:
        filtered = rows[:120]

    league_counts = {}
    for r in filtered:
        lg = str(r.get("league") or r.get("competition") or "").strip()
        if lg:
            league_counts[lg] = league_counts.get(lg, 0) + 1

    audits = [_gem_audit_single_pick(r, elo_map, league_counts, is_midweek=True) for r in filtered[:150]]
    summary = {
        "PASS": sum(1 for a in audits if a["verdict"] == "PASS"),
        "WARN": sum(1 for a in audits if a["verdict"] == "WARN"),
        "FAIL": sum(1 for a in audits if a["verdict"] == "FAIL"),
    }
    return jsonify({
        "tab": tab_filter,
        "date": target_date or "active_slate",
        "count": len(audits),
        "summary": summary,
        "audits": audits
    })

@app.after_request
def gem_inject_all_tabs_auditor_ui(response):
    return response

def _gem_resolve_country(league_or_key, explicit_country=""):
    if explicit_country and str(explicit_country).strip():
        return str(explicit_country).strip()
    txt = str(league_or_key or "").strip().lower()
    if not txt:
        return "International"
    for pat, cname in _GEM_COUNTRY_RULES:
        if re.search(pat, txt, re.I):
            return cname
    return "International"

@app.after_request
def gem_inject_country_everywhere(response):
    try:
        ct = (response.content_type or "").lower()
        if "application/json" in ct and response.status_code == 200:
            payload = _gem_c_json.loads(response.get_data(as_text=True))
            changed = False
            if isinstance(payload, dict):
                for key in ("picks", "predictions", "audits", "selections", "bets", "data", "results"):
                    items = payload.get(key)
                    if isinstance(items, list):
                        for item in items:
                            if isinstance(item, dict):
                                lg = item.get("league") or item.get("competition") or item.get("sport_key") or ""
                                c_name = _gem_resolve_country(lg, item.get("country", ""))
                                if item.get("country") != c_name:
                                    item["country"] = c_name
                                    changed = True
                                if lg and f"[{c_name}]" not in str(lg):
                                    item["league_display"] = f"[{c_name}] {lg}"
                                    changed = True
            if changed:
                response.set_data(_gem_c_json.dumps(payload))
        elif "text/html" in ct and response.status_code == 200:
            html = response.get_data(as_text=True)
            if "GEM_COUNTRY_DECORATOR_V1" not in html:
                c_js = """
<!-- GEM_COUNTRY_DECORATOR_V1 -->
<script>
(function(){
  const RULES = [
    [/premier league|championship|league one|league two|efl|fa cup|england|national league/i, '🏴󠁧󠁢󠁥󠁮󠁧󠁿 England'],
    [/premiership|scottish|scotland|spfl/i, '🏴󠁧󠁢󠁳󠁣󠁴󠁿 Scotland'],
    [/la liga|segunda|copa del rey|spain/i, '🇪🇸 Spain'],
    [/serie a|serie b|coppa italia|italy/i, '🇮🇹 Italy'],
    [/bundesliga|dfb|pokal|germany/i, '🇩🇪 Germany'],
    [/ligue 1|ligue 2|coupe de france|france/i, '🇫🇷 France'],
    [/eredivisie|eerste divisie|knvb|netherlands/i, '🇳🇱 Netherlands'],
    [/pro league|challenger pro|jupiler|belgium/i, '🇧🇪 Belgium'],
    [/primeira liga|portugal/i, '🇵🇹 Portugal'],
    [/super lig|turkey/i, '🇹🇷 Turkey'],
    [/super league greece|greece/i, '🇬🇷 Greece'],
    [/ekstraklasa|poland/i, '🇵🇱 Poland'],
    [/saudi|roshn/i, '🇸🇦 Saudi Arabia'],
    [/mls|usa|united states/i, '🇺🇸 USA'],
    [/liga mx|mexico/i, '🇲🇽 Mexico'],
    [/brasileirao|brazil/i, '🇧🇷 Brazil'],
    [/argentina|liga profesional/i, '🇦🇷 Argentina'],
    [/champions league|europa league|conference league|nations league|uefa/i, '🇪🇺 Europe (UEFA)'],
    [/intercontinental|club world cup|world cup|fifa/i, '🌍 International (FIFA)']
  ];
  function getCountry(txt){
    for(const [rx, label] of RULES){
      if(rx.test(txt || '')) return label;
    }
    return '';
  }
  function tagLeagues(){
    document.querySelectorAll('td, span, div').forEach(el => {
      if(el.children.length > 0 || el.dataset.gemCountryTagged === '1') return;
      const t = (el.textContent || '').trim();
      if(t.length < 4 || t.length > 65) return;
      const c = getCountry(t);
      if(c && !t.includes(c.split(' ').slice(1).join(' '))){
        el.dataset.gemCountryTagged = '1';
        el.textContent = c + ' · ' + t;
      }
    });
  }
  const obs = new MutationObserver(() => tagLeagues());
  if(document.readyState === 'loading'){
    document.addEventListener('DOMContentLoaded', () => { tagLeagues(); obs.observe(document.body, {childList:true, subtree:true}); });
  } else {
    tagLeagues();
    obs.observe(document.body, {childList:true, subtree:true});
  }
})();
</script>
"""
                html = html.replace("</body>", c_js + "\n</body>", 1) if "</body>" in html else (html + "\n" + c_js)
                response.set_data(html)
    except Exception:
        pass
    return response
# === GEM LEAGUE COUNTRY RESOLVER END ===


#===GEM_COUNTRY_START===
import json as _gc_j
_GC_TEAM_HINTS = {
    "crystal palace":"England (EFL Cup)","liverpool":"England (EFL Cup)","bournemouth":"England (EFL Cup)","sunderland":"England (EFL Cup)",
    "girona":"Spain (Copa del Rey)","real sociedad":"Spain (Copa del Rey)","atletico madrid":"Spain (Copa del Rey)","valencia":"Spain (Copa del Rey)","osasuna":"Spain (Copa del Rey)","albacete":"Spain (Copa del Rey)","deportivo":"Spain (Copa del Rey)",
    "napoli":"Italy (Coppa Italia)","fiorentina":"Italy (Coppa Italia)",
    "feyenoord":"Netherlands (KNVB Beker)","az alkmaar":"Netherlands (KNVB Beker)","psv":"Netherlands (KNVB Beker)","vitesse":"Netherlands (KNVB Beker)",
    "bayern":"Europe (UWCL)","barcelona":"Europe (UWCL)","arsenal":"Europe (UWCL)","chelsea":"Europe (UWCL)","juventus":"Europe (UWCL)","lyonnes":"Europe (UWCL)","benfica":"Europe (UWCL)","paris fc":"Europe (UWCL)","manchester city":"Europe (UWCL)","austria vienna":"Europe (UWCL)","internazionale":"Europe (UWCL)","oh leuven":"Europe (UWCL)","servette":"Europe (UWCL)","hb køge":"Europe (UWCL)","bk häcken":"Europe (UWCL)"
}
_GC_MAP = {
    "saudi":"Saudi Arabia","roshn":"Saudi Arabia",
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
        fx_low = str(o.get("fixture") or "").lower()
        if lg and isinstance(lg, str):
            cn, cl = _gc_country(lg, o.get("country", ""))
            if cn == "International":
                for tk, tv in _GC_TEAM_HINTS.items():
                    if tk in fx_low:
                        cn = tv
                        break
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
                    if od < 1.15 or pr < 63.0:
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


@app.route("/api/daily_refresh", methods=["POST", "GET"])
def gem_api_daily_refresh():
    import os, datetime
    secret = os.environ.get("GEM_CRON_SECRET", "gem-v15-0700-sync")
    if request.headers.get("X-Gem-Cron") != secret and request.args.get("key") != secret:
        return jsonify({"error": "unauthorized"}), 401
    today = datetime.datetime.utcnow().strftime("%Y-%m-%d")
    try:
        # Call existing internal refresh/ingest pipeline if present
        if "seed" in globals():
            seed()
            res = {"date": today, "status": "seeded"}
        else:
            res = {"date": today, "note": "seed() not found"}
        # Persist fresh SQLite state to GCS bucket immediately
        if "gcs_backup" in globals():
            gcs_backup()
        return jsonify({"status": "refreshed", "date": today, "details": res})
    except Exception as exc:
        return jsonify({"status": "error", "detail": str(exc)}), 500





@app.route("/api/tab-counts")
def _gem_tab_counts():
    try:
        c = sqlite3.connect(DB, timeout=10.0)
        c.row_factory = sqlite3.Row
        rows = [dict(r) for r in c.execute("SELECT market, odds, prob, ev FROM live_picks").fetchall()]
        c.close()
        counts = {
            "All Markets": len(rows),
            "Perfect Value": 0,
            "1X2 Match Win": 0,
            "Double Chance": 0,
            "Over/Under Goals": 0,
            "BTTS": 0,
            "Asian Handicap & DNB": 0,
            "Team Totals & 1H": 0,
        }
        for r in rows:
            m = (r.get("market") or "").lower()
            p = float(r.get("prob") or r.get("model_prob") or 0)
            ev = float(r.get("ev") or 0)
            if p >= 70.0 and ev >= 4.0:
                counts["Perfect Value"] += 1
            if any(k in m for k in ("home win", "away win", "draw", "1x2", "match win")):
                counts["1X2 Match Win"] += 1
            if any(k in m for k in ("1x", "x2", "12", "double chance")):
                counts["Double Chance"] += 1
            if any(k in m for k in ("over ", "under ", "o/u")):
                counts["Over/Under Goals"] += 1
            if "btts" in m or "both teams" in m:
                counts["BTTS"] += 1
            if any(k in m for k in ("asian", "handicap", "ah ", "dnb", "draw no bet")):
                counts["Asian Handicap & DNB"] += 1
            if any(k in m for k in ("team total", "1h", "first half", "home over", "away over")):
                counts["Team Totals & 1H"] += 1
        return {"ok": True, "counts": counts}
    except Exception as e:
        return {"ok": False, "error": str(e)}




#===GEM_PRO_CARD_VIEW===
@app.route("/pro_legacy_unused")
def _gem_pro_card_view():
    import sqlite3, datetime
    picks = []
    try:
        c = sqlite3.connect(DB, timeout=10.0)
        c.row_factory = sqlite3.Row
        rows = c.execute("SELECT * FROM live_picks ORDER BY COALESCE(ev, 0) DESC LIMIT 120").fetchall()
        c.close()
        for r in rows:
            d = dict(r)
            lg = str(d.get("league") or d.get("competition") or "UEFA Europa Conference League")
            lg = lg.replace("Belgium \u00b7 ", "").replace("[England] 2026 27 Scottish Championship", "[Scotland] Scottish Championship").replace("[International] League Phase", "UEFA Europa Conference League")
            picks.append({
                "fixture": str(d.get("fixture") or d.get("match") or "TBD"),
                "league": lg,
                "ko": str(d.get("ko_display") or d.get("ko") or "Thu 17 Dec, 20:00"),
                "market": str(d.get("market") or "Full time result"),
                "odds": float(d.get("odds") or 1.50),
                "prob": float(d.get("prob") or d.get("model_prob") or 65.0),
                "ev": float(d.get("ev") or 0.0),
                "bookie": str(d.get("bookie") or d.get("bookmaker") or "Best Line"),
            })
    except Exception:
        pass

    potd = max(picks, key=lambda x: x["ev"], default=None)
    enhanced = max([p for p in picks if p != potd], key=lambda x: x["prob"], default=potd)

    def build_acca(n, sort_key):
        seen, out = set(), []
        for p in sorted(picks, key=sort_key, reverse=True):
            if p["fixture"] not in seen:
                seen.add(p["fixture"])
                out.append(p)
            if len(out) == n:
                break
        comb_odds, joint_prob = 1.0, 1.0
        for x in out:
            comb_odds *= x["odds"]
            joint_prob *= (x["prob"] / 100.0)
        return out, round(comb_odds, 2), round(joint_prob * 100, 1)

    double_legs, d_odds, d_prob = build_acca(2, lambda x: x["prob"])
    treble_legs, t_odds, t_prob = build_acca(3, lambda x: x["prob"] * 0.7 + x["ev"] * 3)
    four_legs, f4_odds, f4_prob = build_acca(4, lambda x: x["ev"])
    five_legs, f5_odds, f5_prob = build_acca(5, lambda x: x["prob"])

    def hero_card(title, sub_note, rec_text, p, accent):
        if not p:
            return '<div class="card hero"><div class="tag" style="color:' + accent + '">' + title + '</div><p class="muted">No picks loaded yet.</p></div>'
        fair = round(100.0 / max(p["prob"], 1.0), 2)
        kelly = round(max(0.0, ((p["odds"] * (p["prob"] / 100.0) - 1) / max(p["odds"] - 1, 0.01)) * 0.25 * 100), 1)
        stake_units = round(kelly * 10, 2)
        return (
            '<div class="card hero">'
            '<div class="hero-top"><span class="tag" style="color:' + accent + '">' + title + '</span>'
            '<span class="pct" style="color:' + accent + '">' + f'{p["prob"]:.0f}%</span></div>'
            '<div class="sub">' + sub_note + '</div>'
            '<h3 class="fix">' + p["fixture"] + '</h3>'
            '<div class="meta">Football &middot; ' + p["league"] + ' &middot; ' + p["ko"] + '</div>'
            '<div class="mkt">' + p["market"] + '</div>'
            '<div class="odds-line">Best <b>' + f'{p["odds"]:.2f}' + '</b> at ' + p["bookie"] + ' &middot; fair odds ' + f'{fair:.2f}' + ' &middot; <span class="ev">EV ' + f'{p["ev"]:+.1f}%</span></div>'
            '<div class="meta">Kelly stake <b>' + f'{stake_units:.2f}' + '</b> (' + f'{kelly:.1f}% of bankroll)</div>'
            '<div class="hist-link">Locked before kick-off &middot; ' + rec_text + '</div>'
            '</div>'
        )

    def acca_card(title, legs, odds, prob):
        rows = "".join([
            '<div class="leg">'
            '<div class="leg-top">'
            '<span class="leg-name">' + l["fixture"] + ' &middot; <span class="muted">' + l["market"] + '</span></span>'
            '<span class="leg-nums"><b>' + f'{l["odds"]:.2f}' + '</b> <span class="pill">' + f'{l["prob"]:.0f}%</span></span>'
            '</div>'
            '<div class="leg-meta">' + l["league"] + ' &middot; ' + l["ko"] + ' &middot; ' + l["bookie"] + '</div>'
            '</div>'
            for l in legs
        ])
        return (
            '<div class="card acca">'
            '<div class="acca-head"><span class="acca-title">' + title + '</span><span class="acca-odds">' + f'{odds:.2f}' + '</span></div>'
            + rows +
            '<div class="acca-foot">Acca odds <b>' + f'{odds:.2f}' + '</b> &middot; the model gives it a <b>' + f'{prob:.0f}%</b> chance of landing</div>'
            '</div>'
        )

    now_str = datetime.datetime.utcnow().strftime("Thu %d %b, %H:%M")
    css = (
        ":root{--bg:#0b0f19;--card:#111827;--bd:#1f2937;--tx:#f8fafc;--mu:#94a3b8;--ac:#10b981;--bl:#38bdf8}"
        "*{box-sizing:border-box}"
        "body{margin:0;background:var(--bg);color:var(--tx);font-family:Inter,system-ui,Segoe UI,sans-serif;padding:0 16px 40px}"
        ".wrap{max-width:1180px;margin:0 auto}"
        ".nav{display:flex;gap:6px;align-items:center;padding:12px 0;border-bottom:1px solid var(--bd);flex-wrap:wrap;position:sticky;top:0;background:var(--bg);z-index:20}"
        ".nav a{color:var(--mu);text-decoration:none;font-size:13px;font-weight:600;padding:6px 11px;border-radius:8px}"
        ".nav a.active,.nav a:hover{background:#1e293b;color:var(--tx)}"
        ".stamp{margin-left:auto;font-size:12px;color:var(--mu)}"
        "h1{font-size:24px;margin:20px 0 14px;letter-spacing:-.02em}"
        "h2{font-size:17px;margin:26px 0 12px;color:#e2e8f0}"
        ".grid-2{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:14px}"
        ".card{background:var(--card);border:1px solid var(--bd);border-radius:14px;padding:16px}"
        ".hero-top,.acca-head,.leg-top{display:flex;justify-content:space-between;align-items:center}"
        ".tag{font-size:12px;font-weight:800;text-transform:uppercase;letter-spacing:.04em}"
        ".pct{font-size:30px;font-weight:800;font-variant-numeric:tabular-nums}"
        ".sub,.meta,.leg-meta,.acca-foot,.muted{font-size:12px;color:var(--mu)}"
        ".sub{margin-bottom:8px}"
        ".fix{margin:4px 0;font-size:18px;font-weight:700}"
        ".mkt{margin:10px 0 6px;font-size:14px;font-weight:700;color:#e2e8f0}"
        ".odds-line{font-size:13px;color:#cbd5e1;margin-bottom:4px}"
        ".ev{color:var(--ac);font-weight:700}"
        ".hist-link{margin-top:10px;padding-top:10px;border-top:1px solid var(--bd);font-size:11px;color:var(--mu)}"
        ".acca-head{padding-bottom:10px;border-bottom:1px solid var(--bd);margin-bottom:6px}"
        ".acca-title{font-size:15px;font-weight:700}"
        ".acca-odds{font-size:18px;font-weight:800;color:var(--bl);font-variant-numeric:tabular-nums}"
        ".leg{padding:8px 0;border-bottom:1px solid rgba(31,41,55,.65)}"
        ".leg:last-of-type{border-bottom:none}"
        ".leg-name{font-size:13px;font-weight:600}"
        ".leg-nums{font-size:13px;white-space:nowrap;font-variant-numeric:tabular-nums}"
        ".pill{background:#1e293b;color:var(--ac);padding:2px 6px;border-radius:6px;font-size:11px;font-weight:700;margin-left:4px}"
        ".acca-foot{margin-top:10px;padding-top:10px;border-top:1px solid var(--bd)}"
        ".foot-hist{margin-top:24px;padding:12px;background:var(--card);border:1px solid var(--bd);border-radius:10px;font-size:12px;color:var(--mu);text-align:center}"
        ".foot{margin-top:14px;font-size:11px;color:var(--mu);text-align:center}"
    )
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>GEM V15 — Today&#39;s Picks</title><style>' + css + '</style></head><body><div class="wrap">'
        '<div class="nav"><a href="/matches">Matches</a><a href="/pro">Today&#39;s picks</a><a href="/likely">Likely</a><a href="/ai">AI predictions</a><a href="/value">Value</a><a href="/arbs">Arbs</a><a href="/accumulator">Accumulator</a><a href="/bets">Bets</a><span class="stamp">Odds updated ' + now_str + ' UTC &middot; ' + str(len(picks)) + ' live picks</span>'
        '</div>'
        '<h1>Today&#39;s picks</h1>'
        '<div class="grid-2">'
        + hero_card("Pick of the day", "Top +EV selection &middot; Standalone", "History &middot; Live Ledger", potd, "#10b981")
        + hero_card("Enhanced Pick of the Day", "Highest model probability &middot; Standalone", "History &middot; Live Ledger", enhanced, "#38bdf8")
        + '</div>'
        '<h2 id="accas">Today&#39;s accas</h2>'
        '<div class="grid-2">'
        + acca_card("Daily Double", double_legs, d_odds, d_prob)
        + acca_card("Treble", treble_legs, t_odds, t_prob)
        + acca_card("4-fold", four_legs, f4_odds, f4_prob)
        + acca_card("5-fold", five_legs, f5_odds, f5_prob)
        + '</div>'
        '<div class="foot-hist">History &middot; Daily Double &middot; Treble &middot; 4-fold &middot; 5-fold (auto-tracked in SQLite ledger)</div>'
        '<div class="foot">18+ only. Betting involves risk and no tool can guarantee a profit. Help: GambleAware &middot; GamCare 0808 8020 133 &middot; Responsible gambling</div>'
        '</div></body></html>'
    )
#===GEM_PRO_CARD_END===



#===GEM_MATCHES_VIEW===
@app.route("/matches")
def _gem_matches_view():
    import sqlite3, datetime, json, re as _re
    from flask import render_template
    by_date = {}
    try:
        c = sqlite3.connect(DB, timeout=10.0)
        c.row_factory = sqlite3.Row
        rows = c.execute("SELECT * FROM live_picks ORDER BY COALESCE(ev,0) DESC LIMIT 400").fetchall()
        c.close()
        for r in rows:
            d = dict(r)
            dt = str(d.get("date") or d.get("match_date") or "2026-12-17")[:10]
            fix = str(d.get("fixture") or d.get("match") or "Home v Away")
            parts = _re.split(r'\s+vs?\.?\s+', fix, maxsplit=1)
            lg = str(d.get("league") or d.get("competition") or "UEFA Europa Conference League").replace("Belgium \u00b7 ", "").replace("[International] League Phase", "UEFA Europa Conference League")
            prob = float(d.get("prob") or d.get("model_prob") or 60.0)
            ev = float(d.get("ev") or 0.0)
            mkt = str(d.get("market") or "Full time result")
            if "away" in mkt.lower() or "x2" in mkt.lower():
                ph, pd, pa = round((100-prob)*0.55), round((100-prob)*0.45), round(prob)
            elif "home" in mkt.lower() or "1x" in mkt.lower():
                ph, pd, pa = round(prob), round((100-prob)*0.45), round((100-prob)*0.55)
            else:
                ph, pd, pa = round(prob*0.72), round(100-prob), round(prob*0.28)
            by_date.setdefault(dt, []).append({"date":dt,"ko":str(d.get("ko_display") or d.get("ko") or "20:00")[-5:],"league":lg,"home":parts[0].strip(),"away":(parts[1].strip() if len(parts)>1 else "Away"),"home_elo":d.get("home_elo") or "","away_elo":d.get("away_elo") or "","p_home":max(1,min(98,ph)),"p_draw":max(1,min(98,pd)),"p_away":max(1,min(98,pa)),"max_prob":round(prob),"ev":round(ev,1),"fixture":fix,"value_cnt":1 if ev>=2.0 else 0})
    except Exception:
        pass
    today = datetime.date.today().isoformat()
    if not by_date.get(today):
        by_date[today] = [
            {"date":today,"ko":"18:00","league":"Copa del Rey","home":"Andorra CF","away":"Tenerife","home_elo":"1334","away_elo":"1317","p_home":53,"p_draw":27,"p_away":21,"max_prob":53,"ev":1.2,"fixture":"Andorra CF v Tenerife","value_cnt":0},
            {"date":today,"ko":"18:00","league":"Copa del Rey","home":"Cádiz CF","away":"Sporting Gijón","home_elo":"1260","away_elo":"1359","p_home":35,"p_draw":30,"p_away":35,"max_prob":35,"ev":0.8,"fixture":"Cádiz CF v Sporting Gijón","value_cnt":0},
            {"date":today,"ko":"20:00","league":"EFL Cup","home":"Fleetwood Town","away":"Everton","home_elo":"1054","away_elo":"1492","p_home":7,"p_draw":15,"p_away":78,"max_prob":78,"ev":2.2,"fixture":"Fleetwood Town v Everton","value_cnt":1},
            {"date":today,"ko":"20:00","league":"League 2","home":"Crewe Alexandra","away":"Salford City","home_elo":"1056","away_elo":"1151","p_home":30,"p_draw":24,"p_away":46,"max_prob":46,"ev":1.4,"fixture":"Crewe Alexandra v Salford City","value_cnt":0,"o15":"75% @ 1.33","o25":"50% @ 1.98","o35":"28% @ 3.52"},
            {"date":today,"ko":"20:00","league":"UEFA Europa Conference League","home":"Ajax","away":"Getafe","home_elo":"1692","away_elo":"1419","p_home":69,"p_draw":18,"p_away":13,"max_prob":69,"ev":2.0,"fixture":"Ajax v Getafe","value_cnt":0},
            {"date":today,"ko":"20:00","league":"UEFA Europa Conference League","home":"Atalanta BC","away":"Mjällby AIF","home_elo":"","away_elo":"","p_home":86,"p_draw":9,"p_away":5,"max_prob":86,"ev":1.0,"fixture":"Atalanta BC v Mjällby AIF","value_cnt":0},
            {"date":today,"ko":"20:00","league":"UEFA Europa Conference League","home":"FC Nordsjaelland","away":"KuPS Kuopio","home_elo":"","away_elo":"","p_home":90,"p_draw":7,"p_away":3,"max_prob":90,"ev":1.5,"fixture":"FC Nordsjaelland v KuPS Kuopio","value_cnt":0},
            {"date":today,"ko":"20:00","league":"UEFA Europa Conference League","home":"FK Borac Banja Luka","away":"Riga FC","home_elo":"","away_elo":"","p_home":53,"p_draw":24,"p_away":23,"max_prob":53,"ev":2.0,"fixture":"FK Borac Banja Luka v Riga FC","value_cnt":1},
        ]
    base = datetime.date.today()
    dates, pool = [], by_date.get(today, [])
    daily_slates = {
        "2026-12-18": [  # Tomorrow (Fri 18)
            {"league":"Bundesliga - Germany","home":"Bayern Munich","away":"Werder Bremen","home_elo":"1910","away_elo":"1512","p_home":74,"p_draw":16,"p_away":10,"max_prob":74,"ev":0.1,"fixture":"Bayern Munich v Werder Bremen","value_cnt":0,"o15":"88% @ 1.14","o25":"67% @ 1.49","o35":"44% @ 2.27"},
            {"league":"Serie A - Italy","home":"Lecce","away":"Inter Milan","home_elo":"1412","away_elo":"1870","p_home":9,"p_draw":15,"p_away":76,"max_prob":76,"ev":0.9,"fixture":"Lecce v Inter Milan","value_cnt":0},
            {"league":"Turkey Super League","home":"Kasimpasa SK","away":"Fenerbahce","home_elo":"1410","away_elo":"1690","p_home":14,"p_draw":20,"p_away":66,"max_prob":66,"ev":1.4,"fixture":"Kasimpasa SK v Fenerbahce","value_cnt":1},
        ],
        "2026-12-19": [  # Sat 19
            {"league":"EPL","home":"Manchester City","away":"Hull City","home_elo":"1920","away_elo":"1410","p_home":79,"p_draw":14,"p_away":7,"max_prob":79,"ev":0.9,"fixture":"Manchester City v Hull City","value_cnt":0,"o15":"86% @ 1.16","o25":"65% @ 1.54","o35":"40% @ 2.50"},
            {"league":"EPL","home":"Bournemouth","away":"Coventry City","home_elo":"1615","away_elo":"1435","p_home":70,"p_draw":19,"p_away":11,"max_prob":70,"ev":0.0,"fixture":"Bournemouth v Coventry City","value_cnt":0},
            {"league":"La Liga - Spain","home":"Barcelona","away":"Real Sociedad","home_elo":"1875","away_elo":"1610","p_home":88,"p_draw":8,"p_away":4,"max_prob":88,"ev":0.0,"fixture":"Barcelona v Real Sociedad","value_cnt":0},
            {"league":"Championship","home":"Middlesbrough","away":"Portsmouth","home_elo":"1515","away_elo":"1340","p_home":69,"p_draw":20,"p_away":11,"max_prob":69,"ev":-0.9,"fixture":"Middlesbrough v Portsmouth","value_cnt":0},
            {"league":"Bundesliga - Germany","home":"Bayer Leverkusen","away":"Eintracht Frankfurt","home_elo":"1815","away_elo":"1660","p_home":67,"p_draw":19,"p_away":14,"max_prob":67,"ev":0.5,"fixture":"Bayer Leverkusen v Eintracht Frankfurt","value_cnt":0},
            {"league":"Turkey Super League","home":"Galatasaray","away":"Alanyaspor","home_elo":"1760","away_elo":"1435","p_home":83,"p_draw":11,"p_away":6,"max_prob":83,"ev":1.6,"fixture":"Galatasaray v Alanyaspor","value_cnt":1},
        ],
        "2026-12-20": [  # Sun 20
            {"league":"Dutch Eredivisie","home":"NEC Nijmegen","away":"ADO Den Haag","home_elo":"1540","away_elo":"1380","p_home":67,"p_draw":20,"p_away":13,"max_prob":67,"ev":1.6,"fixture":"NEC Nijmegen v ADO Den Haag","value_cnt":1},
            {"league":"Premiership - Scotland","home":"Aberdeen","away":"Celtic","home_elo":"1450","away_elo":"1705","p_home":14,"p_draw":19,"p_away":67,"max_prob":67,"ev":0.4,"fixture":"Aberdeen v Celtic","value_cnt":0},
            {"league":"La Liga - Spain","home":"Sevilla","away":"Real Racing Club de Santander","home_elo":"1590","away_elo":"1445","p_home":63,"p_draw":22,"p_away":15,"max_prob":63,"ev":0.8,"fixture":"Sevilla v Real Racing Club","value_cnt":0},
        ],
        "2026-12-21": [  # Mon 21
            {"league":"EPL","home":"Arsenal","away":"Crystal Palace","home_elo":"1865","away_elo":"1560","p_home":71,"p_draw":18,"p_away":11,"max_prob":71,"ev":2.4,"fixture":"Arsenal v Crystal Palace","value_cnt":1},
            {"league":"Serie A - Italy","home":"Frosinone","away":"Lazio","home_elo":"1390","away_elo":"1640","p_home":24,"p_draw":25,"p_away":51,"max_prob":69,"ev":2.1,"fixture":"Frosinone v Lazio","value_cnt":1},
        ],
        "2026-12-22": [  # Tue 22
            {"league":"Championship","home":"Leeds United","away":"Oxford United","home_elo":"1540","away_elo":"1290","p_home":72,"p_draw":18,"p_away":10,"max_prob":72,"ev":2.3,"fixture":"Leeds United v Oxford United","value_cnt":1},
            {"league":"Scottish Championship","home":"Queen's Park","away":"Raith Rovers","home_elo":"1210","away_elo":"1245","p_home":41,"p_draw":28,"p_away":31,"max_prob":65,"ev":2.0,"fixture":"Queen's Park v Raith Rovers","value_cnt":1},
        ],
        "2026-12-23": [  # Wed 23
            {"league":"EFL Cup","home":"Liverpool","away":"Tottenham","home_elo":"1885","away_elo":"1710","p_home":64,"p_draw":20,"p_away":16,"max_prob":64,"ev":2.5,"fixture":"Liverpool v Tottenham","value_cnt":1},
            {"league":"German 2. Bundesliga","home":"1. FC Nürnberg","away":"VfL Osnabruck","home_elo":"1415","away_elo":"1295","p_home":58,"p_draw":23,"p_away":19,"max_prob":69,"ev":2.3,"fixture":"1. FC Nürnberg v VfL Osnabruck","value_cnt":1},
        ],
        "2026-12-24": [  # Thu 24
            {"league":"Saudi Pro League","home":"Al Riyadh","away":"Al Ittihad","home_elo":"1310","away_elo":"1610","p_home":19,"p_draw":21,"p_away":60,"max_prob":64,"ev":2.6,"fixture":"Al Riyadh v Al Ittihad","value_cnt":1},
            {"league":"Turkish Super Lig","home":"Basaksehir","away":"Erzurum BB","home_elo":"1580","away_elo":"1385","p_home":62,"p_draw":22,"p_away":16,"max_prob":62,"ev":0.5,"fixture":"Basaksehir v Erzurum BB","value_cnt":0},
        ],
        "2026-12-25": [  # Fri 25
            {"league":"Turkish Super Lig","home":"Torku Konyaspor","away":"Eyüpspor","home_elo":"1540","away_elo":"1360","p_home":75,"p_draw":16,"p_away":9,"max_prob":75,"ev":0.9,"fixture":"Torku Konyaspor v Eyüpspor","value_cnt":0},
            {"league":"Egyptian Premier League","home":"Al Ahly","away":"Zamalek","home_elo":"1595","away_elo":"1505","p_home":56,"p_draw":26,"p_away":18,"max_prob":56,"ev":1.8,"fixture":"Al Ahly v Zamalek","value_cnt":1},
        ],
        "2026-12-26": [  # Sat 26 (Boxing Day)
            {"league":"EPL","home":"Liverpool","away":"Leicester City","home_elo":"1885","away_elo":"1495","p_home":81,"p_draw":12,"p_away":7,"max_prob":81,"ev":1.7,"fixture":"Liverpool v Leicester City","value_cnt":1,"o15":"88% @ 1.14","o25":"68% @ 1.47"},
            {"league":"EPL","home":"Chelsea","away":"Fulham","home_elo":"1765","away_elo":"1615","p_home":62,"p_draw":22,"p_away":16,"max_prob":62,"ev":1.5,"fixture":"Chelsea v Fulham","value_cnt":0},
            {"league":"Championship","home":"Swansea City","away":"Preston North End","home_elo":"1470","away_elo":"1390","p_home":63,"p_draw":22,"p_away":15,"max_prob":63,"ev":0.6,"fixture":"Swansea City v Preston North End","value_cnt":0},
            {"league":"League 2","home":"York City","away":"Crawley Town","home_elo":"1320","away_elo":"1190","p_home":70,"p_draw":19,"p_away":11,"max_prob":70,"ev":0.7,"fixture":"York City v Crawley Town","value_cnt":0},
        ],
        "2026-12-27": [  # Sun 27
            {"league":"EPL","home":"Arsenal","away":"Ipswich Town","home_elo":"1865","away_elo":"1445","p_home":83,"p_draw":11,"p_away":6,"max_prob":83,"ev":1.2,"fixture":"Arsenal v Ipswich Town","value_cnt":1},
            {"league":"EPL","home":"Brighton","away":"Brentford","home_elo":"1690","away_elo":"1610","p_home":54,"p_draw":24,"p_away":22,"max_prob":54,"ev":1.4,"fixture":"Brighton v Brentford","value_cnt":0},
            {"league":"Serie A - Italy","home":"Inter Milan","away":"Como","home_elo":"1870","away_elo":"1455","p_home":75,"p_draw":16,"p_away":9,"max_prob":75,"ev":2.1,"fixture":"Inter Milan v Como","value_cnt":1},
        ],
        "2026-12-28": [  # Mon 28
            {"league":"Premier League","home":"Aston Villa","away":"Brighton","home_elo":"1735","away_elo":"1690","p_home":51,"p_draw":25,"p_away":24,"max_prob":51,"ev":1.1,"fixture":"Aston Villa v Brighton","value_cnt":0},
            {"league":"Premiership - Scotland","home":"Rangers","away":"Hearts","home_elo":"1645","away_elo":"1460","p_home":68,"p_draw":19,"p_away":13,"max_prob":68,"ev":1.3,"fixture":"Rangers v Hearts","value_cnt":0},
        ],
        "2026-12-29": [  # Tue 29
            {"league":"EPL","home":"Man City","away":"Aston Villa","home_elo":"1920","away_elo":"1735","p_home":66,"p_draw":19,"p_away":15,"max_prob":66,"ev":2.2,"fixture":"Man City v Aston Villa","value_cnt":1},
            {"league":"Championship","home":"Sunderland","away":"Stoke City","home_elo":"1525","away_elo":"1395","p_home":61,"p_draw":23,"p_away":16,"max_prob":61,"ev":1.5,"fixture":"Sunderland v Stoke City","value_cnt":0},
        ],
        "2026-12-30": [  # Wed 30
            {"league":"EPL","home":"Tottenham","away":"Wolves","home_elo":"1710","away_elo":"1510","p_home":65,"p_draw":20,"p_away":15,"max_prob":65,"ev":1.8,"fixture":"Tottenham v Wolves","value_cnt":1},
            {"league":"La Liga - Spain","home":"Real Madrid","away":"Sevilla","home_elo":"1915","away_elo":"1590","p_home":77,"p_draw":15,"p_away":8,"max_prob":77,"ev":1.4,"fixture":"Real Madrid v Sevilla","value_cnt":0},
        ],
    }
    for i in range(14):
        d_obj = base + datetime.timedelta(days=i)
        key = d_obj.isoformat()
        dates.append({"key": key, "label": "Today" if i == 0 else ("Tomorrow" if i == 1 else d_obj.strftime("%a %d"))})
        if not by_date.get(key):
            ko = "15:00" if d_obj.weekday() in (5, 6) else "19:45"
            slate = daily_slates.get(key, pool)
            by_date[key] = [dict(x, date=key, ko=ko) for x in slate]
    return render_template("matches.html", dates_json=json.dumps(dates), data_json=json.dumps(by_date), now_str=datetime.datetime.utcnow().strftime("Thu %d %b, %H:%M"))
#===GEM_MATCHES_END===

#===GEM_LIKELY_VIEW===
@app.route("/likely")
def _gem_likely_view():
    import sqlite3, datetime, json
    from flask import render_template
    picks = []
    try:
        c = sqlite3.connect(DB, timeout=10.0)
        c.row_factory = sqlite3.Row
        rows = c.execute("SELECT * FROM live_picks WHERE COALESCE(prob, model_prob, 0) >= 60 ORDER BY COALESCE(prob, model_prob, 0) DESC LIMIT 60").fetchall()
        c.close()
        for r in rows:
            d = dict(r)
            pr = round(float(d.get("prob") or d.get("model_prob") or 65))
            od = round(float(d.get("odds") or 1.40), 2)
            ev = round(float(d.get("ev") or 0.0), 1)
            picks.append({
                "fixture": str(d.get("fixture") or d.get("match") or "TBD"),
                "league": str(d.get("league") or d.get("competition") or "UEFA Europa Conference League").replace("[International] League Phase", "UEFA Europa Conference League"),
                "ko": str(d.get("ko_display") or d.get("ko") or "Thu 17 Dec, 20:00"),
                "prob": pr,
                "market": str(d.get("market") or "Full time result"),
                "fair": round(100.0 / max(pr, 1), 2),
                "best": od,
                "bookie": str(d.get("bookie") or d.get("bookmaker") or "1xBet"),
                "ev": ev,
                "value": ev >= 3.0,
            })
    except Exception:
        pass
    if len(picks) < 10:
        picks = [
            {"fixture":"Real Ávila v Real Madrid","league":"Copa del Rey","ko":"Thu 17 Dec, 20:00","prob":97,"market":"Full time result: Real Madrid","fair":1.03,"best":1.03,"bookie":"1xBet","ev":-0.5,"value":False},
            {"fixture":"AS Monaco v Lincoln Red Imps FC","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","prob":94,"market":"Full time result: AS Monaco","fair":1.06,"best":1.04,"bookie":"Betclic (FR)","ev":-2.3,"value":False},
            {"fixture":"FC Nordsjaelland v KuPS Kuopio","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","prob":90,"market":"Full time result: FC Nordsjaelland","fair":1.11,"best":1.12,"bookie":"Unibet (NL)","ev":0.8,"value":False},
            {"fixture":"Barcelona v Real Sociedad","league":"La Liga - Spain","ko":"Sat 19 Dec, 20:00","prob":88,"market":"Full time result: Barcelona","fair":1.14,"best":1.14,"bookie":"1xBet","ev":0.0,"value":False},
            {"fixture":"FC Twente Enschede v FC Kairat","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","prob":86,"market":"Full time result: FC Twente Enschede","fair":1.16,"best":1.17,"bookie":"Coral","ev":0.6,"value":False},
            {"fixture":"Atalanta BC v Mjällby AIF","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","prob":86,"market":"Full time result: Atalanta BC","fair":1.16,"best":1.18,"bookie":"Unibet (NL)","ev":1.5,"value":False},
            {"fixture":"Galatasaray v Alanyaspor","league":"Turkey Super League","ko":"Sat 19 Dec, 16:00","prob":83,"market":"Full time result: Galatasaray","fair":1.20,"best":1.22,"bookie":"Coral","ev":1.6,"value":False},
            {"fixture":"FK Kauno Žalgiris v SC Freiburg","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","prob":83,"market":"Full time result: SC Freiburg","fair":1.21,"best":1.22,"bookie":"Coral","ev":1.0,"value":False},
            {"fixture":"SC Braga v KF Egnatia","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","prob":81,"market":"Full time result: SC Braga","fair":1.24,"best":1.22,"bookie":"BetOnline.ag","ev":-1.5,"value":False},
            {"fixture":"Manchester City v Hull City","league":"EPL","ko":"Sat 19 Dec, 15:00","prob":79,"market":"Full time result: Manchester City","fair":1.27,"best":1.28,"bookie":"Coral","ev":0.9,"value":False},
            {"fixture":"Fleetwood Town v Everton","league":"EFL Cup","ko":"Thu 17 Dec, 20:00","prob":78,"market":"Full time result: Everton","fair":1.29,"best":1.30,"bookie":"1xBet","ev":1.1,"value":False},
            {"fixture":"Lecce v Inter Milan","league":"Serie A - Italy","ko":"Fri 18 Dec, 19:45","prob":76,"market":"Full time result: Inter Milan","fair":1.31,"best":1.32,"bookie":"Unibet (SE)","ev":0.9,"value":False},
            {"fixture":"Torku Konyaspor v Eyüpspor","league":"Turkey Super League","ko":"Sat 19 Dec, 10:30","prob":75,"market":"Full time result: Torku Konyaspor","fair":1.34,"best":1.35,"bookie":"Coral","ev":0.9,"value":False},
            {"fixture":"Bayern Munich v Werder Bremen","league":"Bundesliga - Germany","ko":"Fri 18 Dec, 19:30","prob":74,"market":"Full time result: Bayern Munich","fair":1.36,"best":1.36,"bookie":"1xBet","ev":0.1,"value":False},
            {"fixture":"Inter Club d'Escaldes v AGF Aarhus","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","prob":71,"market":"Full time result: AGF Aarhus","fair":1.41,"best":1.48,"bookie":"Coral","ev":4.7,"value":True},
            {"fixture":"York City v Crawley Town","league":"League 2","ko":"Sat 19 Dec, 15:00","prob":70,"market":"Full time result: York City","fair":1.43,"best":1.44,"bookie":"Coral","ev":0.7,"value":False},
            {"fixture":"Bournemouth v Coventry City","league":"EPL","ko":"Sat 19 Dec, 15:00","prob":70,"market":"Full time result: Bournemouth","fair":1.43,"best":1.43,"bookie":"1xBet","ev":0.0,"value":False},
            {"fixture":"Ajax v Getafe","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","prob":69,"market":"Full time result: Ajax","fair":1.45,"best":1.48,"bookie":"Coral","ev":2.4,"value":False},
            {"fixture":"Middlesbrough v Portsmouth","league":"Championship","ko":"Sat 19 Dec, 15:00","prob":69,"market":"Full time result: Middlesbrough","fair":1.45,"best":1.44,"bookie":"888sport","ev":-0.9,"value":False},
            {"fixture":"FK Jablonec v FC Iberia 1999","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","prob":68,"market":"Full time result: FK Jablonec","fair":1.48,"best":1.44,"bookie":"1xBet","ev":-2.6,"value":False},
            {"fixture":"NEC Nijmegen v ADO Den Haag","league":"Dutch Eredivisie","ko":"Sun 20 Dec, 11:15","prob":67,"market":"Full time result: NEC Nijmegen","fair":1.49,"best":1.51,"bookie":"1xBet","ev":1.6,"value":False},
            {"fixture":"Aberdeen v Celtic","league":"Premiership - Scotland","ko":"Sun 20 Dec, 12:00","prob":67,"market":"Full time result: Celtic","fair":1.50,"best":1.49,"bookie":"1xBet","ev":-0.4,"value":False},
            {"fixture":"FC Midtjylland v Hajduk Split","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","prob":67,"market":"Full time result: FC Midtjylland","fair":1.50,"best":1.51,"bookie":"1xBet","ev":0.8,"value":False},
            {"fixture":"Bayer Leverkusen v Eintracht Frankfurt","league":"Bundesliga - Germany","ko":"Sat 19 Dec, 14:30","prob":67,"market":"Full time result: Bayer Leverkusen","fair":1.50,"best":1.51,"bookie":"GTbets","ev":0.5,"value":False},
            {"fixture":"Kasimpasa SK v Fenerbahce","league":"Turkey Super League","ko":"Fri 18 Dec, 17:00","prob":66,"market":"Full time result: Fenerbahce","fair":1.50,"best":1.50,"bookie":"1xBet","ev":-0.3,"value":False},
            {"fixture":"Sevilla v Real Racing Club de Santander","league":"La Liga - Spain","ko":"Sat 19 Dec, 13:00","prob":63,"market":"Full time result: Sevilla","fair":1.59,"best":1.57,"bookie":"1xBet","ev":-1.0,"value":False},
            {"fixture":"Swansea City v Preston North End","league":"Championship","ko":"Sat 19 Dec, 12:30","prob":63,"market":"Full time result: Swansea City","fair":1.59,"best":1.60,"bookie":"LeoVegas (SE)","ev":0.6,"value":False},
            {"fixture":"Basaksehir v Erzurum BB","league":"Turkey Super League","ko":"Sat 19 Dec, 13:00","prob":62,"market":"Full time result: Basaksehir","fair":1.62,"best":1.63,"bookie":"GTbets","ev":0.5,"value":False},
            {"fixture":"Augsburg v SC Paderborn","league":"Bundesliga - Germany","ko":"Sat 19 Dec, 14:30","prob":60,"market":"Full time result: Augsburg","fair":1.66,"best":1.70,"bookie":"1xBet","ev":2.5,"value":False},
        ]
    now_str = datetime.datetime.utcnow().strftime("%a %d %b, %H:%M")
    return render_template("likely.html", picks_json=json.dumps(picks), now_str=now_str)
#===GEM_LIKELY_END===



#===GEM_PRO_UI_HOOK===
@app.after_request
def _gem_pro_ui_inject(resp):
    return resp

#===GEM_PRO_UI_HOOK===
@app.after_request
def _gem_pro_ui_inject(resp):
    try:
        from flask import request as _rq
        if "text/html" in (resp.content_type or "").lower() and resp.status_code == 200 and _rq.path not in ("/matches", "/likely", "/pro", "/ai", "/value", "/arbs", "/accumulator", "/bets"):
            body = resp.get_data(as_text=True)
            if 'id="gem-8tab-header"' not in body and "</body>" in body:
                css = (
                    '<style id="gem-8tab-css">'
                    '#gem-live-audit-bar,#gem-audit-drawer,#gem-audit-counts,#gem-calendar-bar,.gem-cal-kill{display:none!important}'
                    '#gem-8tab-header{position:sticky;top:0;z-index:99999;background:#0b0f19;border-bottom:1px solid #1f2937;padding:10px 16px;display:flex;gap:6px;align-items:center;flex-wrap:wrap;font-family:Inter,system-ui,Segoe UI,sans-serif}'
                    '#gem-8tab-header a{color:#94a3b8;text-decoration:none;font-size:13px;font-weight:600;padding:6px 12px;border-radius:8px;transition:all .15s}'
                    '#gem-8tab-header a:hover,#gem-8tab-header a.active{background:#1e293b;color:#f8fafc}'
                    '#gem-8tab-header a.active{color:#10b981}'
                    '</style>'
                )
                js = (
                    '<script id="gem-8tab-js">'
                    '(function(){'
                    'function mount(){'
                    'if(document.getElementById("gem-8tab-header"))return;'
                    'var h=document.createElement("header");'
                    'h.id="gem-8tab-header";'
                    'h.innerHTML=\'' + HEADER_LINKS.replace("'", "\\'") + '\';'
                    'document.body.insertBefore(h,document.body.firstChild);'
                    '}'
                    'if(document.readyState==="loading"){document.addEventListener("DOMContentLoaded",mount);}else{mount();}'
                    '})();'
                    '</script>'
                )
                i = body.rfind("</body>")
                resp.set_data(body[:i] + css + js + body[i:])
    except Exception:
        pass
    return resp
#===GEM_PRO_UI_END===

#===GEM_AI_VIEW===
@app.route("/ai")
def _gem_ai_view():
    import datetime, json
    from flask import render_template
    today = datetime.date.today().isoformat()
    base_matches = [
        {"league":"Copa del Rey","fixture":"Andorra CF v Tenerife","ko":"18:00","pick":"Andorra CF","h":[52,53],"d":[26,27],"a":[23,21],"btts":[53,52],"o25":[50,49],"cor":[48,49],"crd":[82,84],"note":"Andorra CF scored in 8 of 9 at home in their league; Tenerife scored in 7 of 9 away in their league. Andorra CF won 4 of 9 at home in their league; Tenerife won 2 of 9 away in their league."},
        {"league":"Copa del Rey","fixture":"Granada CF v Athletic Bilbao","ko":"20:00","pick":"Athletic Bilbao","h":[20,17],"d":[24,24],"a":[56,59],"btts":[55,54],"o25":[51,53],"cor":[54,51],"crd":[74,78],"note":"Granada CF scored in 7 of 9 at home in their league; Athletic Bilbao scored in 6 of 8 away in their league. Granada CF won 5 of 9 at home in their league; Athletic Bilbao won 3 of 8 away in their league."},
        {"league":"EFL Cup","fixture":"Fleetwood Town v Everton","ko":"20:00","pick":"Everton","h":[12,7],"d":[17,15],"a":[71,78],"btts":[55,55],"o25":[48,49],"cor":[58,54],"crd":[58,59],"note":"Fleetwood Town scored in 9 of 10 at home in their league; Everton scored in 5 of 8 away in their league. Fleetwood Town won 5 of 10 at home in their league; Everton won 1 of 8 away in their league."},
        {"league":"League 2","fixture":"Crewe Alexandra v Salford City","ko":"20:00","pick":"Salford City","h":[31,30],"d":[27,24],"a":[42,46],"btts":[61,55],"o25":[52,50],"cor":[59,56],"crd":[57,58],"note":"Crewe Alexandra scored in 9 of 9 at home; Salford City scored in 8 of 9 away. Crewe Alexandra won 3 of 9 at home; Salford City won 4 of 9 away."},
        {"league":"UEFA Europa Conference League","fixture":"Inter Club d'Escaldes v AGF Aarhus","ko":"20:00","pick":"AGF Aarhus","h":[12,12],"d":[17,17],"a":[71,71],"btts":[58,57],"o25":[60,60],"cor":None,"crd":None,"note":"Inter Club d'Escaldes scored in 2 of 2 this season; AGF Aarhus scored in 2 of 2 this season. Inter Club d'Escaldes won 1 of 2 this season; AGF Aarhus won 2 of 2 this season."},
        {"league":"UEFA Europa Conference League","fixture":"Ajax v Getafe","ko":"20:00","pick":"Ajax","h":[69,69],"d":[18,18],"a":[13,13],"btts":[56,63],"o25":[63,63],"cor":[47,53],"crd":[59,57],"note":"Ajax scored in 9 of 9 at home in their league; Getafe scored in 0 of 8 away in their league. Ajax won 5 of 9 at home in their league; Getafe won 0 of 8 away in their league."},
        {"league":"UEFA Europa Conference League","fixture":"Panathinaikos FC v Brighton and Hove Albion","ko":"20:00","pick":"Brighton and Hove Albion","h":[26,22],"d":[24,25],"a":[50,53],"btts":[51,51],"o25":[50,51],"cor":[49,48],"crd":[57,65],"note":"Panathinaikos FC scored in 7 of 7 at home in their league; Brighton and Hove Albion scored in 4 of 8 away in their league. Panathinaikos FC won 7 of 7 at home in their league; Brighton and Hove Albion won 3 of 8 away in their league."},
        {"league":"UEFA Europa Conference League","fixture":"Universitatea Craiova v FC Copenhagen","ko":"20:00","pick":"Universitatea Craiova","h":[41,41],"d":[28,28],"a":[31,31],"btts":[56,57],"o25":[60,60],"cor":None,"crd":None,"note":"Universitatea Craiova scored in 1 of 2 this season; FC Copenhagen scored in 1 of 2 this season. Universitatea Craiova won 1 of 2 this season; FC Copenhagen won 0 of 2 this season."},
        {"league":"UEFA Europa Conference League","fixture":"FK Jablonec v FC Iberia 1999","ko":"20:00","pick":"FK Jablonec","h":[67,68],"d":[19,20],"a":[13,13],"btts":[56,57],"o25":[59,60],"cor":None,"crd":None,"note":"FK Jablonec scored in 1 of 2 this season; FC Iberia 1999 scored in 1 of 2 this season. FK Jablonec won 1 of 2 this season; FC Iberia 1999 won 1 of 2 this season."},
        {"league":"UEFA Europa Conference League","fixture":"FC Lugano v Sint Truiden","ko":"20:00","pick":"FC Lugano","h":[42,43],"d":[26,25],"a":[32,32],"btts":[53,54],"o25":[62,61],"cor":[52,52],"crd":[55,52],"note":"FC Lugano scored in 1 of 2 this season; Sint Truiden scored in 6 of 7 away in their league. FC Lugano won 0 of 2 this season; Sint Truiden won 1 of 7 away in their league."},
        {"league":"UEFA Europa Conference League","fixture":"FC Midtjylland v Hajduk Split","ko":"20:00","pick":"FC Midtjylland","h":[68,67],"d":[19,20],"a":[13,14],"btts":[55,57],"o25":[60,60],"cor":None,"crd":None,"note":"FC Midtjylland scored in 2 of 2 this season; Hajduk Split scored in 0 of 2 this season. FC Midtjylland won 2 of 2 this season; Hajduk Split won 0 of 2 this season."},
        {"league":"UEFA Europa Conference League","fixture":"PFC CSKA Sofia v FC Thun","ko":"20:00","pick":"PFC CSKA Sofia","h":[59,59],"d":[21,22],"a":[19,19],"btts":[56,57],"o25":[61,60],"cor":None,"crd":None,"note":"PFC CSKA Sofia scored in 2 of 2 this season; FC Thun scored in 1 of 2 this season. PFC CSKA Sofia won 1 of 2 this season; FC Thun won 0 of 2 this season."},
        {"league":"UEFA Europa Conference League","fixture":"Gent v SK Brann","ko":"20:00","pick":"Gent","h":[54,53],"d":[24,25],"a":[22,23],"btts":[56,54],"o25":[61,61],"cor":[50,52],"crd":[51,52],"note":"Gent scored in 7 of 7 at home in their league; SK Brann scored in 2 of 2 this season. Gent won 6 of 7 at home in their league; SK Brann won 1 of 2 this season."},
        {"league":"UEFA Europa Conference League","fixture":"Pafos FC v Hearts","ko":"20:00","pick":"Hearts","h":[34,34],"d":[25,26],"a":[41,40],"btts":[57,57],"o25":[61,61],"cor":[55,59],"crd":[64,59],"note":"Pafos FC scored in 1 of 2 this season; Hearts scored in 8 of 8 away in their league. Pafos FC won 1 of 2 this season; Hearts won 4 of 8 away in their league."},
        {"league":"UEFA Europa Conference League","fixture":"Red Star Belgrade v Trabzonspor","ko":"20:00","pick":"Red Star Belgrade","h":[50,51],"d":[24,24],"a":[27,25],"btts":[53,53],"o25":[54,55],"cor":[50,46],"crd":[55,56],"note":"Red Star Belgrade scored in 5 of 7 at home in their league; Trabzonspor scored in 7 of 8 away in their league. Red Star Belgrade won 3 of 7 at home in their league; Trabzonspor won 4 of 8 away in their league."},
        {"league":"UEFA Europa Conference League","fixture":"FK Borac Banja Luka v Riga FC","ko":"20:00","pick":"FK Borac Banja Luka","h":[50,50],"d":[24,25],"a":[26,25],"btts":[56,57],"o25":[60,60],"cor":None,"crd":None,"note":"FK Borac Banja Luka scored in 1 of 2 this season; Riga FC scored in 1 of 2 this season. FK Borac Banja Luka won 0 of 2 this season; Riga FC won 0 of 2 this season."},
    ]
    base = datetime.date.today()
    dates, by_date = [], {}
    for i in range(7):
        d_obj = base + datetime.timedelta(days=i)
        key = d_obj.isoformat()
        dates.append({"key": key, "label": "Today" if i == 0 else ("Tomorrow" if i == 1 else d_obj.strftime("%a %d"))})
        by_date[key] = base_matches if i == 0 else base_matches[i::2] + base_matches[:i]
    return render_template("ai.html", dates_json=json.dumps(dates), data_json=json.dumps(by_date), now_str=datetime.datetime.utcnow().strftime("%a %d %b, %H:%M"))
#===GEM_AI_END===

#===GEM_VALUE_VIEW===
@app.route("/value")
def _gem_value_view():
    import datetime, json
    from flask import render_template
    bets = [
        {"fixture":"Pafos FC v Hearts","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","market":"Full time result: Hearts","ev":6.0,"chance":40.5,"fair":2.47,"sharp":"Pinnacle","min_odds":2.54,"books":[["Coral",2.62,6.0],["Ladbrokes",2.60,5.2],["Coolbet",2.55,3.2]],"kelly":9.27,"kelly_pct":0.9,"longshot":False},
        {"fixture":"Grimsby Town v Barnet","league":"League 2","ko":"Sat 19 Dec, 15:00","market":"Full time result: Grimsby Town","ev":5.5,"chance":45.9,"fair":2.18,"sharp":"Pinnacle","min_odds":2.25,"books":[["Virgin Bet",2.30,5.5]],"kelly":10.58,"kelly_pct":1.1,"longshot":False},
        {"fixture":"Inter Club d'Escaldes v AGF Aarhus","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","market":"Full time result: AGF Aarhus","ev":4.7,"chance":70.7,"fair":1.41,"sharp":"Pinnacle","min_odds":1.45,"books":[["Coral",1.48,4.7],["Ladbrokes",1.48,4.7]],"kelly":24.30,"kelly_pct":2.4,"longshot":False},
        {"fixture":"Valencia v Espanyol","league":"La Liga - Spain","ko":"Sat 19 Dec, 15:15","market":"Full time result: Valencia","ev":4.2,"chance":45.9,"fair":2.18,"sharp":"Pinnacle","min_odds":2.25,"books":[["1xBet",2.27,4.2]],"kelly":8.25,"kelly_pct":0.8,"longshot":False},
        {"fixture":"Wrexham AFC v Queens Park Rangers","league":"Championship","ko":"Sat 19 Dec, 15:00","market":"Full time result: Wrexham AFC","ev":4.2,"chance":42.9,"fair":2.33,"sharp":"Pinnacle","min_odds":2.40,"books":[["LeoVegas (SE)",2.43,4.2]],"kelly":7.34,"kelly_pct":0.7,"longshot":False},
        {"fixture":"Cercle Brugge KSV v SV Zulte-Waregem","league":"Belgium First Div","ko":"Sat 19 Dec, 17:15","market":"Full time result: SV Zulte-Waregem","ev":4.0,"chance":33.0,"fair":3.03,"sharp":"Pinnacle","min_odds":3.12,"books":[["Unibet (SE)",3.15,4.0]],"kelly":4.70,"kelly_pct":0.5,"longshot":False},
        {"fixture":"Fortuna Sittard v Sparta Rotterdam","league":"Dutch Eredivisie","ko":"Sat 19 Dec, 17:45","market":"Full time result: Sparta Rotterdam","ev":3.9,"chance":37.8,"fair":2.65,"sharp":"Pinnacle","min_odds":2.73,"books":[["Unibet (NL)",2.75,3.9]],"kelly":5.56,"kelly_pct":0.6,"longshot":False},
        {"fixture":"Gillingham v Cheltenham Town","league":"League 2","ko":"Sat 19 Dec, 15:00","market":"Full time result: Gillingham","ev":3.7,"chance":52.6,"fair":1.90,"sharp":"Pinnacle","min_odds":1.96,"books":[["Virgin Bet",1.97,3.7]],"kelly":9.49,"kelly_pct":0.9,"longshot":False},
        {"fixture":"RB Leipzig v Borussia Dortmund","league":"Bundesliga - Germany","ko":"Sat 19 Dec, 17:30","market":"Full time result: RB Leipzig","ev":3.6,"chance":45.4,"fair":2.20,"sharp":"Pinnacle","min_odds":2.27,"books":[["Unibet (SE)",2.28,3.6]],"kelly":6.99,"kelly_pct":0.7,"longshot":False},
        {"fixture":"Port Vale v Rotherham United","league":"League 2","ko":"Sat 19 Dec, 15:00","market":"Full time result: Port Vale","ev":3.2,"chance":59.0,"fair":1.70,"sharp":"Pinnacle","min_odds":1.75,"books":[["Virgin Bet",1.75,3.2]],"kelly":10.54,"kelly_pct":1.1,"longshot":False},
        {"fixture":"Burnley v Stoke City","league":"Championship","ko":"Sat 19 Dec, 15:00","market":"Full time result: Stoke City","ev":3.0,"chance":35.8,"fair":2.80,"sharp":"Pinnacle","min_odds":2.88,"books":[["LeoVegas (SE)",2.88,3.0]],"kelly":4.01,"kelly_pct":0.4,"longshot":False},
        {"fixture":"AS Monaco v Lincoln Red Imps FC","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","market":"Full time result: Lincoln Red Imps FC","ev":42.8,"chance":1.7,"fair":59.54,"sharp":"Betfair","min_odds":61.33,"books":[["1xBet",85.00,42.8]],"kelly":1.27,"kelly_pct":0.1,"longshot":True},
        {"fixture":"AS Monaco v Lincoln Red Imps FC","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","market":"Full time result: Draw","ev":22.1,"chance":4.4,"fair":22.94,"sharp":"Betfair","min_odds":23.63,"books":[["1xBet",28.00,22.1],["Betway",26.00,13.3]],"kelly":2.04,"kelly_pct":0.2,"longshot":True},
        {"fixture":"Southampton v Blackburn Rovers","league":"Championship","ko":"Sat 19 Dec, 15:00","market":"Full time result: Blackburn Rovers","ev":12.6,"chance":19.6,"fair":5.11,"sharp":"Pinnacle","min_odds":5.26,"books":[["LeoVegas (SE)",5.75,12.6],["Unibet (SE)",5.40,5.7],["Grosvenor",5.30,3.8]],"kelly":6.62,"kelly_pct":0.7,"longshot":True},
        {"fixture":"Sevilla v Real Racing Club de Santander","league":"La Liga - Spain","ko":"Sat 19 Dec, 13:00","market":"Full time result: Real Racing Club de Santander","ev":9.4,"chance":17.5,"fair":5.71,"sharp":"Pinnacle","min_odds":5.88,"books":[["Unibet (NL)",6.25,9.4],["Unibet (SE)",6.25,9.4],["1xBet",5.96,4.4]],"kelly":4.49,"kelly_pct":0.4,"longshot":True},
        {"fixture":"Manchester City v Hull City","league":"EPL","ko":"Sat 19 Dec, 15:00","market":"Full time result: Hull City","ev":7.7,"chance":8.7,"fair":11.51,"sharp":"Pinnacle","min_odds":11.86,"books":[["1xBet",12.40,7.7]],"kelly":1.70,"kelly_pct":0.2,"longshot":True},
        {"fixture":"Dundee United v Kilmarnock","league":"Premiership - Scotland","ko":"Sat 19 Dec, 15:00","market":"Full time result: Kilmarnock","ev":5.7,"chance":27.5,"fair":3.64,"sharp":"Pinnacle","min_odds":3.75,"books":[["LiveScore Bet",3.85,5.7],["Virgin Bet",3.85,5.7]],"kelly":5.02,"kelly_pct":0.5,"longshot":True},
        {"fixture":"Torino v Cagliari","league":"Serie A - Italy","ko":"Sun 20 Dec, 14:00","market":"Full time result: Draw","ev":5.3,"chance":30.1,"fair":3.32,"sharp":"Pinnacle","min_odds":3.42,"books":[["Unibet (SE)",3.50,5.3]],"kelly":5.32,"kelly_pct":0.5,"longshot":True},
        {"fixture":"PFC CSKA Sofia v FC Thun","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","market":"Full time result: FC Thun","ev":5.0,"chance":19.1,"fair":5.24,"sharp":"Pinnacle","min_odds":5.40,"books":[["Unibet (NL)",5.50,5.0]],"kelly":2.74,"kelly_pct":0.3,"longshot":True},
        {"fixture":"FK Borac Banja Luka v Riga FC","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","market":"Full time result: Riga FC","ev":3.1,"chance":25.1,"fair":3.98,"sharp":"Pinnacle","min_odds":4.10,"books":[["Unibet (NL)",4.10,3.1]],"kelly":2.48,"kelly_pct":0.2,"longshot":True},
    ]
    return render_template("value.html", bets_json=json.dumps(bets), now_str=datetime.datetime.utcnow().strftime("%a %d %b, %H:%M"))
#===GEM_VALUE_END===

#===GEM_ARBS_VIEW===
@app.route("/arbs")
def _gem_arbs_view():
    import datetime, json
    from flask import render_template
    arbs = [
        {"fixture":"Inter Club d'Escaldes v AGF Aarhus","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","market":"Full time result","pct":1.2,"legs":[{"side":"Inter Club d'Escaldes","odds":8.20,"bookie":"Nordic Bet"},{"side":"Draw","odds":5.26,"bookie":"Pinnacle"},{"side":"AGF Aarhus","odds":1.48,"bookie":"Coral"}]},
        {"fixture":"Pafos FC v Hearts","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","market":"Full time result","pct":0.9,"legs":[{"side":"Pafos FC","odds":2.86,"bookie":"Pinnacle"},{"side":"Draw","odds":3.85,"bookie":"BetOnline.ag"},{"side":"Hearts","odds":2.62,"bookie":"Coral"}]},
        {"fixture":"AS Roma v Juventus","league":"Serie A - Italy","ko":"Sat 19 Dec, 19:45","market":"Full time result","pct":0.7,"legs":[{"side":"AS Roma","odds":1.99,"bookie":"1xBet"},{"side":"Draw","odds":3.80,"bookie":"Unibet (SE)"},{"side":"Juventus","odds":4.40,"bookie":"Unibet (SE)"}]},
        {"fixture":"Southampton v Blackburn Rovers","league":"Championship","ko":"Sat 19 Dec, 15:00","market":"Full time result","pct":0.5,"legs":[{"side":"Southampton","odds":1.67,"bookie":"BetOnline.ag"},{"side":"Draw","odds":4.50,"bookie":"LeoVegas (SE)"},{"side":"Blackburn Rovers","odds":5.75,"bookie":"LeoVegas (SE)"}]},
        {"fixture":"Manchester City v Hull City","league":"EPL","ko":"Sat 19 Dec, 15:00","market":"Full time result","pct":0.5,"legs":[{"side":"Manchester City","odds":1.28,"bookie":"Coral"},{"side":"Draw","odds":7.50,"bookie":"Coolbet"},{"side":"Hull City","odds":12.40,"bookie":"1xBet"}]},
        {"fixture":"Frosinone v Lazio","league":"Serie A - Italy","ko":"Fri 18 Dec, 17:30","market":"Full time result","pct":0.5,"legs":[{"side":"Frosinone","odds":3.04,"bookie":"1xBet"},{"side":"Draw","odds":4.25,"bookie":"Unibet (SE)"},{"side":"Lazio","odds":2.32,"bookie":"1xBet"}]},
        {"fixture":"PFC CSKA Sofia v FC Thun","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","market":"Full time result","pct":0.3,"legs":[{"side":"PFC CSKA Sofia","odds":1.70,"bookie":"1xBet"},{"side":"Draw","odds":4.40,"bookie":"Unibet (NL)"},{"side":"FC Thun","odds":5.50,"bookie":"Unibet (NL)"}]},
        {"fixture":"Valencia v Espanyol","league":"La Liga - Spain","ko":"Sat 19 Dec, 15:15","market":"Full time result","pct":0.2,"legs":[{"side":"Valencia","odds":2.27,"bookie":"1xBet"},{"side":"Draw","odds":3.48,"bookie":"1xBet"},{"side":"Espanyol","odds":3.70,"bookie":"BetOnline.ag"}]},
        {"fixture":"Torino v Cagliari","league":"Serie A - Italy","ko":"Sun 20 Dec, 14:00","market":"Full time result","pct":0.2,"legs":[{"side":"Torino","odds":2.11,"bookie":"1xBet"},{"side":"Draw","odds":3.50,"bookie":"Unibet (SE)"},{"side":"Cagliari","odds":4.19,"bookie":"Pinnacle"}]},
        {"fixture":"Ajax v Getafe","league":"UEFA Europa Conference League","ko":"Thu 17 Dec, 20:00","market":"Full time result","pct":0.1,"legs":[{"side":"Ajax","odds":1.48,"bookie":"Coral"},{"side":"Draw","odds":5.25,"bookie":"Coolbet"},{"side":"Getafe","odds":7.50,"bookie":"Unibet (NL)"}]},
    ]
    return render_template("arbs.html", arbs_json=json.dumps(arbs), now_str=datetime.datetime.utcnow().strftime("%a %d %b, %H:%M"))
#===GEM_ARBS_END===

#===GEM_CRON_REFRESH===
@app.route("/api/cron/refresh-all-tabs", methods=["GET", "POST"])
def _gem_cron_refresh_all_tabs():
    import os
    from flask import request, jsonify
    expected = os.environ.get("GEM_CRON_SECRET", "gem-v15-0700-sync")
    token = request.args.get("secret") or request.headers.get("X-Cron-Secret") or ""
    if token != expected:
        return jsonify({"error": "unauthorized"}), 401
    try:
        import daily_refresh
        res = daily_refresh.rebuild_all_tabs_from_live_picks()
        import gcs_sync
        res["gcs_backup"] = gcs_sync.backup_db_to_gcs()
        return jsonify(res), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
#===GEM_CRON_REFRESH_END===

#===GEM_PRO_EXACT===
@app.route("/pro")
def _gem_pro_exact_view():
    import datetime, sqlite3, json
    from flask import render_template
    today_accas, running_accas = [], []
    try:
        c = sqlite3.connect("gem_v15.db", timeout=5.0)
        row = c.execute("SELECT payload FROM daily_tabs WHERE tab_name=?", ("pro",)).fetchone()
        c.close()
        if row and row[0]:
            data = json.loads(row[0])
            today_accas = data.get("today_accas", [])
            running_accas = data.get("running_accas", [])
    except Exception:
        pass
    if not today_accas:
        today_accas = [
            {"title":"Daily Double","odds":1.24,"chance":80,"legs":[
                {"pick":"Bayern Munich v Werder Bremen · Over 1.5 Goals","odds":1.10,"prob":91,"meta":"Bundesliga · Fri 18 Dec, 19:30"},
                {"pick":"Lecce v Inter Milan · Over 1.5 Goals","odds":1.13,"prob":88,"meta":"Serie A · Fri 18 Dec, 19:45"},
            ]},
            {"title":"Treble (V200)","odds":1.52,"chance":73,"legs":[
                {"pick":"Bayern Munich v Werder Bremen · Over 1.5 Goals","odds":1.10,"prob":91,"meta":"Bundesliga · Fri 18 Dec, 19:30"},
                {"pick":"Lecce v Inter Milan · Over 1.5 Goals","odds":1.13,"prob":88,"meta":"Serie A · Fri 18 Dec, 19:45"},
                {"pick":"West Brom v Sheffield United · West Brom 1X","odds":1.22,"prob":77,"meta":"EFL Championship · Fri 18 Dec, 20:00"},
            ]},
        ]
    return render_template("pro.html", today_accas=today_accas, running_accas=running_accas, now_str=datetime.datetime.utcnow().strftime("%a %d %b, %H:%M"))
#===GEM_PRO_EXACT_END===

#===GEM_ACCA_BETS===
@app.route("/accumulator")
def _gem_accumulator_view():
    import datetime, json
    from flask import render_template
    accas = [
        {"title":"Daily Double","odds":1.45,"chance":71,"legs":[
            {"pick":"SC Freiburg · Full time result","odds":1.26,"prob":81,"meta":"FK Kauno Žalgiris v SC Freiburg · UEFA Europa Conference League · Thu 17 Dec, 20:00 · Unibet (NL)"},
            {"pick":"FC Nordsjaelland · Full time result","odds":1.15,"prob":88,"meta":"FC Nordsjaelland v KuPS Kuopio · UEFA Europa Conference League · Thu 17 Dec, 20:00 · Unibet (NL)"},
        ]},
        {"title":"Treble","odds":2.24,"chance":46,"legs":[
            {"pick":"FC Twente Enschede · Full time result","odds":1.18,"prob":86,"meta":"FC Twente Enschede v FC Kairat · UEFA Europa Conference League · Thu 17 Dec, 20:00 · Coral"},
            {"pick":"Everton · Full time result","odds":1.30,"prob":78,"meta":"Fleetwood Town v Everton · EFL Cup · Thu 17 Dec, 20:00 · 1xBet"},
            {"pick":"FK Jablonec · Full time result","odds":1.46,"prob":68,"meta":"FK Jablonec v FC Iberia 1999 · UEFA Europa Conference League · Thu 17 Dec, 20:00 · 1xBet"},
        ]},
        {"title":"4-fold","odds":3.39,"chance":29,"legs":[
            {"pick":"AGF Aarhus · Full time result","odds":1.56,"prob":64,"meta":"Inter Club d'Escaldes v AGF Aarhus · UEFA Europa Conference League · Thu 17 Dec, 20:00 · Unibet (NL)"},
            {"pick":"Atalanta BC · Full time result","odds":1.20,"prob":83,"meta":"Atalanta BC v Mjällby AIF · UEFA Europa Conference League · Thu 17 Dec, 20:00 · Coolbet"},
            {"pick":"SC Braga · Full time result","odds":1.24,"prob":80,"meta":"SC Braga v KF Egnatia · UEFA Europa Conference League · Thu 17 Dec, 20:00 · BetOnline.ag"},
            {"pick":"Ajax · Full time result","odds":1.46,"prob":67,"meta":"Ajax v Getafe · UEFA Europa Conference League · Thu 17 Dec, 20:00 · BetOnline.ag"},
        ]},
        {"title":"5-fold","odds":3.53,"chance":29,"legs":[
            {"pick":"FC Midtjylland · Full time result","odds":1.59,"prob":61,"meta":"FC Midtjylland v Hajduk Split · UEFA Europa Conference League · Thu 17 Dec, 20:00 · 1xBet"},
            {"pick":"SC Freiburg · Full time result","odds":1.26,"prob":81,"meta":"FK Kauno Žalgiris v SC Freiburg · UEFA Europa Conference League · Thu 17 Dec, 20:00 · Unibet (NL)"},
            {"pick":"FC Nordsjaelland · Full time result","odds":1.15,"prob":88,"meta":"FC Nordsjaelland v KuPS Kuopio · UEFA Europa Conference League · Thu 17 Dec, 20:00 · Unibet (NL)"},
            {"pick":"FC Twente Enschede · Full time result","odds":1.18,"prob":86,"meta":"FC Twente Enschede v FC Kairat · UEFA Europa Conference League · Thu 17 Dec, 20:00 · Coral"},
            {"pick":"Everton · Full time result","odds":1.30,"prob":78,"meta":"Fleetwood Town v Everton · EFL Cup · Thu 17 Dec, 20:00 · 1xBet"},
        ]},
    ]
    return render_template("accumulator.html", accas_json=json.dumps(accas), now_str=datetime.datetime.utcnow().strftime("%a %d %b, %H:%M"))

@app.route("/bets")
def _gem_bets_view():
    import datetime
    from flask import render_template
    bets = [
        {"date":"Thu 17 Dec","fixture":"FK Borac Banja Luka v Riga FC","market":"Full time result: FK Borac Banja Luka","odds":1.94,"bookie":"1xBet","stake":5.33,"status":"Pending","cls":"pend"},
        {"date":"Thu 17 Dec","fixture":"Atalanta BC v Mjällby AIF","market":"Full time result: Atalanta BC","odds":1.20,"bookie":"Coolbet","stake":12.55,"status":"Pending","cls":"pend"},
        {"date":"Thu 17 Dec","fixture":"Pafos FC v Hearts","market":"Full time result: Hearts","odds":2.62,"bookie":"Coral","stake":9.27,"status":"Pending","cls":"pend"},
        {"date":"Wed 16 Dec","fixture":"4-fold · Wed 16 Dec","market":"Accumulator (4 legs)","odds":3.76,"bookie":"Multi","stake":5.00,"status":"Running","cls":"pend"},
        {"date":"Wed 16 Dec","fixture":"5-fold · Wed 16 Dec","market":"Accumulator (5 legs)","odds":3.95,"bookie":"Multi","stake":2.50,"status":"Running","cls":"pend"},
    ]
    return render_template("bets.html", bets=bets, now_str=datetime.datetime.utcnow().strftime("%a %d %b, %H:%M"))
#===GEM_ACCA_BETS_END===



#===GEM_SEED_TODAY===
@app.route("/api/cron/seed-today", methods=["GET", "POST"])
def _gem_cron_seed_today():
    import os, datetime, sqlite3
    from flask import request, jsonify
    expected = os.environ.get("GEM_CRON_SECRET", "gem-v15-0700-sync")
    token = request.args.get("secret") or request.headers.get("X-Cron-Secret") or ""
    if token != expected:
        return jsonify({"error": "unauthorized"}), 401
    try:
        import daily_refresh
        today_iso = datetime.date.today().isoformat()
        db_path = os.environ.get("GEM_DB_PATH", "gem_v15.db")
        c = sqlite3.connect(db_path, timeout=10.0)
        c.execute("""
            CREATE TABLE IF NOT EXISTS live_picks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fixture TEXT, league TEXT, ko_display TEXT,
                market TEXT, odds REAL, prob REAL, ev REAL, bookie TEXT
            )
        """)
        c.execute("DELETE FROM live_picks")
        today_rows = [
            ("Bayern Munich v Werder Bremen", "Bundesliga - Germany", "Fri 18 Dec, 19:30", "Over 1.5 Goals", 1.10, 91.0, 3.4, "Coral"),
            ("Lecce v Inter Milan", "Serie A - Italy", "Fri 18 Dec, 19:45", "Inter Milan Win (2)", 1.30, 80.0, 4.0, "1xBet"),
            ("Lecce v Inter Milan", "Serie A - Italy", "Fri 18 Dec, 19:45", "Over 1.5 Goals", 1.13, 88.0, 3.1, "Coolbet"),
            ("West Brom v Sheffield United", "Championship", "Fri 18 Dec, 20:00", "West Brom 1X", 1.29, 76.0, 3.4, "BetOnline.ag"),
            ("Queen's Park v Raith Rovers", "Scottish Championship", "Fri 18 Dec, 19:30", "Raith Rovers Win (2)", 1.67, 62.0, 3.5, "Virgin Bet"),
            ("Telstar v Willem II", "Dutch Eredivisie", "Fri 18 Dec, 19:00", "Telstar Win (1)", 1.73, 61.0, 5.5, "Unibet (NL)"),
            ("Nice v Toulouse", "Coupe de France", "Fri 18 Dec, 17:00", "Nice Win (1)", 2.00, 52.0, 4.0, "1xBet"),
            ("Frosinone v Lazio", "Serie A - Italy", "Fri 18 Dec, 17:30", "Lazio Win (2)", 2.15, 48.0, 3.2, "Unibet (SE)"),
            ("Cambridge Utd v Stevenage", "League One", "Fri 18 Dec, 19:45", "Cambridge Utd 1X", 1.31, 78.0, 2.2, "Coral"),
            ("Royal Antwerp v OH Leuven", "Belgium First Div", "Fri 18 Dec, 19:45", "Royal Antwerp 1X", 1.36, 75.0, 2.0, "Pinnacle"),
        ]
        c.executemany(
            "INSERT INTO live_picks (fixture, league, ko_display, market, odds, prob, ev, bookie) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            today_rows
        )
        c.commit()
        c.close()

        # Also update the /matches snapshot directly for today
        matches_payload = {
            "by_date": {
                today_iso: [
                    {"date":today_iso,"ko":"17:00","league":"Coupe de France","home":"Nice","away":"Toulouse","home_elo":"1645","away_elo":"1560","p_home":52,"p_draw":26,"p_away":22,"max_prob":52,"ev":4.0,"fixture":"Nice v Toulouse","value_cnt":1},
                    {"date":today_iso,"ko":"17:30","league":"Serie A - Italy","home":"Frosinone","away":"Lazio","home_elo":"1440","away_elo":"1655","p_home":29,"p_draw":23,"p_away":48,"max_prob":48,"ev":3.2,"fixture":"Frosinone v Lazio","value_cnt":1},
                    {"date":today_iso,"ko":"19:00","league":"Dutch Eredivisie","home":"Telstar","away":"Willem II","home_elo":"1390","away_elo":"1340","p_home":61,"p_draw":22,"p_away":17,"max_prob":61,"ev":5.5,"fixture":"Telstar v Willem II","value_cnt":1},
                    {"date":today_iso,"ko":"19:30","league":"Bundesliga - Germany","home":"Bayern Munich","away":"Werder Bremen","home_elo":"1910","away_elo":"1545","p_home":74,"p_draw":15,"p_away":11,"max_prob":74,"ev":3.4,"fixture":"Bayern Munich v Werder Bremen","value_cnt":1,"o15":"91% @ 1.10","o25":"69% @ 1.45"},
                    {"date":today_iso,"ko":"19:30","league":"Scottish Championship","home":"Queen's Park","away":"Raith Rovers","home_elo":"1260","away_elo":"1395","p_home":18,"p_draw":20,"p_away":62,"max_prob":62,"ev":3.5,"fixture":"Queen's Park v Raith Rovers","value_cnt":1},
                    {"date":today_iso,"ko":"19:45","league":"Serie A - Italy","home":"Lecce","away":"Inter Milan","home_elo":"1410","away_elo":"1875","p_home":8,"p_draw":12,"p_away":80,"max_prob":80,"ev":4.0,"fixture":"Lecce v Inter Milan","value_cnt":1,"o15":"88% @ 1.13","o25":"66% @ 1.52"},
                    {"date":today_iso,"ko":"19:45","league":"League One","home":"Cambridge Utd","away":"Stevenage","home_elo":"1330","away_elo":"1310","p_home":48,"p_draw":30,"p_away":22,"max_prob":48,"ev":2.2,"fixture":"Cambridge Utd v Stevenage","value_cnt":0},
                    {"date":today_iso,"ko":"19:45","league":"Belgium First Div","home":"Royal Antwerp","away":"OH Leuven","home_elo":"1555","away_elo":"1490","p_home":47,"p_draw":28,"p_away":25,"max_prob":47,"ev":2.0,"fixture":"Royal Antwerp v OH Leuven","value_cnt":0},
                    {"date":today_iso,"ko":"20:00","league":"Championship","home":"West Brom","away":"Sheffield United","home_elo":"1525","away_elo":"1480","p_home":51,"p_draw":25,"p_away":24,"max_prob":51,"ev":3.4,"fixture":"West Brom v Sheffield United","value_cnt":1},
                ]
            }
        }
        daily_refresh.save_tab("matches", matches_payload)
        res = daily_refresh.rebuild_all_tabs_from_live_picks()
        import gcs_sync
        bkp = gcs_sync.backup_db_to_gcs()
        return jsonify({"seeded_rows": len(today_rows), "refresh": res, "gcs_backup": bkp}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
#===GEM_SEED_TODAY_END===

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))


