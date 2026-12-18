from pathlib import Path
import sqlite3

p = Path("part1_backend.py")
src = p.read_text(encoding="utf-8")

helper = """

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
"""

if "def rescore_existing_picks(" not in src:
    p.write_text(src + helper, encoding="utf-8")
    print("RESCORE_HELPER_ADDED")
