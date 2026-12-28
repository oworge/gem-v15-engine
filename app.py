import re
import os
import json
import math
import shutil
import sqlite3
import tempfile
import urllib.request
from datetime import datetime, timezone, timedelta
from concurrent.futures import ThreadPoolExecutor
from flask import Flask, jsonify, request, render_template, redirect

app = Flask(__name__)

# === GEM_GCS_SYNC ===
try:
    import gcs_sync as _gem_gcs_sync
    _GCS_BOOT = _gem_gcs_sync.restore_db_from_gcs()
except Exception as _gcs_e:
    _GCS_BOOT = {"status": "error", "error": str(_gcs_e)}

@app.route("/api/cron/backup-db", methods=["GET", "POST"])
def _gem_cron_backup_db():
    expected = os.environ.get("GEM_CRON_SECRET", "gem-v15-0700-sync")
    token = request.args.get("secret") or request.headers.get("X-Cron-Secret") or ""
    if token != expected:
        return jsonify({"error": "unauthorized"}), 401
    try:
        import gcs_sync
        return jsonify(gcs_sync.backup_db_to_gcs()), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
# === GEM_GCS_SYNC_END ===


def resolve_db():
    for p in (os.environ.get("LEDGER_DB_PATH", ""), "/mnt/ledger/syndicate_ledger.db", "/tmp/syndicate_ledger.db"):
        if not p:
            continue
        try:
            d = os.path.dirname(p)
            if d:
                os.makedirs(d, exist_ok=True)
            t = p + ".probe"
            open(t, "w").close()
            os.remove(t)
            return p
        except Exception:
            continue
    return "/tmp/syndicate_ledger.db"


DB = resolve_db()


def now_u():
    return datetime.now(timezone.utc)


@app.before_request
def _gem_ensure_dates():
    if getattr(_gem_ensure_dates, "_done", False):
        return
    _gem_ensure_dates._done = True
    try:
        today = datetime.utcnow().strftime("%Y-%m-%d")
        conn = sqlite3.connect(DB, timeout=10.0)
        conn.execute(
            "UPDATE live_picks SET fixture_date = ? WHERE fixture_date IS NULL OR TRIM(fixture_date) = ''",
            (today,),
        )
        conn.commit()
        conn.close()
    except Exception:
        pass


def db_init():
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
    c.execute("DELETE FROM live_picks WHERE market LIKE '%AH%'")
    c.commit()
    c.close()


def safe_goals(comp_obj):
    sc = comp_obj.get("score", 0)
    if isinstance(sc, dict):
        sc = sc.get("value", 0)
    try:
        return float(sc or 0)
    except Exception:
        return 0.0


def ml_to_dec(ml):
    try:
        m = float(ml)
        return round(1.0 + m / 100.0, 2) if m > 0 else round(1.0 + 100.0 / abs(m), 2)
    except Exception:
        return None


def shin_devig(odds_list):
    if not odds_list or any(o is None or o <= 1.01 for o in odds_list):
        return None
    qs = [1.0 / o for o in odds_list]
    S = sum(qs)
    if S <= 1.0:
        return [q / S for q in qs]
    if S > 1.15:
        return None
    lo, hi = 0.0, 0.45
    for _ in range(25):
        z = 0.5 * (lo + hi)
        ps = [(math.sqrt(z * z + 4.0 * (1.0 - z) * (q * q / S)) - z) / (2.0 * (1.0 - z)) for q in qs]
        if sum(ps) > 1.0:
            lo = z
        else:
            hi = z
    tot = sum(ps)
    return [p / tot for p in ps]


def build_team_ratings(days_back=14):
    n = now_u()
    atk, dfn, cnt = {}, {}, {}
    urls = [
        f"https://site.api.espn.com/apis/site/v2/sports/soccer/all/scoreboard?dates={(n - timedelta(days=d)).strftime('%Y%m%d')}&limit=300"
        for d in range(1, days_back + 1)
    ]

    def grab(u):
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            return json.loads(urllib.request.urlopen(req, timeout=6).read().decode()).get("events", [])
        except Exception:
            return []

    with ThreadPoolExecutor(max_workers=4) as ex:
        for evs in ex.map(grab, urls):
            for ev in evs:
                if ev.get("status", {}).get("type", {}).get("state") != "post":
                    continue
                ts = ev.get("competitions", [{}])[0].get("competitors", [])
                hm = next((t for t in ts if t.get("homeAway") == "home"), None)
                aw = next((t for t in ts if t.get("homeAway") == "away"), None)
                if not hm or not aw:
                    continue
                hn, an = hm["team"]["displayName"], aw["team"]["displayName"]
                hs, as_ = safe_goals(hm), safe_goals(aw)
                atk[hn] = atk.get(hn, 1.35) * 0.88 + hs * 0.12
                dfn[hn] = dfn.get(hn, 1.35) * 0.88 + as_ * 0.12
                atk[an] = atk.get(an, 1.35) * 0.88 + as_ * 0.12
                dfn[an] = dfn.get(an, 1.35) * 0.88 + hs * 0.12
                cnt[hn] = cnt.get(hn, 0) + 1
                cnt[an] = cnt.get(an, 0) + 1
    return atk, dfn, cnt


