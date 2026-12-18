import os, json, urllib.request
import v20_math

def _fetch_external_scoreai(match_name, league):
    url = os.environ.get("SCOREAI_API_URL", "").strip()
    key = os.environ.get("SCOREAI_API_KEY", "").strip()
    if not url:
        return None
    try:
        req = urllib.request.Request(
            f"{url}?match={urllib.request.quote(match_name)}&league={urllib.request.quote(league)}",
            headers={"Authorization": f"Bearer {key}", "User-Agent": "GEM-V20-ScoreAI"}
        )
        with urllib.request.urlopen(req, timeout=4) as r:
            return json.loads(r.read().decode())
    except Exception:
        return None

def analyze_fixture(match_name, league, lh, la, rho=-0.11):
    ext = _fetch_external_scoreai(match_name, league)
    if ext and "lh" in ext and "la" in ext:
        lh = 0.70 * lh + 0.30 * float(ext["lh"])
        la = 0.70 * la + 0.30 * float(ext["la"])

    grid = v20_math.dc_grid(lh, la, rho, 7)
    scores = []
    for i in range(7):
        for j in range(7):
            scores.append((grid[i][j], f"{i}-{j}"))
    scores.sort(reverse=True)

    top3 = scores[:3]
    cluster_pct = round(sum(p for p, _ in top3) * 100.0, 1)
    top3_str = " / ".join(f"{sc} ({int(round(p*100))}%)" for p, sc in top3)

    tot_xg = lh + la
    diff_xg = lh - la
    if diff_xg >= 0.95:
        script = "Home Control"
    elif diff_xg <= -0.95:
        script = "Away Control"
    elif tot_xg >= 2.85:
        script = "Open Goal Fest"
    elif tot_xg <= 2.15:
        script = "Tight Low-Scoring"
    else:
        script = "Balanced Contest"

    return {
        "best_score": top3[0][1],
        "top3_scores": top3_str,
        "cluster_pct": cluster_pct,
        "script": script,
        "source": "ScoreAI-Hybrid" if ext else "ScoreAI-V20"
    }