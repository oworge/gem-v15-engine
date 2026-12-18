import re

with open("elo_engine.py", "r", encoding="utf-8") as f:
    s = f.read()

s = re.sub(r'\n?# === GEM DYNAMIC HOME ADV START ===.*?# === GEM DYNAMIC HOME ADV END ===\n?', '', s, flags=re.S)

dyn_block = r'''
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
'''

s = s + "\n" + dyn_block
with open("elo_engine.py", "w", encoding="utf-8") as f:
    f.write(s)

print("[OK] Upgraded elo_engine.py with dynamic team-specific home advantage (H_i)")