import os, glob, json
from datetime import datetime, timedelta

UEFA_KEYS = ("champions league", "europa league", "conference league", "uefa")

def load_recent_uefa_teams(data_dir, target_date_str):
    """Scans the past 3 days of archived slates for teams that played UEFA midweek fixtures."""
    fatigued = set()
    try:
        dt = datetime.strptime(target_date_str[:10], "%Y-%m-%d")
    except Exception:
        dt = datetime.utcnow()

    for delta in (1, 2, 3):
        d_str = (dt - timedelta(days=delta)).strftime("%Y-%m-%d")
        for fp in glob.glob(os.path.join(data_dir, f"*{d_str}*.json")):
            try:
                pay = json.load(open(fp, encoding="utf-8"))
                for p in pay.get("picks", []):
                    comp = (p.get("competition") or p.get("league") or "").lower()
                    if any(k in comp for k in UEFA_KEYS):
                        m = p.get("match", "")
                        if " vs " in m:
                            h, a = m.split(" vs ", 1)
                            fatigued.add(h.strip().lower())
                            fatigued.add(a.strip().lower())
                        elif " v " in m:
                            h, a = m.split(" v ", 1)
                            fatigued.add(h.strip().lower())
                            fatigued.add(a.strip().lower())
            except Exception:
                continue
    return fatigued

def apply_fatigue_delta(home_name, away_name, lh, la, fatigued_teams):
    """Applies -7% attack decay and +5% opponent xG boost when a side has <72h UEFA turnaround."""
    h_key = (home_name or "").strip().lower()
    a_key = (away_name or "").strip().lower()
    h_tired = any(h_key in t or t in h_key for t in fatigued_teams if len(t) > 3)
    a_tired = any(a_key in t or t in a_key for t in fatigued_teams if len(t) > 3)

    tags = []
    if h_tired and not a_tired:
        lh = round(lh * 0.93, 4)
        la = round(la * 1.05, 4)
        tags.append("CIRF-Home-Fatigue(-7%)")
    elif a_tired and not h_tired:
        la = round(la * 0.93, 4)
        lh = round(lh * 1.05, 4)
        tags.append("CIRF-Away-Fatigue(-7%)")
    return lh, la, tags