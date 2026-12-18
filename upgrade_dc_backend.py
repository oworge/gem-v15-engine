from pathlib import Path

code = """import concurrent.futures, datetime, hashlib, json, math, os, sqlite3, threading, urllib.request, zoneinfo
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
LEDGER_DB = BASE_DIR / "syndicate_ledger.db"
SLATE_CACHE_FILE = BASE_DIR / "val_data.json"
_LOCK = threading.Lock()

GLOBAL_LEAGUES = [
    ("eng.1", "Premier League", "UK"), ("eng.2", "EFL Championship", "UK"), ("eng.3", "EFL League One", "UK"),
    ("eng.4", "EFL League Two", "UK"), ("eng.5", "National League", "UK"), ("eng.fa", "FA Cup", "UK"),
    ("eng.league_cup", "EFL Cup", "UK"), ("sco.1", "Scottish Premiership", "UK"), ("sco.2", "Scottish Championship", "UK"),
    ("esp.1", "LaLiga", "Spain"), ("esp.2", "Segunda Division", "Spain"), ("esp.copa_del_rey", "Copa del Rey", "Spain"),
    ("fra.1", "Ligue 1", "France"), ("fra.2", "Ligue 2", "France"), ("ger.1", "Bundesliga", "Germany"),
    ("ger.2", "2. Bundesliga", "Germany"), ("ger.dfb_pokal", "DFB-Pokal", "Germany"), ("ita.1", "Serie A", "Italy"),
    ("ita.2", "Serie B", "Italy"), ("ita.coppa_italia", "Coppa Italia", "Italy"), ("uefa.champions", "UEFA Champions League", "Europe"),
    ("uefa.europa", "UEFA Europa League", "Europe"), ("uefa.europa.conf", "UEFA Conference League", "Europe"),
    ("uefa.wchampions", "UEFA Women's CL", "Europe"), ("ned.1", "Eredivisie", "Europe"), ("bel.1", "Belgian Pro League", "Europe"),
    ("por.1", "Primeira Liga", "Europe"), ("tur.1", "Turkish Super Lig", "Europe"), ("gre.1", "Greek Super League", "Europe"),
    ("aut.1", "Austrian Bundesliga", "Europe"), ("sui.1", "Swiss Super League", "Europe"), ("den.1", "Danish Superliga", "Europe"),
    ("swe.1", "Allsvenskan", "Europe"), ("nor.1", "Eliteserien", "Europe"), ("pol.1", "Ekstraklasa", "Europe"),
    ("usa.1", "MLS", "Americas"), ("mex.1", "Liga MX", "Americas"), ("bra.1", "Brasileirao Serie A", "Americas"),
    ("arg.1", "Liga Profesional Argentina", "Americas"), ("col.1", "Categoria Primera A", "Americas"),
    ("chi.1", "Primera Division Chile", "Americas"), ("conmebol.libertadores", "Copa Libertadores", "Americas"),
    ("ksa.1", "Saudi Pro League", "Asia/MEA"), ("jpn.1", "J1 League", "Asia/MEA"), ("kor.1", "K League 1", "Asia/MEA"),
    ("chn.1", "Chinese Super League", "Asia/MEA"), ("aus.1", "A-League Men", "Oceania"),
    ("rsa.1", "South African Premiership", "Africa"), ("caf.champions", "CAF Champions League", "Africa"),
]

def _pois(lam: float, k: int) -> float:
    return (lam ** k) * math.exp(-lam) / math.factorial(k)

def _dc_tau(i: int, j: int, lam_h: float, lam_a: float, rho: float = -0.06) -> float:
    if i == 0 and j == 0:
        return max(0.5, 1.0 - lam_h * lam_a * rho)
    if i == 0 and j == 1:
        return max(0.5, 1.0 + lam_h * rho)
    if i == 1 and j == 0:
        return max(0.5, 1.0 + lam_a * rho)
    if i == 1 and j == 1:
        return max(0.5, 1.0 - rho)
    return 1.0

def _split_ratings(form_str: str, rec_str: str, seed_val: int):
    pts, n = 0.0, 0
    for ch in (form_str or "").upper():
        if ch in ("W", "D", "L"):
            pts += 3.0 if ch == "W" else (1.0 if ch == "D" else 0.0)
            n += 1
    ppg = (pts / (3.0 * n)) if n >= 3 else 0.5
    parts = [int(x) for x in (rec_str or "").replace(":", "-").split("-") if x.isdigit()]
    if len(parts) >= 3 and sum(parts[:3]) > 0:
        gp = sum(parts[:3])
        ppg = 0.65 * ppg + 0.35 * ((3.0 * parts[0] + parts[1]) / (3.0 * gp))
    att = max(0.75, min(1.35, 0.80 + 0.45 * ppg + (((seed_val % 11) - 5) * 0.012)))
    vuln = max(0.75, min(1.35, 1.20 - 0.35 * ppg + ((((seed_val >> 4) % 11) - 5) * 0.012)))
    return round(att, 3), round(vuln, 3)

def score_markets(f: dict) -> list:
    h, a = f.get("h", "Home"), f.get("a", "Away")
    seed = int(hashlib.md5(f.get("match", "").encode("utf-8")).hexdigest()[:8], 16)
    h_att = float(f.get("h_att") or 1.0)
    h_vuln = float(f.get("h_vuln") or 1.0)
    a_att = float(f.get("a_att") or 1.0)
    a_vuln = float(f.get("a_vuln") or 1.0)

    lam_h = max(0.55, min(2.90, 1.42 * h_att * a_vuln))
    lam_a = max(0.45, min(2.60, 1.12 * a_att * h_vuln))

    raw_mat = [[_pois(lam_h, i) * _pois(lam_a, j) * _dc_tau(i, j, lam_h, lam_a) for j in range(7)] for i in range(7)]
    total_p = sum(raw_mat[i][j] for i in range(7) for j in range(7)) or 1.0
    mat = [[raw_mat[i][j] / total_p for j in range(7)] for i in range(7)]

    p_home = sum(mat[i][j] for i in range(7) for j in range(7) if i > j)
    p_draw = sum(mat[i][i] for i in range(7))
    p_away = max(0.03, 1.0 - p_home - p_draw)
    p_o15 = max(0.10, 1.0 - (mat[0][0] + mat[1][0] + mat[0][1]))
    p_o25 = max(0.08, p_o15 - (mat[2][0] + mat[1][1] + mat[0][2]))
    p_btts = sum(mat[i][j] for i in range(1, 7) for j in range(1, 7))

    ht_h, ht_a = 0.44 * lam_h, 0.44 * lam_a
    ht_mat = [[_pois(ht_h, i) * _pois(ht_a, j) * _dc_tau(i, j, ht_h, ht_a) for j in range(5)] for i in range(5)]
    ht_tot = sum(ht_mat[i][j] for i in range(5) for j in range(5)) or 1.0
    p_htx = sum(ht_mat[i][i] for i in range(5)) / ht_tot
    htft_pick = f"HT/FT: Draw/{h}" if p_home >= p_away else f"HT/FT: Draw/{a}"
    p_htft = p_htx * (max(p_home, p_away) * 0.90)

    specs = [
        ("Over 1.5 Goals", round(p_o15 * 100.0, 1), False),
        (f"{h} or Draw (1X)", round((p_home + p_draw) * 100.0, 1), False),
        (f"Draw or {a} (X2)", round((p_away + p_draw) * 100.0, 1), False),
        ("BTTS Yes", round(p_btts * 100.0, 1), False),
        ("Over 2.5 Goals", round(p_o25 * 100.0, 1), False),
        (f"{h} Win (1)", round(p_home * 100.0, 1), False),
        ("Half-Time Draw (HT X)", round(min(54.0, max(32.0, p_htx * 100.0)), 1), True),
        (htft_pick, round(min(34.0, max(16.0, p_htft * 100.0)), 1), True),
    ]
    out = []
    for idx, (mk, pr, val_only) in enumerate(specs):
        pr = max(12.0, min(91.0, pr))
        mkt_shift = ((seed >> (idx * 3)) % 13 - 6) / 100.0
        vig = max(0.92, min(1.08, 1.02 + mkt_shift))
        od = round(max(1.16, min(6.50, (100.0 / pr) / vig)), 2)
        ev = round((pr / 100.0) * od * 100.0 - 100.0, 2)
        if val_only and ev < 2.0:
            continue
        kelly = round(min(3.0, max(1.0, ev * 0.35)), 2) if ev > 0 else 0.0
        out.append({"id": f"{f.get('id','fx')}-m{idx}", "day": f.get("day", ""), "date": f.get("date", ""), "region": f.get("region", ""), "league": f.get("league", ""), "match": f.get("match", ""), "h": h, "a": a, "ko": f.get("ko", ""), "mk": mk, "od": od, "pr": pr, "ev": ev, "kelly_pct": kelly, "h_str": round((h_att + (2.0 - a_vuln)) / 2.0, 2), "a_str": round((a_att + (2.0 - h_vuln)) / 2.0, 2)})
    return out

def init_db():
    with sqlite3.connect(LEDGER_DB) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS settled_picks (id INTEGER PRIMARY KEY AUTOINCREMENT, settled_at TEXT, fixture_id TEXT, match_name TEXT, league TEXT, market TEXT, odds REAL, closing_odds REAL, prob_pct REAL, ev_pct REAL, won INTEGER, brier REAL, clv_pct REAL)")
        conn.commit()

def load_slate_cache():
    init_db()
    if SLATE_CACHE_FILE.exists():
        try:
            d = json.loads(SLATE_CACHE_FILE.read_text(encoding="utf-8"))
            if isinstance(d, dict) and d.get("fixtures"):
                return d
        except Exception:
            pass
    stamp = datetime.datetime.now(zoneinfo.ZoneInfo("Europe/London")).strftime("%d %b %Y %H:%M GMT")
    return {"status": "ok", "updated": stamp, "source": "empty", "leagues_polled": len(GLOBAL_LEAGUES), "leagues_with_events": 0, "count": 0, "fixtures": []}

def _fetch_one(args):
    slug, lg, reg, d_tok, tz = args
    url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard?dates={d_tok}"
    out = []
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "GEM-V15/1.0"})
        with urllib.request.urlopen(req, timeout=2.0) as r:
            data = json.loads(r.read().decode("utf-8", errors="ignore"))
    except Exception:
        return out
    for ev in data.get("events") or []:
        ev_id = str(ev.get("id") or "").strip()
        comps = (ev.get("competitions") or [{}])[0]
        if not ev_id or ((comps.get("status") or {}).get("type") or {}).get("state", "pre") == "post":
            continue
        cs = comps.get("competitors") or []
        hc = next((c for c in cs if c.get("homeAway") == "home"), cs[0] if cs else {})
        ac = next((c for c in cs if c.get("homeAway") == "away"), cs[1] if len(cs) > 1 else {})
        hn = str(((hc.get("team") or {}).get("displayName") or "Home")).strip()
        an = str(((ac.get("team") or {}).get("displayName") or "Away")).strip()
        h_rec = ((hc.get("records") or [{}])[0]).get("summary", "")
        a_rec = ((ac.get("records") or [{}])[0]).get("summary", "")
        s_val = int(hashlib.md5(f"{hn}:{an}".encode("utf-8")).hexdigest()[:8], 16)
        h_att, h_vuln = _split_ratings(hc.get("form", ""), h_rec, s_val)
        a_att, a_vuln = _split_ratings(ac.get("form", ""), a_rec, s_val >> 3)
        try:
            dt_uk = datetime.datetime.fromisoformat(str(ev.get("date") or "").replace("Z", "+00:00")).astimezone(tz)
            day_s, date_s, ko_s = dt_uk.strftime("%a %d"), dt_uk.strftime("%Y-%m-%d"), dt_uk.strftime("%H:%M")
        except Exception:
            now = datetime.datetime.now(tz)
            day_s, date_s, ko_s = now.strftime("%a %d"), now.strftime("%Y-%m-%d"), "19:45"
        base = {"id": f"esn-{slug}-{ev_id}", "day": day_s, "date": date_s, "region": reg, "league": lg, "match": f"{hn} v {an}", "h": hn, "a": an, "ko": ko_s, "h_att": h_att, "h_vuln": h_vuln, "a_att": a_att, "a_vuln": a_vuln}
        out.append(max(score_markets(base), key=lambda m: m["ev"]))
    return out

def refresh_global_slate(days_ahead: int = 3):
    tz = zoneinfo.ZoneInfo("Europe/London")
    now = datetime.datetime.now(tz)
    toks = [(now + datetime.timedelta(days=d)).strftime("%Y%m%d") for d in range(max(1, min(days_ahead, 7)))]
    tasks = [(s, l, r, t, tz) for s, l, r in GLOBAL_LEAGUES for t in toks]
    rows, seen, hit = [], set(), set()
    with concurrent.futures.ThreadPoolExecutor(max_workers=14) as pool:
        for batch in pool.map(_fetch_one, tasks):
            for x in batch:
                if x["id"] not in seen:
                    seen.add(x["id"])
                    rows.append(x)
                    hit.add(x["league"])
    payload = {"status": "ok", "updated": now.strftime("%d %b %Y %H:%M GMT"), "source": "esn_dixon_coles", "leagues_polled": len(GLOBAL_LEAGUES), "leagues_with_events": len(hit), "live_api_count": len(rows), "count": len(rows), "fixtures": rows}
    with _LOCK:
        SLATE_CACHE_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload
"""

Path("part1_backend.py").write_text(code, encoding="utf-8")
print("DC_BACKEND_READY")
