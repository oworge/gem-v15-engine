import glob, re, sqlite3

for path in glob.glob("*.py"):
    if path == "nuclear_no_ah.py":
        continue
    s = open(path, "r", encoding="utf-8").read()
    orig = s

    # Strip any line generating "+1.5 AH" or " AH" markets
    s = re.sub(r'^[^\n]*["\'][^"\']*\bAH\b[^"\']*["\'][^\n]*\n', '', s, flags=re.M)

    # Rename/remove Asian Handicap tab labels
    s = s.replace("Asian Handicap &amp; DNB", "Draw No Bet (DNB)").replace("Asian Handicap & DNB", "Draw No Bet (DNB)")
    s = s.replace("Asian Handicap", "Draw No Bet")

    # Enforce hard response filter in /api/picks
    if '@app.route("/api/picks")' in s and "GEM_NO_AH_GUARD" not in s:
        s = re.sub(
            r'return jsonify\(\{\s*"picks"\s*:\s*([a-zA-Z0-9_]+)',
            r'# GEM_NO_AH_GUARD\n    \1 = [p for p in \1 if "AH" not in str(p.get("market", "")) and "AH" not in str(p.get("selection", ""))]\n    return jsonify({"picks": \1',
            s
        )

    if s != orig:
        open(path, "w", encoding="utf-8").write(s)
        print(f"[PATCHED] {path}")

for db_path in glob.glob("*.db") + glob.glob("*.sqlite*"):
    try:
        conn = sqlite3.connect(db_path)
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        for t in tables:
            cols = [c[1] for c in conn.execute(f"PRAGMA table_info({t})").fetchall()]
            for col in ("market", "selection", "pick"):
                if col in cols:
                    conn.execute(f"DELETE FROM {t} WHERE {col} LIKE '%AH%'")
        conn.commit()
        conn.close()
        print(f"[DB PURGED] {db_path}")
    except Exception as e:
        print(f"[DB SKIP] {db_path}: {e}")