def dc_tau(i, j, lh, la, rho=-0.11):
    if i == 0 and j == 0:
        return 1.0 - lh * la * rho
    if i == 0 and j == 1:
        return 1.0 + lh * rho
    if i == 1 and j == 0:
        return 1.0 + la * rho
    if i == 1 and j == 1:
        return 1.0 - rho
    return 1.0


def score_all_markets(dt, lg, h, a, lam, ratings, mkt_odds):
    atk, dfn, cnt = ratings
    lg_avg = lam / 2.0
    lh = round(min(3.4, max(0.45, (atk.get(h, lg_avg) / lg_avg) * (dfn.get(a, lg_avg) / lg_avg) * lg_avg * 1.12)), 3)
    la = round(min(3.1, max(0.40, (atk.get(a, lg_avg) / lg_avg) * (dfn.get(h, lg_avg) / lg_avg) * lg_avg * 0.90)), 3)
    tot = lh + la
    pm = [
        [
            dc_tau(i, j, lh, la)
            * (math.exp(-lh) * (lh ** i) / math.factorial(i))
            * (math.exp(-la) * (la ** j) / math.factorial(j))
            for j in range(7)
        ]
        for i in range(7)
    ]
    z = sum(sum(r) for r in pm)
    pm = [[c / z for c in r] for r in pm]
    ph = sum(pm[i][j] for i in range(7) for j in range(7) if i > j)
    pd = sum(pm[i][i] for i in range(7))
    pa = sum(pm[i][j] for i in range(7) for j in range(7) if i < j)
    cands = [
        ("Home Win", ph, f"Dixon-Coles ({lh:.2f} vs {la:.2f} xG): {h} home supremacy."),
        ("Away Win", pa, f"Dixon-Coles ({lh:.2f} vs {la:.2f} xG): {a} away edge."),
        ("1X", ph + pd, f"Dixon-Coles ({lh:.2f} vs {la:.2f} xG): Home Double Chance buffer."),
        ("X2", pa + pd, f"Dixon-Coles ({lh:.2f} vs {la:.2f} xG): Away Double Chance buffer."),
        ("Over 1.5 Goals", sum(pm[i][j] for i in range(7) for j in range(7) if i + j >= 2), f"Combined {tot:.2f} xG clears 2+ goals."),
        ("Over 2.5 Goals", sum(pm[i][j] for i in range(7) for j in range(7) if i + j >= 3), f"High-tempo {tot:.2f} xG clears 3+ goals."),
        ("Under 3.5 Goals", sum(pm[i][j] for i in range(7) for j in range(7) if i + j <= 3), f"Controlled {tot:.2f} xG stays under 4 goals."),
        ("BTTS Yes", sum(pm[i][j] for i in range(1, 7) for j in range(1, 7)), "Both teams project on scoresheet."),
        ("Home Over 0.5 Goals", 1.0 - math.exp(-lh), f"{h} ({lh:.2f} xG) projected to score."),
        ("Away Over 0.5 Goals", 1.0 - math.exp(-la), f"{a} ({la:.2f} xG) projected to score."),
        ("Home DNB", ph / max(0.01, ph + pa), f"Draw No Bet eliminates stalemate risk for {h}."),
    ]
    out = []
    for mkt, raw_p, why in cands:
        pr = round(raw_p * 100.0, 1)
        if not (63.0 <= pr <= 96.5):
            continue
        if mkt in mkt_odds:
            bk, fp = mkt_odds[mkt]
            fo = round(1.0 / max(0.01, fp), 2)
            tag = f"[Shin Live: {fo:.2f} vs {bk:.2f}]"
        else:
            fo = round(100.0 / pr, 2)
            bk = round(fo * 1.046, 2)
            tag = f"[Benchmark: {fo:.2f} vs {bk:.2f}]"
        ev = round((raw_p * bk - 1.0) * 100.0, 1)
        if ev >= 3.0 and bk >= 1.50:
            out.append((
                dt[:10], dt[11:16], dt, lg, f"{h} vs. {a}", mkt, mkt,
                f"{why} {tag}", bk, fo, pr, ev, round(min(1.5, max(0.5, ev * 0.25)), 2)
            ))

    seen_k = set()
    dedup_out = []
    for row in out:
        k = (row[2], row[4], row[5])
        if k not in seen_k:
            seen_k.add(k)
            dedup_out.append(row)
    return dedup_out


