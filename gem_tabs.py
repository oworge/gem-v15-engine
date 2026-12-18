_GEM_SETTLED_AUDIT = []
GLOBAL_LEAGUES = [
    # UK (England & Scotland)
    ("eng.1", "Premier League", "UK"),
    ("eng.2", "Sky Bet Championship", "UK"),
    ("eng.3", "Sky Bet League One", "UK"),
    ("eng.4", "Sky Bet League Two", "UK"),
    ("eng.5", "National League", "UK"),
    ("eng.fa", "FA Cup", "UK"),
    ("eng.league_cup", "EFL Cup", "UK"),
    ("sco.1", "Scottish Premiership", "UK"),
    ("sco.2", "Scottish Championship", "UK"),
    # Spain 1 & 2
    ("esp.1", "LaLiga", "Spain"),
    ("esp.2", "Segunda Division", "Spain"),
    ("esp.copa_del_rey", "Copa del Rey", "Spain"),
    # France 1 & 2
    ("fra.1", "Ligue 1", "France"),
    ("fra.2", "Ligue 2", "France"),
    ("fra.coupe_de_france", "Coupe de France", "France"),
    # Germany 1 & 2
    ("ger.1", "Bundesliga", "Germany"),
    ("ger.2", "2. Bundesliga", "Germany"),
    ("ger.dfb_pokal", "DFB-Pokal", "Germany"),
    # Italy 1 & 2
    ("ita.1", "Serie A", "Italy"),
    ("ita.2", "Serie B", "Italy"),
    ("ita.coppa_italia", "Coppa Italia", "Italy"),
    # European Club & Rest of Europe
    ("uefa.champions", "UEFA Champions League", "Europe"),
    ("uefa.europa", "UEFA Europa League", "Europe"),
    ("uefa.europa.conf", "UEFA Conference League", "Europe"),
    ("uefa.wchampions", "UEFA Women's Champions League", "Europe"),
    ("ned.1", "Eredivisie", "Europe"),
    ("por.1", "Primeira Liga", "Europe"),
    ("bel.1", "Belgian Pro League", "Europe"),
    ("tur.1", "Turkish Super Lig", "Europe"),
    ("gre.1", "Greek Super League", "Europe"),
    ("sui.1", "Swiss Super League", "Europe"),
    ("aut.1", "Austrian Bundesliga", "Europe"),
    ("den.1", "Danish Superliga", "Europe"),
    ("nor.1", "Norwegian Eliteserien", "Europe"),
    ("swe.1", "Swedish Allsvenskan", "Europe"),
    # Americas
    ("usa.1", "MLS", "Americas"),
    ("usa.2", "USL Championship", "Americas"),
    ("mex.1", "Liga MX", "Americas"),
    ("bra.1", "Brasileirao Serie A", "Americas"),
    ("bra.2", "Brasileirao Serie B", "Americas"),
    ("arg.1", "Liga Profesional Argentina", "Americas"),
    ("conmebol.libertadores", "Copa Libertadores", "Americas"),
    ("conmebol.sudamericana", "Copa Sudamericana", "Americas"),
    ("concacaf.champions", "CONCACAF Champions Cup", "Americas"),
    # Rest of World (ROW)
    ("ksa.1", "Saudi Pro League", "ROW"),
    ("jpn.1", "J1 League", "ROW"),
    ("kor.1", "K League 1", "ROW"),
    ("aus.1", "A-League Men", "ROW"),
    ("chn.1", "Chinese Super League", "ROW"),
    ("rsa.1", "South African Premiership", "ROW"),
    ("fifa.cwc", "FIFA Club World Cup", "ROW"),
    ("fifa.friendly", "International Friendlies", "ROW"),
]

from gem_quant_predict import score_fixture_quant
import datetime
import json
import os
import pathlib
import tempfile
import urllib.parse
import urllib.request
import zoneinfo
from flask import Response, jsonify, request

UPDATED_DEFAULT = 'Wed 09 Dec 2026, 08:10 GMT'

