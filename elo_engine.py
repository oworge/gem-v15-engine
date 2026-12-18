import math, sqlite3, re
from datetime import datetime, timezone

LEAGUE_PRIORS = {
    "premier league": 1760.0,
    "la liga": 1740.0,
    "serie a": 1730.0,
    "bundesliga": 1730.0,
    "ligue 1": 1700.0,
    "championship": 1590.0,
    "serie b": 1550.0,
    "segunda": 1550.0,
    "saudi pro league": 1560.0,
    "league one": 1490.0,
    "scottish championship": 1450.0,
    "league two": 1420.0,
    "copa del rey": 1580.0,
    "coppa italia": 1620.0,
    "efl cup": 1600.0,
}

def norm_team(name: str) -> str:
    s = re.sub(r"\b(fc|cf|afc|sc|ac|as|us|cd|ud|rcd|sd)\b", "", (name or "").lower())
    return re.sub(r"[^a-z0-9]+", " ", s).strip()

def default_elo(league: str = "") -> float:
    lg = (league or "").lower()
    for k, v in LEAGUE_PRIORS.items():
        if k in lg:
            return v
    return 1520.0

def ensure_elo_table(db_path: str):
    c = sqlite3.connect(db_path, timeout=15.0)
    c.execute("""
        CREATE TABLE IF NOT EXISTS team_elo (
            team_key TEXT PRIMARY KEY,
            team_name TEXT,
            elo REAL NOT NULL,
            matches INTEGER DEFAULT 0,
            updated_at TEXT
        )
    """)
    c.commit()
    c.close()

def get_elo(db_path: str, team_name: str, league: str = "") -> float:
    ensure_elo_table(db_path)
    key = norm_team(team_name)
    c = sqlite3.connect(db_path, timeout=15.0)
    row = c.execute("SELECT elo FROM team_elo WHERE team_key = ?", (key,)).fetchone()
    if row:
        c.close()
        return float(row[0])
    base = default_elo(league)
    c.execute(
        "INSERT OR IGNORE INTO team_elo (team_key, team_name, elo, matches, updated_at) VALUES (?, ?, ?, 0, ?)",
        (key, team_name, base, datetime.now(timezone.utc).isoformat()),
    )
    c.commit()
    c.close()
    return base

def modulate_lambdas(db_path: str, home: str, away: str, lam_h: float, lam_a: float, league: str = "", beta: float = 0.40, home_adv: float = 65.0):
    elo_h = get_elo(db_path, home, league)
    elo_a = get_elo(db_path, away, league)
    diff = (elo_h + home_adv) - elo_a
    exp_h = 1.0 / (1.0 + (10.0 ** (-diff / 400.0)))
    mult = math.exp(beta * (diff / 400.0))
    adj_h = round(max(0.20, lam_h * mult), 4)
    adj_a = round(max(0.20, lam_a / mult), 4)
    return adj_h, adj_a, round(elo_h, 1), round(elo_a, 1), round(exp_h * 100.0, 1)

def update_match_elo(db_path: str, home: str, away: str, goals_h: int, goals_a: int, league: str = "", is_cup: bool = False):
    elo_h = get_elo(db_path, home, league)
    elo_a = get_elo(db_path, away, league)
    diff = (elo_h + 65.0) - elo_a
    exp_h = 1.0 / (1.0 + (10.0 ** (-diff / 400.0)))
    score_h = 1.0 if goals_h > goals_a else (0.5 if goals_h == goals_a else 0.0)
    margin_mult = math.log(abs(goals_h - goals_a) + 1.0) + 1.0
    k = 16.0 if is_cup else 24.0
    delta = k * margin_mult * (score_h - exp_h)
    now = datetime.now(timezone.utc).isoformat()
    c = sqlite3.connect(db_path, timeout=15.0)
    c.execute("UPDATE team_elo SET elo = ?, matches = matches + 1, updated_at = ? WHERE team_key = ?", (round(elo_h + delta, 2), now, norm_team(home)))
    c.execute("UPDATE team_elo SET elo = ?, matches = matches + 1, updated_at = ? WHERE team_key = ?", (round(elo_a - delta, 2), now, norm_team(away)))
    c.commit()
    c.close()
    return round(elo_h + delta, 1), round(elo_a - delta, 1)

# === GEM ELO SETTLE SYNC START ===
def sync_settled_elo(db_path: str) -> dict:
    """Idempotently scan settled fixtures in SQLite and apply update_match_elo() once per match."""
    ensure_elo_table(db_path)
    c = sqlite3.connect(db_path, timeout=15.0)
    c.row_factory = sqlite3.Row
    cur = c.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS elo_settled_matches (
            match_uid TEXT PRIMARY KEY,
            home TEXT,
            away TEXT,
            score TEXT,
            settled_at TEXT
        )
    """)
    c.commit()

    tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    updated = []
    skipped = 0

    for tbl in tables:
        if tbl in ("team_elo", "elo_settled_matches"):
            continue
        cols = [r[1] for r in cur.execute(f"PRAGMA table_info({tbl})").fetchall()]
        if not any(k in cols for k in ("fixture", "match", "home")):
            continue
        rows = cur.execute(f"SELECT * FROM {tbl} LIMIT 2000").fetchall()
        for r in rows:
            d = dict(r)
            status = str(d.get("status") or d.get("result") or "").upper()
            if status not in ("WON", "LOST", "PUSH", "SETTLED", "FT", "WIN", "LOSS"):
                continue

            # Extract home & away team names
            home = str(d.get("home") or d.get("home_team") or "").strip()
            away = str(d.get("away") or d.get("away_team") or "").strip()
            if (not home or not away) and (d.get("fixture") or d.get("match")):
                fx = str(d.get("fixture") or d.get("match"))
                parts = re.split(r"\s+vs\.?\s+|\s+v\s+|\s+-\s+", fx, maxsplit=1, flags=re.I)
                if len(parts) == 2:
                    home, away = parts[0].strip(), parts[1].strip()
            if not home or not away:
                continue

            # Extract final score (supports home_goals/away_goals or score string like "2-1")
            gh, ga = d.get("home_goals"), d.get("away_goals")
            if gh is None or ga is None:
                sc_str = str(d.get("score") or d.get("final_score") or d.get("ft_score") or "")
                m_sc = re.search(r"(\d+)\s*[-:]\s*(\d+)", sc_str)
                if m_sc:
                    gh, ga = int(m_sc.group(1)), int(m_sc.group(2))
            if gh is None or ga is None:
                continue

            gh, ga = int(gh), int(ga)
            raw_dt = str(d.get("match_date") or d.get("date") or d.get("kickoff") or "")
            m_dt = re.search(r"(\d{4}-\d{2}-\d{2})", raw_dt)
            iso_day = m_dt.group(1) if m_dt else datetime.now(timezone.utc).strftime("%Y-%m-%d")

            match_uid = f"{iso_day}:{norm_team(home)}_vs_{norm_team(away)}"
            already = cur.execute("SELECT 1 FROM elo_settled_matches WHERE match_uid = ?", (match_uid,)).fetchone()
            if already:
                skipped += 1
                continue

            league = str(d.get("league") or d.get("competition") or "")
            is_cup = any(w in league.lower() for w in ("cup", "copa", "coppa", "pokal", "coupe", "trophy", "shield"))
            new_h, new_a = update_match_elo(db_path, home, away, gh, ga, league=league, is_cup=is_cup)

            cur.execute(
                "INSERT INTO elo_settled_matches (match_uid, home, away, score, settled_at) VALUES (?, ?, ?, ?, ?)",
                (match_uid, home, away, f"{gh}-{ga}", datetime.now(timezone.utc).isoformat()),
            )
            c.commit()
            updated.append({
                "match_uid": match_uid,
                "home": home,
                "away": away,
                "score": f"{gh}-{ga}",
                "new_elo_home": new_h,
                "new_elo_away": new_a,
                "k_factor": 16 if is_cup else 24,
            })

    c.close()
    return {"status": "ok", "elo_updated_count": len(updated), "skipped_already_synced": skipped, "updates": updated}
# === GEM ELO SETTLE SYNC END ===


# === GEM DYNAMIC HOME ADV START ===
def ensure_dynamic_home_col(db_path: str):
    ensure_elo_table(db_path)
    c = sqlite3.connect(db_path, timeout=15.0)
    cols = [r[1] for r in c.execute("PRAGMA table_info(team_elo)").fetchall()]
    if "home_adv" not in cols:
        c.execute("ALTER TABLE team_elo ADD COLUMN home_adv REAL DEFAULT 65.0")
        c.commit()
    c.close()

def get_dynamic_home_adv(db_path: str, home: str, league: str = "") -> float:
    ensure_dynamic_home_col(db_path)
    lg = (league or "").lower()
    is_cup = any(w in lg for w in ("cup", "copa", "coppa", "pokal", "coupe", "trophy", "shield"))
    key = norm_team(home)
    c = sqlite3.connect(db_path, timeout=15.0)
    row = c.execute("SELECT home_adv FROM team_elo WHERE team_key = ?", (key,)).fetchone()
    c.close()
    base_ha = float(row[0]) if (row and row[0] is not None) else 65.0
    # Domestic cup ties carry ~45% lower home-field edge due to rotation & mixed crowds
    return round(base_ha * 0.55 if is_cup else base_ha, 2)

_orig_modulate_lambdas = modulate_lambdas
def modulate_lambdas(db_path: str, home: str, away: str, lam_h: float, lam_a: float, league: str = "", beta: float = 0.40, home_adv: float = None):
    dyn_ha = get_dynamic_home_adv(db_path, home, league) if home_adv is None else float(home_adv)
    return _orig_modulate_lambdas(db_path, home, away, lam_h, lam_a, league=league, beta=beta, home_adv=dyn_ha)

_orig_update_match_elo = update_match_elo
def update_match_elo(db_path: str, home: str, away: str, goals_h: int, goals_a: int, league: str = "", is_cup: bool = False):
    res = _orig_update_match_elo(db_path, home, away, goals_h, goals_a, league=league, is_cup=is_cup)
    try:
        ensure_dynamic_home_col(db_path)
        key_h = norm_team(home)
        c = sqlite3.connect(db_path, timeout=15.0)
        row = c.execute("SELECT home_adv FROM team_elo WHERE team_key = ?", (key_h,)).fetchone()
        cur_ha = float(row[0]) if (row and row[0] is not None) else 65.0
        actual_h = 1.0 if goals_h > goals_a else (0.5 if goals_h == goals_a else 0.0)
        # Slowly adapt team-specific home advantage between +25 and +105 Elo
        step = 2.0 if not is_cup else 0.8
        new_ha = max(25.0, min(105.0, cur_ha + step * (actual_h - 0.55)))
        c.execute("UPDATE team_elo SET home_adv = ? WHERE team_key = ?", (round(new_ha, 2), key_h))
        c.commit()
        c.close()
    except Exception:
        pass
    return res
# === GEM DYNAMIC HOME ADV END ===