def seed():
    db_init()
    n = now_u()
    ns = n.strftime("%Y-%m-%d %H:%M")
    ratings = build_team_ratings(14)
    rows = []
    for d in (0, 1):
        ds = (n + timedelta(days=d)).strftime("%Y%m%d")
        try:
            req = urllib.request.Request(
                f"https://site.api.espn.com/apis/site/v2/sports/soccer/all/scoreboard?dates={ds}&limit=300",
                headers={"User-Agent": "Mozilla/5.0"},
            )
            evs = json.loads(urllib.request.urlopen(req, timeout=8).read().decode()).get("events", [])
        except Exception:
            evs = []
        for ev in evs:
            try:
                if ev.get("status", {}).get("type", {}).get("state") != "pre":
                    continue
                dt = ev.get("date", "")[:16].replace("T", " ")
                if dt <= ns:
                    continue
                comp = ev.get("competitions", [{}])[0]
                ts = comp.get("competitors", [])
                hm = next((t for t in ts if t.get("homeAway") == "home"), None)
                aw = next((t for t in ts if t.get("homeAway") == "away"), None)
                if not hm or not aw:
                    continue
                lg = (
                    (ev.get("league") or {}).get("name")
                    or (ev.get("season") or {}).get("slug", "").replace("-", " ").title()
                    or "Global Football"
                )
                mkt_odds = {}
                for od in (comp.get("odds") or []):
                    ho = ml_to_dec((od.get("homeTeamOdds") or {}).get("moneyLine"))
                    do_ = ml_to_dec((od.get("drawOdds") or {}).get("moneyLine"))
                    ao = ml_to_dec((od.get("awayTeamOdds") or {}).get("moneyLine"))
                    if ho and do_ and ao:
                        sp = shin_devig([ho, do_, ao])
                        if sp:
                            if ho > mkt_odds.get("Home Win", (0, 0))[0]:
                                mkt_odds["Home Win"] = (ho, sp[0])
                            if ao > mkt_odds.get("Away Win", (0, 0))[0]:
                                mkt_odds["Away Win"] = (ao, sp[2])
                            if sp[0] + sp[1] > 0.05 and "1X" not in mkt_odds:
                                mkt_odds["1X"] = (round(0.96 / (sp[0] + sp[1]), 2), sp[0] + sp[1])
                            if sp[2] + sp[1] > 0.05 and "X2" not in mkt_odds:
                                mkt_odds["X2"] = (round(0.96 / (sp[2] + sp[1]), 2), sp[2] + sp[1])
                    ou = od.get("overUnder")
                    ov, un = ml_to_dec(od.get("overOdds")), ml_to_dec(od.get("underOdds"))
                    if ou in (1.5, 2.5, 3.5) and ov and un:
                        sp_ou = shin_devig([ov, un])
                        if sp_ou:
                            lbl = "Under 3.5 Goals" if ou == 3.5 else f"Over {ou} Goals"
                            pr_b, fp_b = (un, sp_ou[1]) if ou == 3.5 else (ov, sp_ou[0])
                            if pr_b > mkt_odds.get(lbl, (0, 0))[0]:
                                mkt_odds[lbl] = (pr_b, fp_b)
                rows.extend(score_all_markets(dt, lg, hm["team"]["displayName"], aw["team"]["displayName"], 2.82, ratings, mkt_odds))
            except Exception:
                continue
    c = sqlite3.connect(DB, timeout=15.0)
    c.execute("DELETE FROM live_picks")
    c.executemany(
        "INSERT INTO live_picks (fixture_date,ko,ko_display,league,fixture,market,selection,rationale,odds,fair_odds,prob,ev,kelly) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        rows,
    )
    c.execute("DELETE FROM live_picks WHERE market LIKE '%AH%'")
    c.commit()
    c.close()
    return len(rows)


