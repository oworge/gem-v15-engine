from pathlib import Path

p = Path("part1_backend.py")
src = p.read_text(encoding="utf-8")

ensemble_addon = """

_KALSHI_CACHE = {"ts": 0.0, "prices": {}}

def _fetch_kalshi_soccer_probs() -> dict:
    import time
    now = time.time()
    if now - _KALSHI_CACHE["ts"] < 1800 and _KALSHI_CACHE["prices"]:
        return _KALSHI_CACHE["prices"]
    prices = {}
    url = "https://api.elections.kalshi.com/trade-api/v2/markets?status=open&limit=200"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            payload = _json.loads(resp.read().decode("utf-8"))
        for m in (payload.get("markets") or []):
            title = (m.get("title") or "").lower()
            if not any(k in title for k in ("fc", "united", "city", "premier", "champions", "la liga", "serie a", "bundesliga", "ligue 1", "win", "match")):
                continue
            yb = float(m.get("yes_bid") or 0)
            ya = float(m.get("yes_ask") or 0)
            mid = ((yb + ya) / 2.0) if (yb > 0 and ya > 0) else float(m.get("last_price") or 0)
            if 5.0 <= mid <= 95.0:
                prices[title] = round(mid / 100.0, 4)
    except Exception:
        pass
    _KALSHI_CACHE["ts"] = now
    _KALSHI_CACHE["prices"] = prices
    return prices

def _kalshi_blend_prob(home: str, away: str, model_p_home: float) -> float:
    k_map = _fetch_kalshi_soccer_probs()
    if not k_map:
        return model_p_home
    hk, ak = (home or "").lower().strip(), (away or "").lower().strip()
    for title, kp in k_map.items():
        if hk and hk in title and ("win" in title or "beat" in title):
            return round(0.65 * model_p_home + 0.35 * kp, 4)
        if ak and ak in title and ("win" in title or "beat" in title):
            return round(0.65 * model_p_home + 0.35 * max(0.05, 1.0 - kp - 0.26), 4)
    return model_p_home

def _steam_edge_bonus(slug: str, event_id: str, od: float) -> float:
    try:
        conn = sqlite3.connect("syndicate_ledger.db")
        ensure_elo_and_clv_tables(conn)
        row = conn.execute("SELECT open_odds FROM clv_snapshots WHERE match_key = ?", (f"{slug}:{event_id}",)).fetchone()
        conn.close()
        if row and row[0] and float(row[0]) > od > 1.05:
            drop_pct = (float(row[0]) - od) / float(row[0])
            if drop_pct >= 0.04:
                return round(min(2.5, drop_pct * 25.0), 2)
    except Exception:
        pass
    return 0.0
"""

if "_fetch_kalshi_soccer_probs" not in src:
    src = src + ensemble_addon
    src = src.replace(
        "p_home = sum(mat[i][j] for i in range(7) for j in range(7) if i > j)",
        "p_home = _kalshi_blend_prob(h, a, sum(mat[i][j] for i in range(7) for j in range(7) if i > j))",
        1,
    )
    src = src.replace(
        "ev = round((pr / 100.0) * od * 100.0 - 100.0, 2)",
        "ev = round((pr / 100.0) * od * 100.0 - 100.0 + (_steam_edge_bonus(str(f.get('slug') or ''), str(f.get('id') or '').split('-')[-1], od) if idx == 5 else 0.0), 2)",
        1,
    )
    p.write_text(src, encoding="utf-8")
    print("ENSEMBLE_SIGNALS_INTEGRATED")
