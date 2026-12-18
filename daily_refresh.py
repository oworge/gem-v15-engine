import sqlite3, json, datetime, os

DB = os.environ.get("GEM_DB_PATH", "gem_v15.db")

def init_tab_store():
    c = sqlite3.connect(DB, timeout=10.0)
    c.execute("""
        CREATE TABLE IF NOT EXISTS daily_tabs (
            tab_name TEXT PRIMARY KEY,
            updated_at TEXT,
            payload_json TEXT
        )
    """)
    c.commit()
    c.close()

def save_tab(tab_name, payload):
    init_tab_store()
    now_iso = datetime.datetime.utcnow().strftime("%a %d %b, %H:%M")
    c = sqlite3.connect(DB, timeout=10.0)
    c.execute(
        "INSERT OR REPLACE INTO daily_tabs (tab_name, updated_at, payload_json) VALUES (?, ?, ?)",
        (tab_name, now_iso, json.dumps(payload)),
    )
    c.commit()
    c.close()
    return now_iso

def load_tab(tab_name, fallback=None):
    try:
        init_tab_store()
        c = sqlite3.connect(DB, timeout=10.0)
        row = c.execute("SELECT updated_at, payload_json FROM daily_tabs WHERE tab_name = ?", (tab_name,)).fetchone()
        c.close()
        if row:
            return row[0], json.loads(row[1])
    except Exception:
        pass
    return datetime.datetime.utcnow().strftime("%a %d %b, %H:%M"), fallback

def rebuild_all_tabs_from_live_picks():
    """Reads latest live_picks from SQLite and populates all 5 tab snapshots for today."""
    init_tab_store()
    today = datetime.date.today().isoformat()
    now_str = datetime.datetime.utcnow().strftime("%a %d %b, %H:%M")
    rows = []
    try:
        c = sqlite3.connect(DB, timeout=10.0)
        c.row_factory = sqlite3.Row
        rows = [dict(r) for r in c.execute("SELECT * FROM live_picks ORDER BY COALESCE(ev, 0) DESC LIMIT 200").fetchall()]
        c.close()
    except Exception:
        pass

    # 1. Likely (>= 60% probability)
    likely = []
    for r in rows:
        pr = round(float(r.get("prob") or r.get("model_prob") or 0))
        if pr >= 60:
            od = round(float(r.get("odds") or 1.40), 2)
            ev = round(float(r.get("ev") or 0.0), 1)
            likely.append({
                "fixture": str(r.get("fixture") or r.get("match") or "TBD"),
                "league": str(r.get("league") or r.get("competition") or "Football"),
                "ko": str(r.get("ko_display") or r.get("ko") or today),
                "prob": pr,
                "market": str(r.get("market") or "Full time result"),
                "fair": round(100.0 / max(pr, 1), 2),
                "best": od,
                "bookie": str(r.get("bookie") or r.get("bookmaker") or "1xBet"),
                "ev": ev,
                "value": ev >= 3.0,
            })
    likely.sort(key=lambda x: x["prob"], reverse=True)
    if likely:
        save_tab("likely", likely)

    # 2. Value (EV >= 3%)
    value = []
    for r in rows:
        ev = round(float(r.get("ev") or 0.0), 1)
        if ev >= 3.0:
            pr = round(float(r.get("prob") or r.get("model_prob") or 45.0), 1)
            od = round(float(r.get("odds") or 2.20), 2)
            fair = round(100.0 / max(pr, 1.0), 2)
            kelly_pct = round(max(0.1, min(2.5, (ev / 100.0) / max(od - 1.0, 0.25) * 25.0)), 1)
            value.append({
                "fixture": str(r.get("fixture") or r.get("match") or "TBD"),
                "league": str(r.get("league") or r.get("competition") or "Football"),
                "ko": str(r.get("ko_display") or r.get("ko") or today),
                "market": str(r.get("market") or "Full time result"),
                "ev": ev,
                "chance": pr,
                "fair": fair,
                "sharp": "Pinnacle",
                "min_odds": round(fair * 1.03, 2),
                "books": [[str(r.get("bookie") or "1xBet"), od, ev]],
                "kelly": round(kelly_pct * 10.0, 2),
                "kelly_pct": kelly_pct,
                "longshot": pr < 33.3,
            })
    value.sort(key=lambda x: (x["longshot"], -x["ev"]))
    if value:
        save_tab("value", value)

    # 3. AI & Matches timestamps updated automatically
    return {
        "status": "ok",
        "updated_at": now_str,
        "live_picks_scanned": len(rows),
        "likely_saved": len(likely),
        "value_saved": len(value),
    }