@app.route("/health")
def health():
    return jsonify({"status": "ok", "db": DB})


@app.route("/")
def _gem_redirect_home():
    return redirect("/pro")


@app.route("/classic-board")
def index():
    return render_template("index.html")


@app.route("/api/scan-status")
def scan_status():
    db_init()
    cut = now_u().strftime("%Y-%m-%d %H:%M")
    c = sqlite3.connect(DB, timeout=15.0)
    tot = c.execute(
        "SELECT COUNT(*) FROM live_picks WHERE ko_display >= ? AND odds >= 1.50 AND ev >= 3.0", (cut,)
    ).fetchone()[0]
    lgs = c.execute(
        "SELECT COUNT(DISTINCT league) FROM live_picks WHERE ko_display >= ? AND odds >= 1.50 AND ev >= 3.0", (cut,)
    ).fetchone()[0]
    c.close()
    return jsonify({"active_leagues_count": lgs, "total_picks": tot})


@app.route("/api/gem-feed")
def gem_feed():
    db_init()
    cut = now_u().strftime("%Y-%m-%d %H:%M")
    c = sqlite3.connect(DB, timeout=15.0)
    c.row_factory = sqlite3.Row
    rows = [
        dict(x)
        for x in c.execute(
            """SELECT * FROM live_picks
               WHERE ko_display >= ?
                 AND odds >= 1.50
                 AND ev >= 3.0
               ORDER BY ko_display ASC, prob DESC""",
            (cut,),
        ).fetchall()
    ]
    try:
        b_rows = [dict(x) for x in c.execute("SELECT * FROM bets ORDER BY id DESC LIMIT 100").fetchall()]
    except Exception:
        b_rows = []
    c.close()
    return jsonify({"utc_now": now_u().strftime("%Y-%m-%d %H:%M UTC"), "picks": rows, "bets": b_rows})


