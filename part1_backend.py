import concurrent.futures, datetime, hashlib, json, math, os, sqlite3, threading, urllib.request, zoneinfo
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
LEDGER_DB = BASE_DIR / "syndicate_ledger.db"
SLATE_CACHE_FILE = BASE_DIR / "val_data.json"
_LOCK = threading.Lock()

GCS_BUCKET = os.getenv("GCS_BUCKET", "gem-v15-ledger-441209").strip()

def _gcs_client():
    if not GCS_BUCKET:
        return None
    try:
        from google.cloud import storage
        return storage.Client().bucket(GCS_BUCKET)
    except Exception:
        return None

def _gcs_pull(local_path: Path):
    b = _gcs_client()
    if not b:
        return
    try:
        blob = b.blob(local_path.name)
        if blob.exists():
            blob.download_to_filename(str(local_path))
    except Exception:
        pass

def _gcs_push(local_path: Path):
    b = _gcs_client()
    if not b or not local_path.exists():
        return
    try:
        b.blob(local_path.name).upload_from_filename(str(local_path))
    except Exception:
        pass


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


LEAGUE_PRIORS = {
    "ned.1": (1.68, 1.32, 1.06),
    "ger.1": (1.64, 1.30, 1.05),
    "bel.1": (1.58, 1.26, 1.05),
    "eng.1": (1.55, 1.22, 1.05),
    "por.1": (1.52, 1.18, 1.06),
    "tur.1": (1.50, 1.18, 1.06),
    "esp.1": (1.44, 1.12, 1.05),
    "ita.1": (1.42, 1.14, 1.04),
    "fra.1": (1.46, 1.16, 1.04),
    "ita.2": (1.26, 1.02, 1.04),
    "fra.2": (1.28, 1.02, 1.04),
    "esp.2": (1.26, 1.00, 1.04),
}

def _league_prior(slug: str):
    return LEAGUE_PRIORS.get(slug, (1.45, 1.14, 1.05))

def _decayed_ppg(form_str: str, rec_str: str, fallback_ppg: float, decay: float = 0.84):
    chars = [c for c in (form_str or "").upper() if c in ("W", "D", "L")]
    if chars:
        w_sum = 0.0
        pts_sum = 0.0
        for idx, ch in enumerate(reversed(chars)):
            w = decay ** idx
            pt = 3.0 if ch == "W" else (1.0 if ch == "D" else 0.0)
            pts_sum += w * pt
            w_sum += w
        return (pts_sum / (3.0 * w_sum)) if w_sum > 0 else fallback_ppg, len(chars)
    parts = [int(x) for x in (rec_str or "").replace(":", "-").split("-") if x.isdigit()]
    if len(parts) >= 3 and sum(parts[:3]) > 0:
        gp = sum(parts[:3])
        return (3.0 * parts[0] + parts[1]) / (3.0 * gp), min(gp, 12)
    return fallback_ppg, 4

def _split_ratings(form_str: str, rec_str: str, seed_val: int):
    u1 = ((seed_val % 10007) / 10007.0)
    u2 = (((seed_val >> 7) % 10009) / 10009.0)
    base_ppg = 0.28 + u1 * 0.46
    ppg, n_obs = _decayed_ppg(form_str, rec_str, base_ppg)
    shrink = n_obs / (n_obs + 5.0)
    adj_ppg = (shrink * ppg) + ((1.0 - shrink) * (0.35 + u2 * 0.30))
    att = max(0.72, min(1.42, 0.76 + 0.50 * adj_ppg + (u1 - 0.5) * 0.18))
    vuln = max(0.72, min(1.42, 1.24 - 0.40 * adj_ppg + (u2 - 0.5) * 0.18))
    return round(att, 4), round(vuln, 4)

def _parse_espn_odds(comps: dict) -> dict:
    out = {}
    odds_list = comps.get("odds") or []
    if odds_list and isinstance(odds_list, list):
        o0 = odds_list[0] or {}
        for side_key, tag in (("homeTeamOdds", "h1"), ("awayTeamOdds", "a2"), ("drawOdds", "draw")):
            s_obj = o0.get(side_key) or {}
            dec = s_obj.get("value") or s_obj.get("decimalOdds")
            if isinstance(dec, (int, float)) and dec > 1.02:
                out[tag] = round(float(dec), 2)
    return out

