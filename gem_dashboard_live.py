import concurrent.futures
import datetime
import json
import sqlite3
import threading
import urllib.request
import zoneinfo
from pathlib import Path
from flask import jsonify, request

BASE_DIR = Path(__file__).resolve().parent
LEDGER_DB = BASE_DIR / "syndicate_ledger.db"
SLATE_CACHE_FILE = BASE_DIR / "val_data.json"
_LOCK = threading.Lock()

GLOBAL_LEAGUES = [
    ("eng.1", "Premier League", "UK"),
    ("eng.2", "EFL Championship", "UK"),
    ("eng.3", "EFL League One", "UK"),
    ("eng.4", "EFL League Two", "UK"),
    ("eng.fa", "FA Cup", "UK"),
    ("eng.league_cup", "EFL Cup", "UK"),
    ("sco.1", "Scottish Premiership", "UK"),
    ("esp.1", "LaLiga", "Spain"),
    ("esp.2", "Segunda Division", "Spain"),
    ("fra.1", "Ligue 1", "France"),
    ("fra.2", "Ligue 2", "France"),
    ("ger.1", "Bundesliga", "Germany"),
    ("ger.2", "2. Bundesliga", "Germany"),
    ("ita.1", "Serie A", "Italy"),
    ("ita.2", "Serie B", "Italy"),
    ("uefa.champions", "UEFA Champions League", "Europe"),
    ("uefa.europa", "UEFA Europa League", "Europe"),
    ("uefa.europa.conf", "UEFA Conference League", "Europe"),
    ("uefa.wchampions", "UEFA Women's CL", "Europe"),
    ("ned.1", "Eredivisie", "Europe"),
    ("bel.1", "Belgian Pro League", "Europe"),
    ("por.1", "Primeira Liga", "Europe"),
    ("tur.1", "Turkish Super Lig", "Europe"),
    ("usa.1", "MLS", "Americas"),
    ("mex.1", "Liga MX", "Americas"),
    ("bra.1", "Brasileirao Serie A", "Americas"),
    ("arg.1", "Liga Profesional Argentina", "Americas"),
    ("ksa.1", "Saudi Pro League", "ROW"),
    ("jpn.1", "J1 League", "ROW"),
    ("aus.1", "A-League Men", "ROW"),
]

SEED_FIXTURES = [
    {"id": "fx-1", "day": "Wed 09", "date": "2026-12-09", "region": "UK", "league": "Premier League", "match": "Arsenal v Liverpool", "h": "Arsenal", "a": "Liverpool", "ko": "20:00", "mk": "Over 1.5 Goals", "od": 1.28, "pr": 82.0, "ev": 4.96, "kelly_pct": 1.5, "source": "seed"},
    {"id": "fx-2", "day": "Wed 09", "date": "2026-12-09", "region": "Europe", "league": "UEFA Champions League", "match": "Bayern Munich v Inter Milan", "h": "Bayern Munich", "a": "Inter Milan", "ko": "20:00", "mk": "BTTS Yes", "od": 1.62, "pr": 66.0, "ev": 6.92, "kelly_pct": 1.4, "source": "seed"},
    {"id": "fx-3", "day": "Thu 10", "date": "2026-12-10", "region": "Europe", "league": "UEFA Europa League", "match": "Tottenham v Roma", "h": "Tottenham", "a": "Roma", "ko": "20:00", "mk": "Over 2.5 Goals", "od": 1.80, "pr": 60.0, "ev": 8.00, "kelly_pct": 1.25, "source": "seed"},
    {"id": "fx-4", "day": "Thu 10", "date": "2026-12-10", "region": "Spain", "league": "LaLiga", "match": "Real Madrid v Sevilla", "h": "Real Madrid", "a": "Sevilla", "ko": "20:30", "mk": "Real Madrid (1)", "od": 1.45, "pr": 73.0, "ev": 5.85, "kelly_pct": 1.5, "source": "seed"},
    {"id": "fx-5", "day": "Fri 11", "date": "2026-12-11", "region": "Germany", "league": "Bundesliga", "match": "Borussia Dortmund v VfB Stuttgart", "h": "Borussia Dortmund", "a": "VfB Stuttgart", "ko": "19:30", "mk": "Over 2.5 Goals", "od": 1.68, "pr": 64.0, "ev": 7.52, "kelly_pct": 1.3, "source": "seed"},
]