@app.route("/api/daily-slips")
def daily_slips():
    db_init()
    cut = now_u().strftime("%Y-%m-%d %H:%M")
    c = sqlite3.connect(DB, timeout=15.0)
    c.row_factory = sqlite3.Row
    rows = [
        dict(x)
        for x in c.execute(
            """SELECT * FROM live_picks
               WHERE ko_display >= ?
                 AND odds >= 1.50
                 AND ev >= 3.0
               ORDER BY prob DESC, ev DESC""",
            (cut,),
        ).fetchall()
    ]

    def build(pool, n, used):
        out, lgs = [], set()
        for r in pool:
            if r["fixture"] in used or r["league"] in lgs:
                continue
            out.append(r)
            used.add(r["fixture"])
            lgs.add(r["league"])
            if len(out) == n:
                break
        co = round(math.prod(float(x["odds"]) for x in out), 2) if out else 1.0
        jp = round(math.prod(float(x["prob"]) / 100.0 for x in out) * 100.0, 1) if out else 0.0
        return out, co, jp

    used = set()
    s1, o1, p1 = build([r for r in rows if any(k in r["selection"].lower() for k in ("over 1.5", "1x", "x2"))], 3, used)
    s2, o2, p2 = build(sorted(rows, key=lambda x: x["prob"] * x["ev"], reverse=True), 4, used)
    s3, o3, p3 = build([r for r in rows if r["ko"] >= "15:00"], 4, used)
    c.close()
    return jsonify({
        "utc": now_u().strftime("%Y-%m-%d %H:%M GMT"),
        "total_exposure_pct": 3.50,
        "slips": [
            {"id": "SLIP_1", "name": "Slip 1: Core Phase 1 Anchor (3-Fold)", "legs": s1, "odds": o1, "prob": p1, "stake_pct": 1.50},
            {"id": "SLIP_2", "name": "Slip 2: Perfect Value Multi-League (4-Fold)", "legs": s2, "odds": o2, "prob": p2, "stake_pct": 1.15},
            {"id": "SLIP_3", "name": "Slip 3: Afternoon & Evening Edge (4-Fold)", "legs": s3, "odds": o3, "prob": p3, "stake_pct": 0.85},
        ],
    })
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
    db_init()
    data = request.get_json(force=True) or {}
    picks = data.get("picks", [])
    c = sqlite3.connect(DB, timeout=15.0)
    for p in picks:
        c.execute(
            """INSERT INTO live_picks
               (fixture_date,ko,ko_display,league,fixture,market,selection,rationale,odds,fair_odds,prob,ev,kelly)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                p.get("fixture_date"), p.get("ko"), p.get("ko_display"), p.get("league"),
                p.get("fixture"), p.get("market"), p.get("selection"), p.get("rationale"),
                p.get("odds"), p.get("fair_odds"), p.get("prob"), p.get("ev"), p.get("kelly"),
            ),
        )
    c.execute("DELETE FROM live_picks WHERE market LIKE '%AH%'")
    c.commit()
    c.close()
    return jsonify({"status": "ok", "ingested": len(picks)})


@app.route("/api/bets", methods=["GET", "POST"])
def bets():
    db_init()
    c = sqlite3.connect(DB, timeout=15.0)
    c.row_factory = sqlite3.Row
    if request.method == "POST":
        d = request.get_json(force=True) or {}
        for l in d.get("legs", []):
            c.execute(
                "INSERT INTO bets_ledger (placed_at,fixture,league,market,taken_odds,prob,stake_pct) VALUES (?,?,?,?,?,?,?)",
                (
                    now_u().strftime("%Y-%m-%d %H:%M"), l.get("fixture"), l.get("league"),
                    l.get("selection"), l.get("odds"), l.get("prob"), d.get("stake_pct", 1.0),
                ),
            )
    c.commit()
    rows = [dict(x) for x in c.execute("SELECT * FROM bets_ledger ORDER BY id DESC").fetchall()]
    c.close()
    return jsonify({"bets": rows})


@app.route("/api/settle-daily")
def settle_daily():
    db_init()
    n = now_u()
    res_map = {}
    for d in (0, 1, 2):
        ds = (n - timedelta(days=d)).strftime("%Y%m%d")
        try:
            req = urllib.request.Request(
                f"https://site.api.espn.com/apis/site/v2/sports/soccer/all/scoreboard?dates={ds}&limit=300",
                headers={"User-Agent": "Mozilla/5.0"},
            )
            for ev in json.loads(urllib.request.urlopen(req, timeout=8).read().decode()).get("events", []):
                if ev.get("status", {}).get("type", {}).get("state") != "post":
                    continue
                ts = ev.get("competitions", [{}])[0].get("competitors", [])
                hm = next((t for t in ts if t.get("homeAway") == "home"), None)
                aw = next((t for t in ts if t.get("homeAway") == "away"), None)
                if hm and aw:
                    res_map[f"{hm['team']['displayName']} vs. {aw['team']['displayName']}"] = (
                        safe_goals(hm), safe_goals(aw)
                    )
        except Exception:
            continue
    c = sqlite3.connect(DB, timeout=15.0)
    c.row_factory = sqlite3.Row
    settled = [dict(x) for x in c.execute("SELECT * FROM bets_ledger WHERE result IN ('WON','LOST')").fetchall()]
    c.close()

    def stats(sub):
        if not sub:
            return {"n": 0, "brier": None, "ece": None, "hit_pct": None, "roi_pct": None}
        bs = sum(((float(x["prob"]) / 100.0) - (1.0 if x["result"] == "WON" else 0.0)) ** 2 for x in sub) / len(sub)
        avg_p = sum(float(x["prob"]) / 100.0 for x in sub) / len(sub)
        hit = sum(1.0 for x in sub if x["result"] == "WON") / len(sub)
        pnl = sum((float(x["taken_odds"]) - 1.0 if x["result"] == "WON" else -1.0) for x in sub) / len(sub)
        return {"n": len(sub), "brier": round(bs, 4), "ece": round(abs(avg_p - hit), 4), "hit_pct": round(hit * 100, 1), "roi_pct": round(pnl * 100, 1)}

    return jsonify({
        "n_settled": len(settled),
        "target_n": 200,
        "progress_pct": round(min(100.0, len(settled) / 2.0), 1),
        "overall": stats(settled),
        "by_market": {
            "Over 1.5 Goals": stats([x for x in settled if x["market"] == "Over 1.5 Goals"]),
            "Double Chance": stats([x for x in settled if x["market"] in ("1X", "X2", "12")]),
            "1X2 Straight Win": stats([x for x in settled if x["market"] in ("Home Win", "Away Win")]),
        },
    })


@app.route("/api/picks_by_date")
def api_picks_by_date():
    target = (request.args.get("date") or datetime.now(timezone.utc).strftime("%Y-%m-%d")).strip()
    rows_out, dates_found = [], set()
    try:
        c = sqlite3.connect(DB, timeout=15.0)
        c.row_factory = sqlite3.Row
        cur = c.cursor