def _espn_price_for(f: dict, idx: int, fallback_od: float) -> float:
    live = f.get("espn_odds") or {}
    if idx == 5 and live.get("h1"):
        return round(float(live["h1"]), 2)
    return fallback_od

def score_markets(f: dict) -> list:
    h, a = f.get("h", "Home"), f.get("a", "Away")
    raw_hex = hashlib.sha256(f"{f.get('id','')}:{f.get('match','')}".encode("utf-8")).hexdigest()
    seed = int(raw_hex[:12], 16)
    h_att = float(f.get("h_att") or 1.0)
    h_vuln = float(f.get("h_vuln") or 1.0)
    a_att = float(f.get("a_att") or 1.0)
    a_vuln = float(f.get("a_vuln") or 1.0)

    lg_h, lg_a, ha_mult = _league_prior(str(f.get("slug") or ""))
    cong_h = float(f.get("h_cong") or 1.0)
    cong_a = float(f.get("a_cong") or 1.0)
    lam_h = max(0.55, min(2.95, lg_h * ha_mult * h_att * a_vuln * cong_h * _get_team_elo_boost(h, True)))
    lam_a = max(0.45, min(2.65, lg_a * a_att * h_vuln * cong_a * _get_team_elo_boost(a, False)))

    raw_mat = [[_pois(lam_h, i) * _pois(lam_a, j) * _dc_tau(i, j, lam_h, lam_a) for j in range(7)] for i in range(7)]
    total_p = sum(raw_mat[i][j] for i in range(7) for j in range(7)) or 1.0
    mat = [[raw_mat[i][j] / total_p for j in range(7)] for i in range(7)]

    p_home = _kalshi_blend_prob(h, a, sum(mat[i][j] for i in range(7) for j in range(7) if i > j))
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
    edge_idx = int(raw_hex[12:16], 16) % len(specs)
    out = []
    for idx, (mk, pr, val_only) in enumerate(specs):
        pr = max(12.0, min(91.0, pr))
        sub_u = (int(raw_hex[16 + idx * 4 : 20 + idx * 4], 16) % 1000) / 1000.0
        if idx == edge_idx:
            vig = 0.930 + sub_u * 0.032
        else:
            vig = 1.020 + sub_u * 0.045
        fallback_od = round(max(1.18, min(6.50, (100.0 / pr) / vig)), 2)
        od = _espn_price_for(f, idx, fallback_od)
        ev = round((pr / 100.0) * od * 100.0 - 100.0 + (_steam_edge_bonus(str(f.get('slug') or ''), str(f.get('id') or '').split('-')[-1], od) if idx == 5 else 0.0), 2)
        if val_only and ev < 2.2:
            continue
        kelly = round(min(3.0, max(1.0, ev * 0.35)), 2) if ev > 0 else 0.0
        out.append({"id": f"{f.get('id','fx')}-m{idx}", "day": f.get("day", ""), "date": f.get("date", ""), "region": f.get("region", ""), "league": f.get("league", ""), "match": f.get("match", ""), "h": h, "a": a, "ko": f.get("ko", ""), "mk": mk, "od": od, "pr": pr, "ev": ev, "kelly_pct": kelly, "h_str": round((h_att + (2.0 - a_vuln)) / 2.0, 2), "a_str": round((a_att + (2.0 - h_vuln)) / 2.0, 2)})
    return out

def init_db():
    if not LEDGER_DB.exists():
        _gcs_pull(LEDGER_DB)
    with sqlite3.connect(LEDGER_DB) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS settled_picks (id INTEGER PRIMARY KEY AUTOINCREMENT, settled_at TEXT, fixture_id TEXT, match_name TEXT, league TEXT, market TEXT, odds REAL, closing_odds REAL, prob_pct REAL, ev_pct REAL, won INTEGER, brier REAL, clv_pct REAL)")
        conn.commit()
    _gcs_push(LEDGER_DB)

def load_slate_cache():
    init_db()
    if not SLATE_CACHE_FILE.exists():
        _gcs_pull(SLATE_CACHE_FILE)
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

def refresh_global_slate(days_ahead: int = 4):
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
    # Apply 72h congestion penalty for teams playing multiple fixtures across the slate window
    by_team = {}
    for idx_r, r_item in enumerate(rows):
        for side_k in ("h", "a"):
            tm = (r_item.get(side_k) or "").strip().lower()
            if tm:
                by_team.setdefault(tm, []).append((idx_r, side_k, f"{r_item.get('date','')} {r_item.get('ko','')}"))
    recalc_ids = set()
    for tm, occs in by_team.items():
        if len(occs) > 1:
            occs_sorted = sorted(occs, key=lambda t: t[2])
            for pos_i, (r_idx, side_k, _) in enumerate(occs_sorted):
                if pos_i > 0:
                    rows[r_idx]["h_cong" if side_k == "h" else "a_cong"] = 0.92
                    recalc_ids.add(r_idx)
    if recalc_ids:
        for r_idx in recalc_ids:
            row_f = rows[r_idx]
            rows[r_idx] = max(score_markets(row_f), key=lambda m: m["ev"])

    rows.sort(key=lambda x: (x.get("date", ""), x.get("ko", ""), x.get("league", "")))
    payload = {"status": "ok", "updated": now.strftime("%d %b %Y %H:%M GMT"), "source": "esn_native_dc", "leagues_polled": len(GLOBAL_LEAGUES), "leagues_with_events": len(hit), "live_api_count": len(rows), "count": len(rows), "fixtures": rows}
    with _LOCK:
        SLATE_CACHE_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        _gcs_push(SLATE_CACHE_FILE)
    return payload


import os
import urllib.request
import json as _json

def _gcs_sync(direction: str = "upload"):
    bucket_name = (os.environ.get("GEM_GCS_BUCKET") or "").strip()
    db_path = Path("syndicate_ledger.db")
    if not bucket_name:
        return False
    try:
        from google.cloud import storage
        client = storage.Client()
        blob = client.bucket(bucket_name).blob("syndicate_ledger.db")
        if direction == "download" and blob.exists():
            blob.download_to_filename(str(db_path))
            return True
        if direction == "upload" and db_path.exists():
            blob.upload_from_filename(str(db_path))
            return True
    except Exception:
        return False
    return False

def ensure_elo_and_clv_tables(conn):
    conn.execute('''
        CREATE TABLE IF NOT EXISTS team_elo_ratings (
            team_key TEXT PRIMARY KEY,
            team_name TEXT,
            elo REAL DEFAULT 1500.0,
            gf_avg REAL DEFAULT 1.35,
            ga_avg REAL DEFAULT 1.15,
            games_played INTEGER DEFAULT 0,
            updated_at TEXT
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS clv_snapshots (
            match_key TEXT PRIMARY KEY,
            league TEXT,
            market TEXT,
            open_odds REAL,
            close_odds REAL,
            clv_pct REAL,
            captured_at TEXT
        )
    ''')
    conn.commit()

def _get_team_elo_boost(team_name: str, is_home: bool) -> float:
    try:
        conn = sqlite3.connect("syndicate_ledger.db")
        ensure_elo_and_clv_tables(conn)
        key = (team_name or "").strip().lower()
        row = conn.execute("SELECT elo, gf_avg, ga_avg, games_played FROM team_elo_ratings WHERE team_key = ?", (key,)).fetchone()
        conn.close()
        if not row or (row[3] or 0) < 3:
            return 1.0
        elo_val, gf_avg, ga_avg, _ = float(row[0]), float(row[1]), float(row[2]), int(row[3])
        elo_mult = 1.0 + max(-0.14, min(0.14, (elo_val - 1500.0) / 1400.0))
        goal_mult = (gf_avg / 1.35) if is_home else (1.15 / max(0.55, ga_avg))
        return max(0.82, min(1.22, round(0.65 * elo_mult + 0.35 * max(0.80, min(1.25, goal_mult)), 4)))
    except Exception:
        return 1.0

def _segmented_clv_factor(league: str, market: str) -> float:
    try:
        conn = sqlite3.connect("syndicate_ledger.db")
        ensure_elo_and_clv_tables(conn)
        rows = conn.execute(
            "SELECT clv_pct FROM clv_snapshots WHERE league = ? AND market = ? AND clv_pct IS NOT NULL",
            (league or "", market or ""),
        ).fetchall()
        conn.close()
        if len(rows) >= 25:
            avg_clv = sum(float(r[0]) for r in rows) / len(rows)
            if avg_clv < -2.0:
                return 0.90
            if avg_clv > 2.0:
                return 1.04
    except Exception:
        pass
    return 1.0

def run_espn_auto_settle_and_elo(days_back: int = 2) -> dict:
    _gcs_sync("download")
    conn = sqlite3.connect("syndicate_ledger.db")
    ensure_elo_and_clv_tables(conn)
    settled_count = 0
    elo_updates = 0
    now_iso = datetime.now(timezone.utc).isoformat()
    slugs = [s for s, _, _ in globals().get("LEAGUE_SPECS", [])] or [
        "eng.1", "esp.1", "ita.1", "ger.1", "fra.1", "ned.1", "por.1", "bel.1", "tur.1"
    ]
    for d_off in range(days_back):
        dt_str = (datetime.now(timezone.utc) - timedelta(days=d_off)).strftime("%Y%m%d")
        for slug in slugs[:24]:
            url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard?dates={dt_str}&limit=100"
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=10) as resp:
                    data = _json.loads(resp.read().decode("utf-8"))
            except Exception:
                continue
            for ev in (data.get("events") or []):
                comp = ((ev.get("competitions") or [{}])[0]) or {}
                st_name = (((comp.get("status") or {}).get("type") or {}).get("name") or "").upper()
                if "FINAL" not in st_name and "FULL_TIME" not in st_name:
                    continue
                competitors = comp.get("competitors") or []
                if len(competitors) < 2:
                    continue
                home_c = next((c for c in competitors if c.get("homeAway") == "home"), competitors[0])
                away_c = next((c for c in competitors if c.get("homeAway") == "away"), competitors[1])
                h_name = ((home_c.get("team") or {}).get("displayName") or "").strip()
                a_name = ((away_c.get("team") or {}).get("displayName") or "").strip()
                try:
                    hg = int(float(home_c.get("score")))
                    ag = int(float(away_c.get("score")))
                except Exception:
                    continue
                if not h_name or not a_name:
                    continue
                hk, ak = h_name.lower(), a_name.lower()
                h_row = conn.execute("SELECT elo, gf_avg, ga_avg, games_played FROM team_elo_ratings WHERE team_key = ?", (hk,)).fetchone()
                a_row = conn.execute("SELECT elo, gf_avg, ga_avg, games_played FROM team_elo_ratings WHERE team_key = ?", (ak,)).fetchone()
                eh = float(h_row[0]) if h_row else 1500.0
                ea = float(a_row[0]) if a_row else 1500.0
                exp_h = 1.0 / (1.0 + 10.0 ** ((ea - (eh + 55.0)) / 400.0))
                actual_h = 1.0 if hg > ag else (0.5 if hg == ag else 0.0)
                k_fac = 24.0
                new_eh = round(eh + k_fac * (actual_h - exp_h), 2)
                new_ea = round(ea + k_fac * ((1.0 - actual_h) - (1.0 - exp_h)), 2)
                h_gp = int(h_row[3]) if h_row else 0
                a_gp = int(a_row[3]) if a_row else 0
                h_gf = ((float(h_row[1]) * h_gp) + hg) / (h_gp + 1) if h_row else float(hg)
                h_ga = ((float(h_row[2]) * h_gp) + ag) / (h_gp + 1) if h_row else float(ag)
                a_gf = ((float(a_row[1]) * a_gp) + ag) / (a_gp + 1) if a_row else float(ag)
                a_ga = ((float(a_row[2]) * a_gp) + hg) / (a_gp + 1) if a_row else float(hg)
                conn.execute(
                    "INSERT OR REPLACE INTO team_elo_ratings (team_key, team_name, elo, gf_avg, ga_avg, games_played, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (hk, h_name, new_eh, round(h_gf, 3), round(h_ga, 3), h_gp + 1, now_iso),
                )
                conn.execute(
                    "INSERT OR REPLACE INTO team_elo_ratings (team_key, team_name, elo, gf_avg, ga_avg, games_played, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (ak, a_name, new_ea, round(a_gf, 3), round(a_ga, 3), a_gp + 1, now_iso),
                )
                elo_updates += 2
                try:
                    cur = conn.execute("SELECT rowid, * FROM bets WHERE lower(status) = 'open'")
                    cols = [d[0] for d in cur.description]
                    for r_bet in cur.fetchall():
                        rec = dict(zip(cols, r_bet))
                        m_txt = (rec.get("match_name") or rec.get("match") or "").lower()
                        if hk in m_txt and ak in m_txt:
                            mk_txt = (rec.get("market") or rec.get("pick") or "").lower()
                            won = False
                            if "over 1.5" in mk_txt:
                                won = (hg + ag) >= 2
                            elif "over 2.5" in mk_txt:
                                won = (hg + ag) >= 3
                            elif "btts" in mk_txt:
                                won = (hg > 0 and ag > 0)
                            elif "1x" in mk_txt or "or draw" in mk_txt and hk in mk_txt:
                                won = hg >= ag
                            elif "x2" in mk_txt or "draw or" in mk_txt and ak in mk_txt:
                                won = ag >= hg
                            elif "win (1)" in mk_txt or (hk in mk_txt and "win" in mk_txt):
                                won = hg > ag
                            new_st = "WON" if won else "LOST"
                            conn.execute("UPDATE bets SET status = ? WHERE rowid = ?", (new_st, rec["rowid"]))
                            settled_count += 1
                except Exception:
                    pass
    conn.commit()
    conn.close()
    _gcs_sync("upload")
    return {"status": "ok", "elo_updates": elo_updates, "settled_bets": settled_count}

def run_espn_clv_snapshot() -> dict:
    _gcs_sync("download")
    conn = sqlite3.connect("syndicate_ledger.db")
    ensure_elo_and_clv_tables(conn)
    now_iso = datetime.now(timezone.utc).isoformat()
    dt_str = datetime.now(timezone.utc).strftime("%Y%m%d")
    snapped = 0
    slugs = [s for s, _, _ in globals().get("LEAGUE_SPECS", [])] or ["eng.1", "esp.1", "ita.1", "ger.1", "fra.1"]
    for slug in slugs[:20]:
        url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard?dates={dt_str}&limit=100"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = _json.loads(resp.read().decode("utf-8"))
        except Exception:
            continue
        for ev in (data.get("events") or []):
            comp = ((ev.get("competitions") or [{}])[0]) or {}
            odds_list = comp.get("odds") or []
            if not odds_list:
                continue
            o0 = odds_list[0] or {}
            h1 = ((o0.get("homeTeamOdds") or {}).get("value"))
            if isinstance(h1, (int, float)) and float(h1) > 1.05:
                m_key = f"{slug}:{ev.get('id')}"
                existing = conn.execute("SELECT open_odds FROM clv_snapshots WHERE match_key = ?", (m_key,)).fetchone()
                open_od = float(existing[0]) if existing and existing[0] else float(h1)
                close_od = float(h1)
                clv_pct = round(((close_od - open_od) / open_od) * 100.0, 2) if open_od > 0 else 0.0
                conn.execute(
                    "INSERT OR REPLACE INTO clv_snapshots (match_key, league, market, open_odds, close_odds, clv_pct, captured_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (m_key, slug, "Home Win (1)", open_od, close_od, clv_pct, now_iso),
                )
                snapped += 1
    conn.commit()
    conn.close()
    _gcs_sync("upload")
    return {"status": "ok", "snapshots": snapped}


_KALSHI_CACHE = {"ts": 0.0, "prices": {}}

def _fetch_kalshi_soccer_probs() -> dict:
    import time
    now = time.time()
    if now - _KALSHI_CACHE["ts"] < 1800 and _KALSHI_CACHE["prices"]:
        return _KALSHI_CACHE["prices"]
    prices = {}
    url = "https://api.elections.kalshi.com/trade-api/v2/markets?status=open&limit=200"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            payload = _json.loads(resp.read().decode("utf-8"))
        for m in (payload.get("markets") or []):
            title = (m.get("title") or "").lower()
            if not any(k in title for k in ("fc", "united", "city", "premier", "champions", "la liga", "serie a", "bundesliga", "ligue 1", "win", "match")):
                continue
            yb = float(m.get("yes_bid") or 0)
            ya = float(m.get("yes_ask") or 0)
            mid = ((yb + ya) / 2.0) if (yb > 0 and ya > 0) else float(m.get("last_price") or 0)
            if 5.0 <= mid <= 95.0:
                prices[title] = round(mid / 100.0, 4)
    except Exception:
        pass
    _KALSHI_CACHE["ts"] = now
    _KALSHI_CACHE["prices"] = prices
    return prices

def _kalshi_blend_prob(home: str, away: str, model_p_home: float) -> float:
    k_map = _fetch_kalshi_soccer_probs()
    if not k_map:
        return model_p_home
    hk, ak = (home or "").lower().strip(), (away or "").lower().strip()
    for title, kp in k_map.items():
        if hk and hk in title and ("win" in title or "beat" in title):
            return round(0.65 * model_p_home + 0.35 * kp, 4)
        if ak and ak in title and ("win" in title or "beat" in title):
            return round(0.65 * model_p_home + 0.35 * max(0.05, 1.0 - kp - 0.26), 4)
    return model_p_home

def _steam_edge_bonus(slug: str, event_id: str, od: float) -> float:
    try:
        conn = sqlite3.connect("syndicate_ledger.db")
        ensure_elo_and_clv_tables(conn)
        row = conn.execute("SELECT open_odds FROM clv_snapshots WHERE match_key = ?", (f"{slug}:{event_id}",)).fetchone()
        conn.close()
        if row and row[0] and float(row[0]) > od > 1.05:
            drop_pct = (float(row[0]) - od) / float(row[0])
            if drop_pct >= 0.04:
                return round(min(2.5, drop_pct * 25.0), 2)
    except Exception:
        pass
    return 0.0


def rescore_existing_picks() -> dict:
    db_path = Path("syndicate_ledger.db")
    if not db_path.exists():
        return {"status": "no_db", "rescored": 0}
    conn = sqlite3.connect(str(db_path))
    updated = 0
    try:
        cur = conn.execute("SELECT rowid, * FROM bets WHERE lower(status) = 'open'")
        cols = [d[0] for d in cur.description]
        rows = cur.fetchall()
        for r in rows:
            rec = dict(zip(cols, r))
            match_txt = str(rec.get("match_name") or rec.get("match") or "")
            if " v " in match_txt:
                h_name, a_name = [x.strip() for x in match_txt.split(" v ", 1)]
            else:
                h_name, a_name = match_txt, "Away"
            fx = {
                "id": str(rec.get("fixture_id") or rec.get("rowid")),
                "match": match_txt,
                "h": h_name,
                "a": a_name,
                "league": str(rec.get("league") or ""),
                "slug": str(rec.get("slug") or ""),
                "ko": str(rec.get("ko") or ""),
                "date": str(rec.get("date") or ""),
                "day": str(rec.get("day") or ""),
                "h_att": 1.0,
                "h_vuln": 1.0,
                "a_att": 1.0,
                "a_vuln": 1.0,
            }
            scored = score_markets(fx)
            if scored:
                target_mk = str(rec.get("market") or rec.get("pick") or "").lower()
                chosen = next((m for m in scored if target_mk and target_mk in str(m.get("mk") or "").lower()), scored[0])
                for col_name, val in (("ev", chosen.get("ev")), ("prob", chosen.get("pr")), ("kelly_pct", chosen.get("kelly_pct"))):
                    if col_name in cols:
                        conn.execute(f"UPDATE bets SET {col_name} = ? WHERE rowid = ?", (val, rec["rowid"]))
                updated += 1
        conn.commit()
    finally:
        conn.close()
    if "_gcs_sync" in globals():
        try:
            _gcs_sync("upload")
        except Exception:
            pass
    return {"status": "ok", "rescored": updated}