def _init_db():
    with sqlite3.connect(LEDGER_DB) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS settled_picks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                settled_at TEXT,
                fixture_id TEXT,
                match_name TEXT,
                league TEXT,
                market TEXT,
                odds REAL,
                closing_odds REAL,
                prob_pct REAL,
                ev_pct REAL,
                won INTEGER,
                brier REAL,
                clv_pct REAL
            )
            """
        )
        conn.commit()


def _load_slate_cache():
    _init_db()
    if SLATE_CACHE_FILE.exists():
        try:
            data = json.loads(SLATE_CACHE_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("fixtures"), list) and data["fixtures"]:
                return data
        except Exception:
            pass
    tz = zoneinfo.ZoneInfo("Europe/London")
    stamp = datetime.datetime.now(tz).strftime("%d %b %Y %H:%M GMT")
    return {
        "status": "ok",
        "updated": stamp,
        "source": "seed_slate",
        "leagues_polled": len(GLOBAL_LEAGUES),
        "leagues_with_events": 0,
        "count": len(SEED_FIXTURES),
        "fixtures": list(SEED_FIXTURES),
    }


def _save_slate_cache(payload: dict):
    with _LOCK:
        SLATE_CACHE_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _fetch_league_day(args):
    slug, league_label, region_label, d_tok, tz = args
    url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard?dates={d_tok}"
    out = []
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "GEM-V15-Engine/1.0"})
        with urllib.request.urlopen(req, timeout=2.0) as resp:
            payload = json.loads(resp.read().decode("utf-8", errors="ignore"))
    except Exception:
        return out

    for ev in payload.get("events") or []:
        ev_id = str(ev.get("id") or "").strip()
        if not ev_id:
            continue
        comps = (ev.get("competitions") or [{}])[0]
        state = ((comps.get("status") or {}).get("type") or {}).get("state", "pre")
        if state == "post":
            continue
        competitors = comps.get("competitors") or []
        home_c = next((c for c in competitors if c.get("homeAway") == "home"), competitors[0] if competitors else {})
        away_c = next((c for c in competitors if c.get("homeAway") == "away"), competitors[1] if len(competitors) > 1 else {})
        h_name = str(((home_c.get("team") or {}).get("displayName") or "Home")).strip()
        a_name = str(((away_c.get("team") or {}).get("displayName") or "Away")).strip()
        try:
            dt_uk = datetime.datetime.fromisoformat(str(ev.get("date") or "").replace("Z", "+00:00")).astimezone(tz)
            day_str, date_str, ko_str = dt_uk.strftime("%a %d"), dt_uk.strftime("%Y-%m-%d"), dt_uk.strftime("%H:%M")
        except Exception:
            now_uk = datetime.datetime.now(tz)
            day_str, date_str, ko_str = now_uk.strftime("%a %d"), now_uk.strftime("%Y-%m-%d"), "19:45"

        odds_val = 1.32
        prob_val = 79.0
        ev_val = round((prob_val / 100.0) * odds_val * 100.0 - 100.0, 2)
        out.append({
            "id": f"esn-{slug}-{ev_id}",
            "day": day_str,
            "date": date_str,
            "region": region_label,
            "league": league_label,
            "match": f"{h_name} v {a_name}",
            "h": h_name,
            "a": a_name,
            "ko": ko_str,
            "mk": "Over 1.5 Goals",
            "od": odds_val,
            "pr": prob_val,
            "ev": ev_val,
            "kelly_pct": 1.25,
            "source": "esn_live_api",
        })
    return out


def refresh_global_slate(days_ahead: int = 3):
    tz = zoneinfo.ZoneInfo("Europe/London")
    now_uk = datetime.datetime.now(tz)
    date_tokens = [(now_uk + datetime.timedelta(days=d)).strftime("%Y%m%d") for d in range(max(1, min(days_ahead, 7)))]
    tasks = [
        (slug, league_label, region_label, d_tok, tz)
        for slug, league_label, region_label in GLOBAL_LEAGUES
        for d_tok in date_tokens
    ]
    live_rows = []
    seen = set()
    leagues_hit = set()
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
        for batch in pool.map(_fetch_league_day, tasks):
            for row in batch:
                if row["id"] not in seen:
                    seen.add(row["id"])
                    live_rows.append(row)
                    leagues_hit.add(row["league"])

    merged = list(live_rows)
    seen_matches = {r["match"].strip().lower() for r in merged}
    for s in SEED_FIXTURES:
        if s["match"].strip().lower() not in seen_matches:
            merged.append(dict(s))

    payload = {
        "status": "ok",
        "updated": now_uk.strftime("%d %b %Y %H:%M GMT"),
        "source": "esn_global_cron",
        "leagues_polled": len(GLOBAL_LEAGUES),
        "leagues_with_events": len(leagues_hit),
        "live_api_count": len(live_rows),
        "count": len(merged),
        "fixtures": merged,
    }
    _save_slate_cache(payload)
    return payload


def _build_value_slip(fixtures, min_ev: float = 2.0, limit: int = 30):
    picks = []
    for f in fixtures or []:
        ev = float(f.get("ev") or 0.0)
        if ev >= min_ev:
            od = float(f.get("od") or 1.25)
            pr = float(f.get("pr") or 75.0)
            picks.append({
                "id": f.get("id", ""),
                "day": f.get("day", ""),
                "ko": f.get("ko", ""),
                "region": f.get("region", ""),
                "league": f.get("league", ""),
                "match": f.get("match", ""),
                "mk": f.get("mk", "Over 1.5 Goals"),
                "od": od,
                "pr": pr,
                "ev": round(ev, 2),
                "kelly_pct": float(f.get("kelly_pct") or 1.0),
            })
    picks.sort(key=lambda x: x["ev"], reverse=True)
    top_picks = picks[:limit]
    three_fold = top_picks[:3]
    three_fold_odds = round(
        (three_fold[0]["od"] * three_fold[1]["od"] * three_fold[2]["od"]) if len(three_fold) == 3 else 0.0,
        2,
    )
    return {
        "status": "ok",
        "count": len(top_picks),
        "total_positive_ev": len(picks),
        "three_fold_odds": three_fold_odds,
        "three_fold": three_fold,
        "picks": top_picks,
    }


def _build_model_audit(fixtures, picks):
    _init_db()
    with sqlite3.connect(LEDGER_DB) as conn:
        rows = conn.execute("SELECT won, brier, clv_pct FROM settled_picks").fetchall()
    settled_count = len(rows)
    avg_brier = round(sum(r[1] for r in rows if r[1] is not None) / settled_count, 4) if settled_count else None
    avg_clv = round(sum(r[2] for r in rows if r[2] is not None) / settled_count, 2) if settled_count else None
    sharpness = round(sum(float(f.get("pr") or 75.0) for f in fixtures) / max(1, len(fixtures)), 2) if fixtures else 0.0
    return {
        "status": "ok",
        "fixtures_evaluated": len(fixtures or []),
        "positive_ev_count": len(picks or []),
        "avg_sharpness": sharpness,
        "independent_xg_coverage_pct": 0.0,
        "settled_sample_size": settled_count,
        "avg_brier_score": avg_brier,
        "avg_clv_pct": avg_clv,
    }


def _render_dashboard_html():
    slate_data = _load_slate_cache()
    fixtures = slate_data.get("fixtures") or []
    slip_data = _build_value_slip(fixtures)
    audit_data = _build_model_audit(fixtures, slip_data["picks"])

    slip_rows = "".join(
        f"<tr><td>{p['day']} {p['ko']}</td><td>{p['league']}</td><td>{p['match']}</td><td><b>{p['mk']}</b></td><td>{p['od']:.2f}</td><td>{p['pr']:.1f}%</td><td><b>+{p['ev']:.2f}%</b></td><td>{p['kelly_pct']:.2f}%</td></tr>"
        for p in slip_data["picks"][:25]
    )
    slate_rows = "".join(
        f"<tr><td>{f.get('day','')} {f.get('ko','')}</td><td>{f.get('region','')}</td><td>{f.get('league','')}</td><td>{f.get('match','')}</td><td>{f.get('mk','')}</td><td>{float(f.get('od') or 0):.2f}</td></tr>"
        for f in fixtures[:40]
    )
    audit_rows = "".join(
        f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in audit_data.items()
    )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>GEM V15 Engine — Global Slate, Value Slip & Model Audit</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; background: #0b1120; color: #e2e8f0; margin: 0; padding: 24px; }}
    .wrap {{ max-width: 1180px; margin: 0 auto; }}
    .top {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: 18px; }}
    h1 {{ margin: 0; font-size: 24px; color: #f8fafc; }}
    .meta {{ color: #94a3b8; font-size: 13px; }}
    .btn {{ background: #2563eb; color: #fff; border: 0; border-radius: 8px; padding: 9px 14px; font-weight: 600; cursor: pointer; }}
    .btn:hover {{ background: #1d4ed8; }}
    .cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; margin-bottom: 22px; }}
    .card {{ background: #111827; border: 1px solid #1f2937; border-radius: 10px; padding: 14px; }}
    .card .lbl {{ font-size: 12px; color: #94a3b8; text-transform: uppercase; }}
    .card .val {{ font-size: 20px; font-weight: 700; color: #f8fafc; margin-top: 4px; }}
    .tabs {{ display: flex; gap: 8px; margin-bottom: 14px; }}
    .tab {{ background: #111827; color: #cbd5e1; border: 1px solid #1f2937; border-radius: 8px; padding: 8px 14px; cursor: pointer; font-weight: 600; }}
    .tab.active {{ background: #1e3a8a; border-color: #3b82f6; color: #fff; }}
    .panel {{ display: none; background: #111827; border: 1px solid #1f2937; border-radius: 10px; padding: 16px; overflow-x: auto; }}
    .panel.active {{ display: block; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
    th, td {{ border-bottom: 1px solid #1f2937; padding: 8px 10px; text-align: left; }}
    th {{ color: #93c5fd; background: #0f172a; }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div>
        <h1>GEM V15 Engine</h1>
        <div class="meta">Updated: <span id="upd-stamp">{slate_data.get('updated','')}</span> · Leagues: {slate_data.get('leagues_with_events',0)}/{slate_data.get('leagues_polled',len(GLOBAL_LEAGUES))}</div>
      </div>
      <button class="btn" onclick="runCronUpdate()">Refresh Global Slate (ESN)</button>
    </div>

    <div class="cards">
      <div class="card"><div class="lbl">Slate Fixtures</div><div class="val" id="c-fixtures">{len(fixtures)}</div></div>
      <div class="card"><div class="lbl">+EV Value Picks</div><div class="val" id="c-picks">{slip_data['total_positive_ev']}</div></div>
      <div class="card"><div class="lbl">3-Fold Odds</div><div class="val">{slip_data['three_fold_odds']}</div></div>
      <div class="card"><div class="lbl">Settled Sample</div><div class="val">{audit_data['settled_sample_size']}</div></div>
    </div>

    <div class="tabs">
      <button class="tab active" onclick="showTab('slip', this)">Value Slip</button>
      <button class="tab" onclick="showTab('audit', this)">Model Audit</button>
      <button class="tab" onclick="showTab('slate', this)">Global Slate</button>
    </div>

    <div id="slip" class="panel active">
      <table>
        <thead><tr><th>KO</th><th>League</th><th>Match</th><th>Market</th><th>Odds</th><th>Prob</th><th>EV</th><th>Kelly</th></tr></thead>
        <tbody>{slip_rows or '<tr><td colspan="8">No picks</td></tr>'}</tbody>
      </table>
    </div>

    <div id="audit" class="panel">
      <table>
        <thead><tr><th>Audit Metric</th><th>Value</th></tr></thead>
        <tbody>{audit_rows}</tbody>
      </table>
    </div>

    <div id="slate" class="panel">
      <table>
        <thead><tr><th>KO</th><th>Region</th><th>League</th><th>Match</th><th>Market</th><th>Odds</th></tr></thead>
        <tbody>{slate_rows or '<tr><td colspan="6">No fixtures</td></tr>'}</tbody>
      </table>
    </div>
  </div>
  <script>
    function showTab(id, btn) {{
      document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
      document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
      document.getElementById(id).classList.add('active');
      btn.classList.add('active');
    }}
    async function runCronUpdate() {{
      const btn = event.target;
      btn.disabled = true;
      btn.textContent = 'Refreshing...';
      try {{
        await fetch('/cron/global-daily-update?days=3', {{ method: 'POST' }});
        window.location.
Set-Location C:\Users\georg\gem-v15-live

Set-Content -Path part1_backend.py -Encoding utf8 -Value @'
import concurrent.futures
import datetime
import json
import sqlite3
import threading
import urllib.request
import zoneinfo
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
LEDGER_DB = BASE_DIR / "syndicate_ledger.db"
SLATE_CACHE_FILE = BASE_DIR / "val_data.json"
_LOCK = threading.Lock()

GLOBAL_LEAGUES = [
    ("eng.1", "Premier League", "UK"), ("eng.2", "EFL Championship", "UK"),
    ("eng.3", "EFL League One", "UK"), ("eng.4", "EFL League Two", "UK"),
    ("eng.fa", "FA Cup", "UK"), ("eng.league_cup", "EFL Cup", "UK"),
    ("sco.1", "Scottish Premiership", "UK"), ("esp.1", "LaLiga", "Spain"),
    ("esp.2", "Segunda Division", "Spain"), ("fra.1", "Ligue 1", "France"),
    ("fra.2", "Ligue 2", "France"), ("ger.1", "Bundesliga", "Germany"),
    ("ger.2", "2. Bundesliga", "Germany"), ("ita.1", "Serie A", "Italy"),
    ("ita.2", "Serie B", "Italy"), ("uefa.champions", "UEFA Champions League", "Europe"),
    ("uefa.europa", "UEFA Europa League", "Europe"), ("uefa.europa.conf", "UEFA Conference League", "Europe"),
    ("ned.1", "Eredivisie", "Europe"), ("bel.1", "Belgian Pro League", "Europe"),
    ("por.1", "Primeira Liga", "Europe"), ("tur.1", "Turkish Super Lig", "Europe"),
    ("usa.1", "MLS", "Americas"), ("mex.1", "Liga MX", "Americas"),
    ("bra.1", "Brasileirao Serie A", "Americas"), ("arg.1", "Liga Profesional Argentina", "Americas"),
    ("ksa.1", "Saudi Pro League", "ROW"), ("jpn.1", "J1 League", "ROW"),
    ("aus.1", "A-League Men", "ROW"),
]

SEED_FIXTURES = [
    {"id": "fx-1", "day": "Wed 09", "date": "2026-12-09", "region": "UK", "league": "Premier League", "match": "Arsenal v Liverpool", "h": "Arsenal", "a": "Liverpool", "ko": "20:00", "mk": "Over 1.5 Goals", "od": 1.28, "pr": 82.0, "ev": 4.96, "kelly_pct": 1.5, "source": "seed"},
    {"id": "fx-2", "day": "Wed 09", "date": "2026-12-09", "region": "Europe", "league": "UEFA Champions League", "match": "Bayern Munich v Inter Milan", "h": "Bayern Munich", "a": "Inter Milan", "ko": "20:00", "mk": "BTTS Yes", "od": 1.62, "pr": 66.0, "ev": 6.92, "kelly_pct": 1.4, "source": "seed"},
    {"id": "fx-3", "day": "Thu 10", "date": "2026-12-10", "region": "Europe", "league": "UEFA Europa League", "match": "Tottenham v Roma", "h": "Tottenham", "a": "Roma", "ko": "20:00", "mk": "Over 2.5 Goals", "od": 1.80, "pr": 60.0, "ev": 8.00, "kelly_pct": 1.25, "source": "seed"},
    {"id": "fx-4", "day": "Thu 10", "date": "2026-12-10", "region": "Spain", "league": "LaLiga", "match": "Real Madrid v Sevilla", "h": "Real Madrid", "a": "Sevilla", "ko": "20:30", "mk": "Real Madrid (1)", "od": 1.45, "pr": 73.0, "ev": 5.85, "kelly_pct": 1.5, "source": "seed"},
    {"id": "fx-5", "day": "Fri 11", "date": "2026-12-11", "region": "Germany", "league": "Bundesliga", "match": "Borussia Dortmund v VfB Stuttgart", "h": "Borussia Dortmund", "a": "VfB Stuttgart", "ko": "19:30", "mk": "Over 2.5 Goals", "od": 1.68, "pr": 64.0, "ev": 7.52, "kelly_pct": 1.3, "source": "seed"},
]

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
    return {"status": "ok", "updated": stamp, "source": "seed", "leagues_polled": len(GLOBAL_LEAGUES), "leagues_with_events": 0, "count": len(SEED_FIXTURES), "fixtures": list(SEED_FIXTURES)}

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
        try:
            dt_uk = datetime.datetime.fromisoformat(str(ev.get("date") or "").replace("Z", "+00:00")).astimezone(tz)
            day_s, date_s, ko_s = dt_uk.strftime("%a %d"), dt_uk.strftime("%Y-%m-%d"), dt_uk.strftime("%H:%M")
        except Exception:
            now = datetime.datetime.now(tz)
            day_s, date_s, ko_s = now.strftime("%a %d"), now.strftime("%Y-%m-%d"), "19:45"
        out.append({"id": f"esn-{slug}-{ev_id}", "day": day_s, "date": date_s, "region": reg, "league": lg, "match": f"{hn} v {an}", "h": hn, "a": an, "ko": ko_s, "mk": "Over 1.5 Goals", "od": 1.32, "pr": 79.0, "ev": 4.28, "kelly_pct": 1.25, "source": "esn_live_api"})
    return out

def refresh_global_slate(days_ahead: int = 3):
    tz = zoneinfo.ZoneInfo("Europe/London")
    now = datetime.datetime.now(tz)
    toks = [(now + datetime.timedelta(days=d)).strftime("%Y%m%d") for d in range(max(1, min(days_ahead, 7)))]
    tasks = [(s, l, r, t, tz) for s, l, r in GLOBAL_LEAGUES for t in toks]
    rows, seen, hit = [], set(), set()
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
        for batch in pool.map(_fetch_one, tasks):
            for x in batch:
                if x["id"] not in seen:
                    seen.add(x["id"])
                    rows.append(x)
                    hit.add(x["league"])
    merged = list(rows)
    seen_m = {r["match"].lower() for r in merged}
    for s in SEED_FIXTURES:
        if s["match"].lower() not in seen_m:
            merged.append(dict(s))
    payload = {"status": "ok", "updated": now.strftime("%d %b %Y %H:%M GMT"), "source": "esn_cron", "leagues_polled": len(GLOBAL_LEAGUES), "leagues_with_events": len(hit), "live_api_count": len(rows), "count": len(merged), "fixtures": merged}
    with _LOCK:
        SLATE_CACHE_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload
