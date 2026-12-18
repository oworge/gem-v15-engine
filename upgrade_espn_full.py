from pathlib import Path

p = Path("part1_backend.py")
src = p.read_text(encoding="utf-8")

addon = """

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
"""

if "run_espn_auto_settle_and_elo" not in src:
    src = src + addon
    # Blend rolling team Elo boost into lam_h and lam_a if present
    src = src.replace(
        "lam_h = max(0.55, min(2.95, lg_h * ha_mult * h_att * a_vuln * cong_h))",
        "lam_h = max(0.55, min(2.95, lg_h * ha_mult * h_att * a_vuln * cong_h * _get_team_elo_boost(h, True)))",
        1,
    )
    src = src.replace(
        "lam_a = max(0.45, min(2.65, lg_a * a_att * h_vuln * cong_a))",
        "lam_a = max(0.45, min(2.65, lg_a * a_att * h_vuln * cong_a * _get_team_elo_boost(a, False)))",
        1,
    )
    p.write_text(src, encoding="utf-8")
    print("ESPN_FULL_SUITE_ADDED")