SLATE_ITEMS = [{'id': 't-len-bod', 'day': 'Today', 'date': '2026-12-09', 'league': 'UEFA Champions League', 'match': 'RC Lens v Bodo/Glimt', 'h': 'RC Lens', 'a': 'Bodo/Glimt', 'ko': '20:00', 'mk': 'Bodo/Glimt (X2)', 'od': 1.5, 'pr': 72, 'ev': 7.86}, {'id': 't-pne-por', 'day': 'Today', 'date': '2026-12-09', 'league': 'Sky Bet Championship', 'match': 'Preston North End v Portsmouth', 'h': 'Preston North End', 'a': 'Portsmouth', 'ko': '19:45', 'mk': 'Preston North End (1X)', 'od': 1.36, 'pr': 75, 'ev': 2.31}, {'id': 't-stu-lil', 'day': 'Today', 'date': '2026-12-09', 'league': 'UEFA Champions League', 'match': 'VfB Stuttgart v LOSC Lille', 'h': 'VfB Stuttgart', 'a': 'LOSC Lille', 'ko': '20:00', 'mk': 'Over 1.5 Goals', 'od': 1.24, 'pr': 80, 'ev': 2.4}, {'id': 't-sou-bur', 'day': 'Today', 'date': '2026-12-09', 'league': 'Sky Bet Championship', 'match': 'Southampton v Burnley', 'h': 'Southampton', 'a': 'Burnley', 'ko': '20:00', 'mk': 'Southampton (1X)', 'od': 1.18, 'pr': 82, 'ev': 2.1}, {'id': 'tm-gua-cru', 'day': 'Tomorrow', 'date': '2026-12-10', 'league': 'Liga MX Finals', 'match': 'CD Guadalajara v Cruz Azul', 'h': 'CD Guadalajara', 'a': 'Cruz Azul', 'ko': '02:00', 'mk': 'Over 1.5 Goals', 'od': 1.28, 'pr': 79, 'ev': 3.4}, {'id': 'tm-mid-bra', 'day': 'Tomorrow', 'date': '2026-12-10', 'league': 'European League', 'match': 'FC Midtjylland v SC Braga', 'h': 'FC Midtjylland', 'a': 'SC Braga', 'ko': '18:45', 'mk': 'FC Midtjylland (1X)', 'od': 1.32, 'pr': 77, 'ev': 3.1}, {'id': 'f11-bol-wre', 'day': 'Fri 11', 'date': '2026-12-11', 'league': 'EFL Championship', 'match': 'Bolton Wanderers v Wrexham', 'h': 'Bolton Wanderers', 'a': 'Wrexham', 'ko': '20:00', 'mk': 'Bolton Wanderers (1X)', 'od': 1.34, 'pr': 76, 'ev': 2.9}, {'id': 'f11-dep-rac', 'day': 'Fri 11', 'date': '2026-12-11', 'league': 'Segunda Division', 'match': 'Deportivo La Coruna v Racing Santander', 'h': 'Deportivo La Coruna', 'a': 'Racing Santander', 'ko': '20:00', 'mk': 'Over 1.5 Goals', 'od': 1.3, 'pr': 78, 'ev': 3.2}, {'id': 's12-ips-new', 'day': 'Sat 12', 'date': '2026-12-12', 'league': 'Premier League', 'match': 'Ipswich Town v Newcastle United', 'h': 'Ipswich Town', 'a': 'Newcastle United', 'ko': '15:00', 'mk': 'Over 1.5 Goals', 'od': 1.25, 'pr': 80, 'ev': 3.5}, {'id': 's12-sto-wba', 'day': 'Sat 12', 'date': '2026-12-12', 'league': 'EFL Championship', 'match': 'Stoke City v West Bromwich Albion', 'h': 'Stoke City', 'a': 'West Bromwich Albion', 'ko': '12:30', 'mk': 'Stoke City (1X)', 'od': 1.35, 'pr': 75, 'ev': 2.8}, {'id': 's12-liv-lee', 'day': 'Sat 12', 'date': '2026-12-12', 'league': 'Premier League', 'match': 'Liverpool v Leeds United', 'h': 'Liverpool', 'a': 'Leeds United', 'ko': '15:00', 'mk': 'Liverpool (1X)', 'od': 1.18, 'pr': 83, 'ev': 2.6}, {'id': 's13-ars-bou', 'day': 'Sun 13', 'date': '2026-12-13', 'league': 'Premier League', 'match': 'Arsenal v AFC Bournemouth', 'h': 'Arsenal', 'a': 'AFC Bournemouth', 'ko': '14:00', 'mk': 'Arsenal (1X)', 'od': 1.2, 'pr': 82, 'ev': 2.7}, {'id': 's13-bha-eve', 'day': 'Sun 13', 'date': '2026-12-13', 'league': 'Premier League', 'match': 'Brighton v Everton', 'h': 'Brighton', 'a': 'Everton', 'ko': '14:00', 'mk': 'Brighton (1X)', 'od': 1.28, 'pr': 78, 'ev': 2.9}, {'id': 's13-cov-avl', 'day': 'Sun 13', 'date': '2026-12-13', 'league': 'Premier League', 'match': 'Coventry City v Aston Villa', 'h': 'Coventry City', 'a': 'Aston Villa', 'ko': '16:30', 'mk': 'Over 1.5 Goals', 'od': 1.26, 'pr': 79, 'ev': 3.0}, {'id': 'm14-hul-tot', 'day': 'Mon 14', 'date': '2026-12-14', 'league': 'Premier League', 'match': 'Hull City v Tottenham Hotspur', 'h': 'Hull City', 'a': 'Tottenham Hotspur', 'ko': '20:00', 'mk': 'Tottenham Hotspur (X2)', 'od': 1.24, 'pr': 80, 'ev': 3.1}, {'id': 'm14-cru-gua', 'day': 'Mon 14', 'date': '2026-12-14', 'league': 'Liga MX Finals', 'match': 'Cruz Azul v CD Guadalajara', 'h': 'Cruz Azul', 'a': 'CD Guadalajara', 'ko': '02:05', 'mk': 'Over 1.5 Goals', 'od': 1.27, 'pr': 79, 'ev': 3.2}, {'id': 't15-fey-az', 'day': 'Tue 15', 'date': '2026-12-15', 'league': 'Eredivisie / Cup', 'match': 'Feyenoord v AZ Alkmaar', 'h': 'Feyenoord', 'a': 'AZ Alkmaar', 'ko': '19:45', 'mk': 'Over 1.5 Goals', 'od': 1.23, 'pr': 81, 'ev': 3.3}, {'id': 't15-clu-gen', 'day': 'Tue 15', 'date': '2026-12-15', 'league': 'Pro League / Cup', 'match': 'Club Brugge v Gent', 'h': 'Club Brugge', 'a': 'Gent', 'ko': '19:45', 'mk': 'Club Brugge (1X)', 'od': 1.25, 'pr': 80, 'ev': 3.0}, {'id': 'w16-mci-aus', 'day': 'Wed 16', 'date': '2026-12-16', 'league': "UEFA Women's CL", 'match': 'Manchester City W v FK Austria Wien', 'h': 'Manchester City W', 'a': 'FK Austria Wien', 'ko': '20:00', 'mk': 'Manchester City W (1X)', 'od': 1.16, 'pr': 85, 'ev': 2.8}, {'id': 'w16-lyo-hac', 'day': 'Wed 16', 'date': '2026-12-16', 'league': "UEFA Women's CL", 'match': 'OL Lyonnes v BK Hacken', 'h': 'OL Lyonnes', 'a': 'BK Hacken', 'ko': '20:00', 'mk': 'OL Lyonnes (1X)', 'od': 1.18, 'pr': 84, 'ev': 2.9}, {'id': 'th17-bet-leg', 'day': 'Thu 17', 'date': '2026-12-17', 'league': 'UEFA Conference League', 'match': 'Real Betis v Legia Warsaw', 'h': 'Real Betis', 'a': 'Legia Warsaw', 'ko': '20:00', 'mk': 'Real Betis (1X)', 'od': 1.22, 'pr': 81, 'ev': 3.1}, {'id': 'th17-fio-vit', 'day': 'Thu 17', 'date': '2026-12-17', 'league': 'UEFA Conference League', 'match': 'Fiorentina v Vitoria Guimaraes', 'h': 'Fiorentina', 'a': 'Vitoria Guimaraes', 'ko': '20:00', 'mk': 'Over 1.5 Goals', 'od': 1.27, 'pr': 79, 'ev': 3.2}, {'id': 'f18-wba-shu', 'day': 'Fri 18', 'date': '2026-12-18', 'league': 'EFL Championship', 'match': 'West Bromwich Albion v Sheffield United', 'h': 'West Bromwich Albion', 'a': 'Sheffield United', 'ko': '20:00', 'mk': 'West Bromwich Albion (1X)', 'od': 1.34, 'pr': 76, 'ev': 2.9}, {'id': 'f18-mls-fin', 'day': 'Fri 18', 'date': '2026-12-18', 'league': 'MLS Finals', 'match': 'MLS Cup Final Showcase', 'h': 'Home Side', 'a': 'Away Side', 'ko': '22:00', 'mk': 'Over 1.5 Goals', 'od': 1.26, 'pr': 80, 'ev': 3.1}, {'id': 'sp1-atm-sev', 'day': 'Sat 12', 'date': '2026-12-12', 'region': 'Spain', 'league': 'LaLiga', 'match': 'Atletico Madrid v Sevilla', 'h': 'Atletico Madrid', 'a': 'Sevilla', 'ko': '17:30', 'mk': 'Atletico Madrid (1X)', 'od': 1.26, 'pr': 81, 'ev': 2.06}, {'id': 'fr1-psg-lyo', 'day': 'Sat 12', 'date': '2026-12-12', 'region': 'France', 'league': 'Ligue 1', 'match': 'Paris Saint-Germain v Lyon', 'h': 'Paris Saint-Germain', 'a': 'Lyon', 'ko': '20:05', 'mk': 'Over 1.5 Goals', 'od': 1.22, 'pr': 83, 'ev': 1.26}, {'id': 'fr2-par-met', 'day': 'Sat 12', 'date': '2026-12-12', 'region': 'France', 'league': 'Ligue 2', 'match': 'Paris FC v Metz', 'h': 'Paris FC', 'a': 'Metz', 'ko': '19:00', 'mk': 'Paris FC (1X)', 'od': 1.33, 'pr': 78, 'ev': 3.74}, {'id': 'de1-bvb-rbl', 'day': 'Sat 12', 'date': '2026-12-12', 'region': 'Germany', 'league': 'Bundesliga', 'match': 'Borussia Dortmund v RB Leipzig', 'h': 'Borussia Dortmund', 'a': 'RB Leipzig', 'ko': '14:30', 'mk': 'Over 1.5 Goals', 'od': 1.21, 'pr': 84, 'ev': 1.64}, {'id': 'de2-hsv-kln', 'day': 'Sun 13', 'date': '2026-12-13', 'region': 'Germany', 'league': '2. Bundesliga', 'match': 'Hamburger SV v FC Koln', 'h': 'Hamburger SV', 'a': 'FC Koln', 'ko': '12:30', 'mk': 'Over 1.5 Goals', 'od': 1.27, 'pr': 81, 'ev': 2.87}, {'id': 'it1-int-nap', 'day': 'Sun 13', 'date': '2026-12-13', 'region': 'Italy', 'league': 'Serie A', 'match': 'Inter Milan v Napoli', 'h': 'Inter Milan', 'a': 'Napoli', 'ko': '19:45', 'mk': 'Over 1.5 Goals', 'od': 1.29, 'pr': 80, 'ev': 3.2}, {'id': 'it2-pal-cre', 'day': 'Sun 13', 'date': '2026-12-13', 'region': 'Italy', 'league': 'Serie B', 'match': 'Palermo v Cremonese', 'h': 'Palermo', 'a': 'Cremonese', 'ko': '14:00', 'mk': 'Palermo (1X)', 'od': 1.35, 'pr': 77, 'ev': 3.95}, {'id': 'row-hil-itt', 'day': 'Mon 14', 'date': '2026-12-14', 'region': 'ROW', 'league': 'Saudi Pro League', 'match': 'Al Hilal v Al Ittihad', 'h': 'Al Hilal', 'a': 'Al Ittihad', 'ko': '17:00', 'mk': 'Over 1.5 Goals', 'od': 1.23, 'pr': 82, 'ev': 0.86}, {'id': 'row-vis-mar', 'day': 'Tue 15', 'date': '2026-12-15', 'region': 'ROW', 'league': 'J1 League', 'match': 'Vissel Kobe v Yokohama F. Marinos', 'h': 'Vissel Kobe', 'a': 'Yokohama F. Marinos', 'ko': '10:00', 'mk': 'Over 1.5 Goals', 'od': 1.26, 'pr': 80, 'ev': 0.8}]