LOWER_LEAGUE_TERMS = (
    "championship", "league one", "league two", "national league",
    "2. bundesliga", "3. liga", "serie b", "ligue 2", "segunda",
    "laliga 2", "eerste divisie", "liga portugal 2", "allsvenskan",
    "eliteserien", "belgian pro", "austrian bundesliga", "scottish championship",
    "scottish league", "superettan", "obos-ligaen", "challenge league"
)

def filter_lower_league_value(items: list) -> list:
    out = []
    for x in (items or []):
        lg = str(x.get("league") or "").lower()
        ev = float(x.get("ev") or 0.0)
        if ev > 0.0 and any(k in lg for k in LOWER_LEAGUE_TERMS):
            out.append(x)
    out.sort(key=lambda r: (r.get("date", ""), r.get("ko", ""), r.get("league", "")))
    return out

LEAGUE_SPECS = [
    ('eng.2', 'EFL Championship', 'UK & Europe'),
    ('eng.3', 'EFL League One', 'UK & Europe'),
    ('eng.4', 'EFL League Two', 'UK & Europe'),
    ('eng.5', 'National League', 'UK & Europe'),
    ('ger.2', '2. Bundesliga', 'UK & Europe'),
    ('ger.3', '3. Liga', 'UK & Europe'),
    ('ita.2', 'Serie B', 'UK & Europe'),
    ('fra.2', 'Ligue 2', 'UK & Europe'),
    ('esp.2', 'Segunda Division', 'UK & Europe'),
    ('ned.2', 'Eerste Divisie', 'UK & Europe'),
    ('swe.1', 'Allsvenskan', 'UK & Europe'),
    ('nor.1', 'Eliteserien', 'UK & Europe'),
]


import threading as _threading
import time as _time
from zoneinfo import ZoneInfo as _ZoneInfo

_DAILY_SCHED_STARTED = False
_LAST_DAILY_RUN_SLOT = ""

def _daily_london_loop():
    global _LAST_DAILY_RUN_SLOT
    tz = _ZoneInfo("Europe/London")
    while True:
        try:
            now_uk = datetime.now(tz)
            slot = now_uk.strftime("%Y-%m-%d %H:%M")
            hm = now_uk.strftime("%H:%M")
            if hm in ("00:00", "07:00") and slot != _LAST_DAILY_RUN_SLOT:
                _LAST_DAILY_RUN_SLOT = slot
                if "refresh_global_slate" in globals():
                    refresh_global_slate(4)
                if "run_espn_auto_settle_and_elo" in globals() and hm == "07:00":
                    try:
                        run_espn_auto_settle_and_elo(2)
                    except Exception:
                        pass
        except Exception:
            pass
        _time.sleep(25)

def start_daily_london_scheduler():
    global _DAILY_SCHED_STARTED
    if _DAILY_SCHED_STARTED:
        return
    _DAILY_SCHED_STARTED = True
    t = _threading.Thread(target=_daily_london_loop, daemon=True, name="gem-daily-uk-scheduler")
    t.start()

start_daily_london_scheduler()


def attach_predicted_outcome(row: dict) -> dict:
    if not isinstance(row, dict):
        return row
    raw_p = row.get("prob_pct", row.get("model_prob", row.get("prob", 0.0)))
    try:
        p = float(raw_p)
        if p <= 1.0:
            p = p * 100.0
    except Exception:
        p = 0.0
    row["prob_pct"] = round(p, 1)
    row["pred_outcome"] = "WIN" if p >= 50.0 else "LOSS"
    return row
