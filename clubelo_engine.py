import csv, io, os, re, unicodedata, urllib.request

def _norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode("ascii").lower()
    s = re.sub(r"\b(fc|cf|sk|nk|ac|as|fk|bk|ik|sc|sv|vfb|vfl|rc|cd|ud|sd|real|athletic|sporting|club|de|st|saint)\b", " ", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()

def load_elo_map(date_iso, cache_dir):
    os.makedirs(cache_dir, exist_ok=True)
    cfp = os.path.join(cache_dir, f"clubelo_{date_iso.replace('-','_')}.csv")
    raw_txt = ""
    if os.path.exists(cfp) and os.path.getsize(cfp) > 500:
        raw_txt = open(cfp, encoding="utf-8", errors="ignore").read()
    else:
        try:
            req = urllib.request.Request(f"http://api.clubelo.com/{date_iso}", headers={"User-Agent": "GEM-V20-Elo"})
            with urllib.request.urlopen(req, timeout=8) as r:
                raw_txt = r.read().decode("utf-8", errors="ignore")
            if len(raw_txt) > 500:
                open(cfp, "w", encoding="utf-8").write(raw_txt)
        except Exception:
            return {}
    elo_map = {}
    for row in csv.DictReader(io.StringIO(raw_txt)):
        club = row.get("Club", "").strip()
        try:
            elo = float(row.get("Elo", 0))
        except ValueError:
            continue
        if club and elo > 1000:
            elo_map[_norm(club)] = elo
    return elo_map

def elo_goal_shift(hn, an, elo_map):
    if not elo_map:
        return 0.0, 0.0, ""
    nh, na = _norm(hn), _norm(an)
    eh = elo_map.get(nh) or next((v for k, v in elo_map.items() if nh and (nh in k or k in nh)), None)
    ea = elo_map.get(na) or next((v for k, v in elo_map.items() if na and (na in k or k in na)), None)
    if not eh or not ea:
        return 0.0, 0.0, ""
    diff = eh - ea
    # Convert Elo gap into expected goal adjustment (+/- 0.35 max)
    shift = max(-0.35, min(0.35, (diff / 400.0) * 0.42))
    tag = f" | Elo {int(round(eh))}v{int(round(ea))} ({diff:+.0f})"
    return shift, -shift * 0.85, tag