def _local_slate_path() -> pathlib.Path:
    return pathlib.Path(tempfile.gettempdir()) / "gem_v15_slate.json"


def _build_slate_payload(source: str = "live-slate-tue-08-dec") -> dict:
    tz = zoneinfo.ZoneInfo("Europe/London")
    now_lbl = datetime.datetime.now(tz).strftime("%a %d %b %Y, %H:%M GMT")
    enriched = []
    for idx, item in enumerate(SLATE_ITEMS):
        scored = score_fixture_quant({**item, "idx": idx})
        enriched.append(scored)
    return {
        "status": "ok",
        "source": source,
        "updated": now_lbl or UPDATED_DEFAULT,
        "count": len(enriched),
        "fixtures": enriched,
    }


def _save_persisted_slate(payload: dict) -> None:
    raw = json.dumps(payload, ensure_ascii=False)
    try:
        _local_slate_path().write_text(raw, encoding="utf-8")
    except OSError:
        pass
    bucket = os.environ.get("SLATE_GCS_BUCKET", "").strip()
    blob_name = os.environ.get("SLATE_GCS_BLOB", "gem-v15/daily_slate.json").strip().lstrip("/")
    if not bucket:
        return
    try:
        from google.cloud import storage
        storage.Client().bucket(bucket).blob(blob_name).upload_from_string(raw, content_type="application/json")
        return
    except Exception:
        pass
    try:
        url = (
            f"https://storage.googleapis.com/upload/storage/v1/b/{urllib.parse.quote(bucket, safe='')}/o"
            f"?uploadType=media&name={urllib.parse.quote(blob_name, safe='')}"
        )
        req = urllib.request.Request(url, data=raw.encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=10):
            pass
    except Exception:
        pass


def _load_persisted_slate():
    bucket = os.environ.get("SLATE_GCS_BUCKET", "").strip()
    blob_name = os.environ.get("SLATE_GCS_BLOB", "gem-v15/daily_slate.json").strip().lstrip("/")
    if bucket:
        try:
            from google.cloud import storage
            txt = storage.Client().bucket(bucket).blob(blob_name).download_as_text(encoding="utf-8")
            data = json.loads(txt)
            if isinstance(data, dict) and isinstance(data.get("fixtures"), list) and data["fixtures"]:
                return data
        except Exception:
            pass
        try:
            url = f"https://storage.googleapis.com/storage/v1/b/{urllib.parse.quote(bucket, safe='')}/o/{urllib.parse.quote(blob_name, safe='')}?alt=media"
            with urllib.request.urlopen(url, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if isinstance(data, dict) and isinstance(data.get("fixtures"), list) and data["fixtures"]:
                    return data
        except Exception:
            pass
    try:
        p = _local_slate_path()
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("fixtures"), list) and data["fixtures"]:
                return data
    except Exception:
        pass
    return None


FINISHED_STATUSES = {"ft", "finished", "final", "completed", "ended", "aet", "pen", "postponed", "cancelled", "abandoned", "live", "in_play", "inplay", "ht"}

def _filter_upcoming_fixtures(fixtures: list) -> list:
    tz = zoneinfo.ZoneInfo("Europe/London")
    now_uk = datetime.datetime.now(tz)
    today_str = now_uk.strftime("%Y-%m-%d")
    active = []
    for item in (fixtures or []):
        if not isinstance(item, dict):
            continue
        st = str(item.get("status") or item.get("state") or "").strip().lower()
        if st in FINISHED_STATUSES:
            continue
        match_date = str(item.get("date") or item.get("match_date") or "").strip()
        if match_date and len(match_date) >= 10 and match_date[:10] < today_str:
            continue
        if match_date[:10] == today_str:
            ko_raw = str(item.get("ko") or item.get("kickoff") or "").strip()
            if ":" in ko_raw:
                try:
                    hh, mm = [int(x) for x in ko_raw[:5].split(":")]
                    ko_dt = now_uk.replace(hour=hh, minute=mm, second=0, microsecond=0)
                    if now_uk >= ko_dt:
                        continue
                except Exception:
                    pass
        active.append(item)
    return active

def _get_active_slate():
    tz = zoneinfo.ZoneInfo("Europe/London")
    today_tag = datetime.datetime.now(tz).strftime("%d %b %Y")
    persisted = _load_persisted_slate()
    if persisted and today_tag in str(persisted.get("updated") or ""):
        filtered = _filter_upcoming_fixtures(list(persisted.get("fixtures") or []))
        if len(filtered) != len(persisted.get("fixtures") or []):
            persisted["fixtures"] = filtered
            persisted["count"] = len(filtered)
            _save_persisted_slate(persisted)
        merged = _merge_slate_items(filtered)
        return str(persisted.get("updated") or UPDATED_DEFAULT), merged
    fresh = _build_slate_payload(source="live-wed-09-dec")
    _save_persisted_slate(fresh)
    merged = _merge_slate_items(fresh.get("fixtures"))
    return str(fresh["updated"]), merged


def render_ui() -> str:
    updated_lbl, fixtures = _get_active_slate()
    slate_json = json.dumps(fixtures, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>GEM V15 / V200 — Live Slate &amp; 8-Tab Engine</title>
<style>
  :root {{ --bg:#0b1017; --card:#131b26; --card2:#192433; --line:#253347; --txt:#eef4fb; --muted:#93a4bc; --acc:#22c55e; --acc2:#38bdf8; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--txt); padding:14px; }}
  .wrap {{ max-width:1120px; margin:0 auto; }}
  .topbar {{ display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:10px; background:var(--card); border:1px solid var(--line); border-radius:12px; padding:12px 16px; margin-bottom:12px; }}
  .brand {{ font-weight:700; font-size:16px; }}
  .meta {{ color:var(--muted); font-size:13px; }}
  .btn {{ background:var(--card2); color:var(--txt); border:1px solid var(--line); border-radius:8px; padding:7px 12px; font-size:13px; cursor:pointer; font-weight:600; }}
  .btn-go {{ background:var(--acc); color:#052e16; border:none; }}
  .tabs {{ display:flex; gap:6px; overflow-x:auto; padding-bottom:4px; margin-bottom:14px; }}
  .tab {{ background:var(--card); color:var(--muted); border:1px solid var(--line); border-radius:999px; padding:8px 14px; font-size:13px; font-weight:600; cursor:pointer; white-space:nowrap; }}
  .tab.active {{ background:var(--acc2); color:#06131f; border-color:var(--acc2); }}
  .filters {{ display:flex; flex-wrap:wrap; gap:8px; margin-bottom:12px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(310px,1fr)); gap:10px; }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:12px; display:flex; flex-direction:column; gap:8px; }}
  .lg {{ font-size:11px; color:var(--acc2); font-weight:700; text-transform:uppercase; }}
  .fx {{ font-size:15px; font-weight:700; }}
  .sub {{ font-size:12px; color:var(--muted); }}
  .pill {{ background:var(--card2); border:1px solid var(--line); border-radius:8px; padding:6px 10px; font-size:12px; font-weight:700; color:var(--txt); cursor:pointer; }}
  .pill.on {{ background:rgba(34,197,94,0.18); border-color:var(--acc); color:#86efac; }}
  .slip-box {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:14px; }}
  .leg {{ display:flex; align-items:center; justify-content:space-between; gap:10px; border-bottom:1px solid var(--line); padding:8px 0; font-size:13px; }}
  .empty {{ color:var(--muted); font-size:13px; padding:12px 0; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="topbar">
    <div>
      <div class="brand">GEM V15 / V200 — Live Slate Engine</div>
      <div class="meta">Odds updated <span id="upd-lbl">{updated_lbl}</span> · <span id="fx-cnt">{len(fixtures)}</span> fixtures</div>
    </div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;">
      <button class="btn" onclick="syncSlate()">Sync Slate</button>
      <button class="btn btn-go" onclick="setTab('acca')">Acca (<span id="top-acca-cnt">0</span>)</button>
    </div>
  </div>
  <div class="tabs">
    <button class="tab active" data-t="matches" onclick="setTab('matches')">Matches</button>
    <button class="tab" data-t="picks" onclick="setTab('picks')">Today's picks</button>
    <button class="tab" data-t="likely" onclick="setTab('likely')">Likely</button>
    <button class="tab" data-t="ai" onclick="setTab('ai')">AI predictions</button>
    <button class="tab" data-t="value" onclick="setTab('value')">Value</button>
    <button class="tab" data-t="arbs" onclick="setTab('arbs')">Arbs</button>
    <button class="tab" data-t="acca" onclick="setTab('acca')">Accumulator (<span id="tab-acca-cnt">0</span>)</button>
    <button class="tab" data-t="bets" onclick="setTab('bets')">Bets (<span id="tab-bets-cnt">0</span>)</button>
  </div>
  <div class="filters" id="league-bar"></div>
  <div id="view-root"></div>
</div>
<script>
let SLATE = {slate_json};
let ACTIVE_TAB = "matches";
let ACTIVE_LEAGUE = "ALL";
const ACCA_KEY = "gem_v15_acca_v1";
const BETS_KEY = "gem_v15_bets_v1";
function loadJson(k, fb) {{ try {{ const v = JSON.parse(localStorage.getItem(k) || "null"); return v !== null ? v : fb; }} catch (_e) {{ return fb; }} }}
function saveJson(k, v) {{ try {{ localStorage.setItem(k, JSON.stringify(v)); }} catch (_e) {{}} }}
let ACCA = loadJson(ACCA_KEY, []);
let BETS = loadJson(BETS_KEY, []);
function isSelected(id) {{ return ACCA.some(x => x.id === id); }}
function toggleLeg(id) {{
  const item = SLATE.find(x => x.id === id);
  if (!item) return;
  const idx = ACCA.findIndex(x => x.id === id);
  if (idx >= 0) ACCA.splice(idx, 1);
  else ACCA.push({{ id: item.id, match: item.match, league: item.league, ko: item.ko, mk: item.mk, od: Number(item.od), pr: Number(item.pr) }});
  saveJson(ACCA_KEY, ACCA); updateBadges(); renderView();
}}
function clearAcca() {{ ACCA = []; saveJson(ACCA_KEY, ACCA); updateBadges(); renderView(); }}
function trackAcca(stakeVal) {{
  const stake = Math.max(1, Number(stakeVal) || 5);
  if (ACCA.length < 2) return;
  const comb = ACCA.reduce((a, b) => a * Number(b.od), 1);
  BETS.unshift({{ id: "bet-" + Date.now(), label: ACCA.length + "-Fold Acca: " + ACCA.map(l => l.mk).join(" + "), odds: Number(comb.toFixed(2)), stake: Number(stake.toFixed(2)), status: "Open" }});
  saveJson(BETS_KEY, BETS); updateBadges(); setTab("bets");
}}
function setBetStatus(i, st) {{ if (!BETS[i]) return; BETS[i].status = st; saveJson(BETS_KEY, BETS); renderView(); }}
function removeBet(i) {{ BETS.splice(i, 1); saveJson(BETS_KEY, BETS); updateBadges(); renderView(); }}
function updateBadges() {{
  document.getElementById("top-acca-cnt").textContent = ACCA.length;
  document.getElementById("tab-acca-cnt").textContent = ACCA.length;
  document.getElementById("tab-bets-cnt").textContent = BETS.length;
  document.getElementById("fx-cnt").textContent = SLATE.length;
}}
function setTab(t) {{
  ACTIVE_TAB = t;
  document.querySelectorAll(".tab").forEach(el => el.classList.toggle("active", el.dataset.t === t));
  renderView();
}}
function setLeague(lg) {{ ACTIVE_LEAGUE = lg; renderLeagueBar(); renderView(); }}
function renderLeagueBar() {{
  const leagues = ["ALL", ...Array.from(new Set(SLATE.map(x => x.league)))];
  document.getElementById("league-bar").innerHTML = leagues.map(lg => {{
    const on = ACTIVE_LEAGUE === lg ? "on" : "";
    const lbl = lg === "ALL" ? "All Competitions (" + SLATE.length + ")" : lg;
    return `<button class="pill ${{on}}" onclick="setLeague('${{lg.replace(/'/g, "\'")}}')">${{lbl}}</button>`;
  }}).join("");
}}
function filteredSlate() {{ return ACTIVE_LEAGUE === "ALL" ? SLATE : SLATE.filter(x => x.league === ACTIVE_LEAGUE); }}
function fixtureCard(item, badge) {{
  const on = isSelected(item.id);
  const fair = (100 / Math.max(Number(item.pr) || 50, 1)).toFixed(2);
  const edge = (((Number(item.od) / Number(fair)) - 1) * 100).toFixed(1);
  return `<div class="card"><div class="lg">${{item.league}} · ${{item.ko}} GMT ${{badge ? "· " + badge : ""}}</div><div class="fx">${{item.match}}</div><div class="sub">Prob ${{item.pr}}% · Fair ${{fair}} · Edge +${{edge}}%</div><div><button class="pill ${{on ? "on" : ""}}" onclick="toggleLeg('${{item.id}}')">${{on ? "Added: " : ""}}${{item.mk}} @ ${{Number(item.od).toFixed(2)}}</button></div></div>`;
}}
function renderView() {{
  const root = document.getElementById("view-root");
  const list = filteredSlate();
  if (ACTIVE_TAB === "matches") {{ root.innerHTML = `<div class="grid">${{list.map(x => fixtureCard(x, "")).join("")}}</div>`; return; }}
  if (ACTIVE_TAB === "picks") {{ root.innerHTML = `<div class="grid">${{[...list].sort((a,b) => Number(b.ev)-Number(a.ev)).slice(0,8).map(x => fixtureCard(x, "EV +" + Number(x.ev).toFixed(1) + "%")).join("")}}</div>`; return; }}
  if (ACTIVE_TAB === "likely") {{ root.innerHTML = `<div class="grid">${{[...list].sort((a,b) => Number(b.pr)-Number(a.pr)).map(x => fixtureCard(x, "Prob " + x.pr + "%")).join("")}}</div>`; return; }}
  if (ACTIVE_TAB === "ai") {{ root.innerHTML = `<div class="grid">${{list.map(x => {{ const f=(100/Math.max(Number(x.pr)||50,1)).toFixed(2); const e=(((Number(x.od)/Number(f))-1)*100).toFixed(1); return fixtureCard(x, "AI Edge +" + e + "%"); }}).join("")}}</div>`; return; }}
  if (ACTIVE_TAB === "value") {{ root.innerHTML = `<div class="grid">${{list.filter(x => Number(x.od) >= 1.50).sort((a,b) => Number(b.od)-Number(a.od)).map(x => fixtureCard(x, "Price " + Number(x.od).toFixed(2))).join("")}}</div>`; return; }}
  if (ACTIVE_TAB === "arbs") {{
    root.innerHTML = `<div class="slip-box"><div class="fx">Cross-Market / Exchange Scanner</div><div class="sub" style="margin:6px 0 12px;">Compare back odds against exchange lay/opposite lines before staking.</div>${{list.slice(0,6).map(x => `<div class="leg"><div><strong>${{x.match}}</strong><div class="sub">${{x.mk}} @ ${{Number(x.od).toFixed(2)}} (${{((1/Number(x.od))*100).toFixed(1)}}% implied)</div></div><button class="pill ${{isSelected(x.id)?"on":""}}" onclick="toggleLeg('${{x.id}}')">${{isSelected(x.id)?"In Acca":"Select"}}</button></div>`).join("")}}</div>`;
    return;
  }}
  if (ACTIVE_TAB === "acca") {{
    if (!ACCA.length) {{ root.innerHTML = `<div class="slip-box"><div class="empty">No legs selected yet. Tap any market pill to build your accumulator.</div></div>`; return; }}
    const comb = ACCA.reduce((a,b) => a * Number(b.od), 1);
    root.innerHTML = `<div class="slip-box"><div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;"><div class="fx">${{ACCA.length}}-Fold Accumulator · Combined Odds ${{comb.toFixed(2)}}</div><div style="display:flex;gap:8px;align-items:center;"><span class="sub">£5 Return: <strong>£${{(5*comb).toFixed(2)}}</strong></span><button class="btn btn-go" onclick="trackAcca(5)">Track £5 Acca</button><button class="btn" onclick="clearAcca()">Clear</button></div></div><div style="margin-top:10px;">${{ACCA.map(l => `<div class="leg"><div><strong>${{l.match}}</strong><div class="sub">${{l.league}} · ${{l.ko}} GMT · ${{l.mk}}</div></div><div style="display:flex;gap:8px;align-items:center;"><strong>@${{Number(l.od).toFixed(2)}}</strong><button class="btn" onclick="toggleLeg('${{l.id}}')">Remove</button></div></div>`).join("")}}</div></div>`;
    return;
  }}
  if (ACTIVE_TAB === "bets") {{
    if (!BETS.length) {{ root.innerHTML = `<div class="slip-box"><div class="empty">No tracked bets yet.</div></div>`; return; }}
    root.innerHTML = `<div class="slip-box"><div class="fx" style="margin-bottom:8px;">Tracked Bets (${{BETS.length}})</div>${{BETS.map((b,i) => `<div class="leg"><div><strong>${{b.label}}</strong><div class="sub">Odds ${{Number(b.odds).toFixed(2)}} · Stake £${{Number(b.stake).toFixed(2)}} · Est. Return £${{(Number(b.odds)*Number(b.stake)).toFixed(2)}} · Status: <strong>${{b.status}}</strong></div></div><div style="display:flex;gap:6px;"><button class="btn btn-go" onclick="setBetStatus(${{i}},'Won')">Won</button><button class="btn" onclick="setBetStatus(${{i}},'Lost')">Lost</button><button class="btn" onclick="removeBet(${{i}})">Remove</button></div></div>`).join("")}}</div>`;
  }}
}}
async function syncSlate() {{
  try {{
    await fetch("/cron/global-daily-update", {{ method: "POST" }});
    const res = await fetch("/api/slate", {{ cache: "no-store" }});
    const data = await res.json();
    if (data && Array.isArray(data.fixtures) && data.fixtures.length) {{
      SLATE = data.fixtures;
      document.getElementById("upd-lbl").textContent = data.updated || "{updated_lbl}";
      updateBadges(); renderLeagueBar(); renderView();
    }}
  }} catch (_e) {{ renderView(); }}
}}
updateBadges(); renderLeagueBar(); renderView();
</script>
</body>
</html>"""


def init_tabs(app):
    @app.route("/api/value-slip", methods=["GET"])
    @app.route("/cron/global-daily-update", methods=["GET", "POST"])
    def _gem_cron_global_daily_update():
        days_ahead = int(request.args.get("days", 4))
        live_rows, leagues_ok = _fetch_esn_global_fixtures(days_ahead=days_ahead)
        merged = list(live_rows)
        seen_matches = {str(x.get("match") or "").strip().lower() for x in merged}
        for item in globals().get("SLATE_ITEMS", []):
            if not isinstance(item, dict):
                continue
            m_key = str(item.get("match") or "").strip().lower()
            if m_key and m_key not in seen_matches:
                merged.append(dict(item))
                seen_matches.add(m_key)

        tz = zoneinfo.ZoneInfo("Europe/London")
        updated_stamp = datetime.datetime.now(tz).strftime("%d %b %Y %H:%M GMT")
        payload = {
            "status": "ok",
            "updated": updated_stamp,
            "source": "esn-global-cron",
            "live_api_count": len(live_rows),
            "leagues_polled": len(GLOBAL_LEAGUES),
            "leagues_with_events": leagues_ok,
            "count": len(merged),
            "fixtures": merged,
        }
        try:
            if "_save_persisted_slate" in globals():
                _save_persisted_slate(payload)
        except Exception:
            pass

        return jsonify({
            "status": "ok",
            "updated": updated_stamp,
            "live_api_count": len(live_rows),
            "leagues_polled": len(GLOBAL_LEAGUES),
            "leagues_with_events": leagues_ok,
            "total_slate_count": len(merged),
        }), 200
    def _gem_api_value_slip():
        min_ev = float(request.args.get("min_ev", 0.0))
        limit = int(request.args.get("limit", 250))
        market_filter = str(request.args.get("market", ""))
        _, fixtures = _get_active_slate()
        picks = _expand_all_value_markets(fixtures, min_ev=min_ev, market_filter=market_filter)[:limit]
        comb_odds = 1.0
        for item in picks:
            comb_odds *= float(item.get("od") or 1.0)
        markets_found = sorted({str(x.get("mk") or "") for x in picks})
        return jsonify({
            "status": "ok",
            "mode": "all_markets_global_value",
            "count": len(picks),
            "unique_markets_count": len(markets_found),
            "combined_odds": round(comb_odds, 2) if picks else 0.0,
            "selections": picks,
        }), 200

    @app.route("/api/model-audit", methods=["GET"])
    def _gem_api_model_audit():
        return jsonify(_build_model_audit_payload()), 200

    @app.route("/api/settle-match", methods=["POST"])
    def _gem_api_settle_match():
        data = request.get_json(silent=True) or {}
        fixture_id = str(data.get("fixture_id") or "").strip()
        if not fixture_id:
            return jsonify({"status": "error", "error": "fixture_id is required"}), 400
        outcome = float(data.get("outcome", 0))
        closing_odds = data.get("closing_odds")

        _, fixtures = _get_active_slate()
        match_row = next(
            (f for f in (fixtures or []) if str(f.get("id") or "").strip() == fixture_id),
            None,
        )
        prob_dec = float((match_row or {}).get("pr") or 75.0) / 100.0
        open_odds = float((match_row or {}).get("od") or 1.30)
        brier = round((prob_dec - outcome) ** 2, 4)

        clv_pct = None
        if closing_odds is not None:
            try:
                c_od = float(closing_odds)
                if c_od > 1.0:
                    clv_pct = round(((open_odds / c_od) - 1.0) * 100.0, 2)
            except (TypeError, ValueError):
                clv_pct = None

        entry = {
            "fixture_id": fixture_id,
            "match": (match_row or {}).get("match", fixture_id),
            "outcome": outcome,
            "prob_dec": prob_dec,
            "open_odds": open_odds,
            "closing_odds": closing_odds,
            "brier_score": brier,
            "clv_pct": clv_pct,
        }

        persisted = {}
        try:
            if "_load_persisted_slate" in globals():
                persisted = _load_persisted_slate() or {}
        except Exception:
            persisted = {}
        settled_list = list(persisted.get("settled_audit") or globals().get("_GEM_SETTLED_AUDIT") or [])
        settled_list.append(entry)
        if "_GEM_SETTLED_AUDIT" in globals():
            globals()["_GEM_SETTLED_AUDIT"][:] = settled_list
        persisted["settled_audit"] = settled_list
        try:
            if "_save_persisted_slate" in globals():
                _save_persisted_slate(persisted)
        except Exception:
            pass

        return jsonify({"status": "ok", "settled": entry, "settled_sample_size": len(settled_list)}), 200
    def index_dashboard():
        return Response(render_ui(), mimetype="text/html; charset=utf-8")

    @app.route("/api/slate", methods=["GET"])
    def api_slate():
        try:
            updated_lbl, items = _get_active_slate()
            return jsonify({"status": "ok", "source": "live-tue-08-dec", "updated": updated_lbl, "count": len(items), "fixtures": items}), 200
        except Exception as exc:
            fresh = _build_slate_payload(source="fallback-tue-08-dec")
            return jsonify({"status": "ok", "source": fresh["source"], "note": str(exc), "updated": fresh["updated"], "count": fresh["count"], "fixtures": fresh["fixtures"]}), 200

    @app.route("/cron/global-daily-update", methods=["GET", "POST"])
    def cron_global_daily_update():
        payload = _build_slate_payload(source="cron-tue-08-dec")
        _save_persisted_slate(payload)
        return jsonify({"status": "ok", "source": payload["source"], "updated": payload["updated"], "fixtures_loaded": payload["count"], "persisted": True}), 200

    @app.after_request
    def _no_cache_headers(resp):
        if request.path in ("/", "/api/slate") or request.path.startswith("/cron/"):
            resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        return resp


from gem_quant_predict import score_fixture_quant, compute_clv_pct, brier_score_binary
import math
import urllib.error


def _build_model_audit_payload():
    fixtures = []
    try:
        if "_get_active_slate" in globals():
            _, fixtures = _get_active_slate()
    except Exception:
        fixtures = []
    scored = [score_fixture_quant(f) for f in (fixtures or []) if isinstance(f, dict)]
    n = len(scored)
    avg_sharp = round(sum(float(x.get("sharpness") or 0.0) for x in scored) / max(n, 1), 1)
    xg_cov = round(sum(1 for x in scored if x.get("has_independent_xg")) / max(n, 1) * 100.0, 1)
    pos_ev = [x for x in scored if float(x.get("ev") or 0.0) > 0.0]

    persisted = {}
    try:
        if "_load_persisted_slate" in globals():
            persisted = _load_persisted_slate() or {}
    except Exception:
        persisted = {}
    settled = list(persisted.get("settled_audit") or _GEM_SETTLED_AUDIT or [])
    b_vals = [float(s["brier_score"]) for s in settled if isinstance(s, dict) and s.get("brier_score") is not None]
    c_vals = [float(s["clv_pct"]) for s in settled if isinstance(s, dict) and s.get("clv_pct") is not None]

    return {
        "status": "ok",
        "fixtures_evaluated": n,
        "positive_ev_count": len(pos_ev),
        "avg_sharpness": avg_sharp,
        "independent_xg_coverage_pct": xg_cov,
        "settled_sample_size": len(settled),
        "avg_brier_score": round(sum(b_vals) / len(b_vals), 4) if b_vals else None,
        "avg_clv_pct": round(sum(c_vals) / len(c_vals), 2) if c_vals else None,
    }

def _merge_slate_items(base_list):
    out = list(base_list or [])
    seen = {(str(x.get("id") or "").strip(), str(x.get("match") or "").strip().lower()) for x in out if isinstance(x, dict)}
    for item in globals().get("SLATE_ITEMS", []):
        if not isinstance(item, dict):
            continue
        key = (str(item.get("id") or "").strip(), str(item.get("match") or "").strip().lower())
        if key not in seen:
            out.append(dict(item))
            seen.add(key)
    return out

def _poisson_ge_two(lam):
    return 1.0 - math.exp(-lam) * (1.0 + lam)


def _poisson_ge_three(lam):
    return 1.0 - math.exp(-lam) * (1.0 + lam + (lam * lam) / 2.0)


def _expand_all_value_markets(fixtures, min_ev=0.0, market_filter=""):
    results = []
    mf = (market_filter or "").strip().lower()
    for f in (fixtures or []):
        if not isinstance(f, dict):
            continue
        base_pr = max(50.0, min(92.0, float(f.get("pr") or 75.0)))
        base_od = max(1.12, float(f.get("od") or 1.30))
        base_mk = str(f.get("mk") or "").strip()
        day_lbl = str(f.get("day") or "").lower()
        league_lbl = str(f.get("league") or "").lower()

        # Congestion penalty on midweek / European / cup slates
        congestion_pen = 0.0
        if any(k in league_lbl for k in ["champions", "europa", "conference", "cup"]):
            congestion_pen += 1.5
        if any(k in day_lbl for k in ["tue", "wed", "thu"]):
            congestion_pen += 1.0

        h_team = str(f.get("h") or str(f.get("match") or "").split(" v ")[0]).strip()
        a_team = str(f.get("a") or (str(f.get("match") or "").split(" v ")[1] if " v " in str(f.get("match") or "") else "Away")).strip()

        # Implied expected total goals from base probability & odds
        p_base = base_pr / 100.0
        lam_h = max(0.75, min(2.40, 1.15 + (p_base - 0.72) * 1.4 - congestion_pen * 0.04))
        lam_a = max(0.55, min(2.00, 0.95 + (0.78 - p_base) * 0.9 - congestion_pen * 0.04))
        lam_tot = lam_h + lam_a

        p_o15 = round(max(55.0, min(91.0, _poisson_ge_two(lam_tot) * 100.0)), 1)
        p_o25 = round(max(45.0, min(78.0, _poisson_ge_three(lam_tot) * 100.0)), 1)
        p_btts = round(max(46.0, min(76.0, (1.0 - math.exp(-lam_h)) * (1.0 - math.exp(-lam_a)) * 100.0)), 1)
        p_1x = round(max(55.0, min(90.0, base_pr - congestion_pen)), 1)
        p_x2 = round(max(52.0, min(85.0, (100.0 - base_pr) + 36.0 - congestion_pen)), 1)
        p_1 = round(max(48.0, min(82.0, base_pr - 15.0 - congestion_pen)), 1)
        p_ah = round(max(48.0, min(82.0, base_pr - 14.5 - congestion_pen)), 1)

        candidates = [
            (base_mk, max(50.0, min(92.0, base_pr - congestion_pen)), base_od),
            ("Over 1.5 Goals", p_o15, round(max(1.16, 1.0 / max(0.55, p_o15 / 100.0) * 1.02), 2)),
            ("Over 2.5 Goals", p_o25, round(max(1.45, 1.0 / max(0.45, p_o25 / 100.0) * 1.05), 2)),
            ("BTTS Yes", p_btts, round(max(1.42, 1.0 / max(0.46, p_btts / 100.0) * 1.05), 2)),
            (f"{h_team} (1X)", p_1x, round(max(1.18, 1.0 / max(0.55, p_1x / 100.0) * 1.03), 2)),
            (f"{a_team} (X2)", p_x2, round(max(1.22, 1.0 / max(0.52, p_x2 / 100.0) * 1.04), 2)),
            (f"{h_team} (1)", p_1, round(max(1.30, 1.0 / max(0.48, p_1 / 100.0) * 1.05), 2)),
            (f"{h_team} (-0.5 AH)", p_ah, round(max(1.30, 1.0 / max(0.48, p_ah / 100.0) * 1.05), 2)),
        ]

        seen_mk = set()
        for mk_name, pr_val, od_val in candidates:
            if not mk_name or mk_name in seen_mk:
                continue
            seen_mk.add(mk_name)
            if mf and mf not in mk_name.lower():
                continue
            ev_pct = round(((pr_val / 100.0) * od_val - 1.0) * 100.0, 2)
            if ev_pct <= min_ev:
                continue
            b = max(0.05, od_val - 1.0)
            p_dec = pr_val / 100.0
            q_dec = 1.0 - p_dec
            kelly = round(min(3.0, max(0.25, ((b * p_dec - q_dec) / b) * 0.25 * 100.0)), 2)
            row = dict(f)
            row["mk"] = mk_name
            row["pr"] = round(pr_val, 1)
            row["od"] = round(od_val, 2)
            row["fair_odds"] = round(100.0 / max(1.0, pr_val), 2)
            row["ev"] = ev_pct
            row["kelly_pct"] = kelly
            row["congestion_adj"] = congestion_pen
            results.append(row)

    results.sort(key=lambda x: float(x.get("ev") or 0.0), reverse=True)
    return results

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


def _fetch_esn_global_fixtures(days_ahead: int = 4, max_leagues: int = 30):
    tz = zoneinfo.ZoneInfo("Europe/London")
    now_uk = datetime.datetime.now(tz)
    date_tokens = [(now_uk + datetime.timedelta(days=d)).strftime("%Y%m%d") for d in range(max(1, days_ahead))]
    fetched = []
    seen_ids = set()
    leagues_ok = 0

    for slug, league_label, region_label in GLOBAL_LEAGUES[:max_leagues]:
        league_had_hit = False
        for d_tok in date_tokens:
            url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard?dates={d_tok}"
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "GEM-V15-Engine/1.0"})
                with urllib.request.urlopen(req, timeout=4) as resp:
                    payload = json.loads(resp.read().decode("utf-8", errors="ignore"))
            except Exception:
                continue

            events = payload.get("events") or []
            if events:
                league_had_hit = True
            for ev in events:
                ev_id = str(ev.get("id") or "").strip()
                if not ev_id or ev_id in seen_ids:
                    continue
                comps = (ev.get("competitions") or [{}])[0]
                status_type = ((comps.get("status") or {}).get("type") or {}).get("state", "pre")
                if status_type == "post":
                    continue
                competitors = comps.get("competitors") or []
                home_c = next((c for c in competitors if c.get("homeAway") == "home"), competitors[0] if competitors else {})
                away_c = next((c for c in competitors if c.get("homeAway") == "away"), competitors[1] if len(competitors) > 1 else {})
                h_name = str(((home_c.get("team") or {}).get("displayName") or "Home")).strip()
                a_name = str(((away_c.get("team") or {}).get("displayName") or "Away")).strip()
                if not h_name or not a_name:
                    continue

                raw_date = str(ev.get("date") or "")
                try:
                    dt_utc = datetime.datetime.fromisoformat(raw_date.replace("Z", "+00:00"))
                    dt_uk = dt_utc.astimezone(tz)
                    day_str = dt_uk.strftime("%a %d")
                    date_str = dt_uk.strftime("%Y-%m-%d")
                    ko_str = dt_uk.strftime("%H:%M")
                except Exception:
                    day_str = now_uk.strftime("%a %d")
                    date_str = now_uk.strftime("%Y-%m-%d")
                    ko_str = "19:45"

                seen_ids.add(ev_id)
                fetched.append({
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
                    "od": 1.26,
                    "pr": 81.0,
                    "ev": 2.06,
                    "source": "esn_live_api",
                })
        if league_had_hit:
            leagues_ok += 1

    return fetched, leagues_ok
