import re

with open("elo_engine.py", "r", encoding="utf-8") as f:
    s = f.read()

s = re.sub(r'\n?# === GEM ELO SETTLE SYNC START ===.*?# === GEM ELO SETTLE SYNC END ===\n?', '', s, flags=re.S)

sync_block = r'''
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
'''

s = s + "\n" + sync_block
with open("elo_engine.py", "w", encoding="utf-8") as f:
    f.write(s)

print("[OK] Added sync_settled_elo() to elo_engine.py")