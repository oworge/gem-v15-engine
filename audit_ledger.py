import datetime as dt
import hashlib
import math
import os
import requests
from google.cloud import firestore

CUP_KEYWORDS = (
    "copa del rey", "fa cup", "efl cup", "carabao", "dfb-pokal", "dfb pokal",
    "coppa italia", "coupe de france", "knvb beker", "scottish cup", "league cup"
)

ESPN_SETTLE_SLUGS = [
    "eng.1", "eng.2", "eng.3", "eng.4", "eng.fa", "eng.league_cup",
    "esp.1", "esp.copa_del_rey", "ger.1", "ger.dfb_pokal",
    "ita.1", "ita.coppa_italia", "fra.1", "fra.coupe_de_france",
    "ned.1", "ned.cup", "por.1", "sco.1", "sco.2",
    "uefa.champions", "uefa.europa", "uefa.europa.conf"
]

def _get_db():
    try:
        return firestore.Client()
    except Exception:
        return None

def is_cup_under_trap(match: dict) -> bool:
    league = str(match.get("league", "")).lower()
    sel = str(match.get("selection", "")).lower()
    mkt = str(match.get("market", "")).lower()
    if any(k in league for k in CUP_KEYWORDS):
        if "under " in sel or "under " in mkt:
            return True
    return False

def _pick_id(match: dict) -> str:
    raw = f"{match.get('slate_day','')}|{match.get('fixture','')}|{match.get('selection','')}".lower().strip()
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]

def _grade_selection(selection: str, home: str, away: str, hg: int, ag: int) -> tuple[str, float]:
    s = selection.lower()
    tot = hg + ag
    if "draw no bet" in s:
        if hg == ag:
            return "PUSH", 0.0
        if home.lower() in s:
            return ("WON", 1.0) if hg > ag else ("LOST", 0.0)
        return ("WON", 1.0) if ag > hg else ("LOST", 0.0)
    if "both teams to score" in s or "btts" in s:
        yes = (hg > 0 and ag > 0)
        if "no" in s:
            return ("WON", 1.0) if not yes else ("LOST", 0.0)
        return ("WON", 1.0) if yes else ("LOST", 0.0)
    if "over 2.5" in s:
        return ("WON", 1.0) if tot > 2 else ("LOST", 0.0)
    if "under 2.5" in s:
        return ("WON", 1.0) if tot < 3 else ("LOST", 0.0)
    if "under 3.5" in s:
        return ("WON", 1.0) if tot < 4 else ("LOST", 0.0)
    if "over 1.5" in s:
        return ("WON", 1.0) if tot > 1 else ("LOST", 0.0)
    if "draw" in s and "no bet" not in s:
        return ("WON", 1.0) if hg == ag else ("LOST", 0.0)
    if home.lower() in s:
        return ("WON", 1.0) if hg > ag else ("LOST", 0.0)
    if away.lower() in s:
        return ("WON", 1.0) if ag > hg else ("LOST", 0.0)
    return "PENDING", 0.0

def _fetch_completed_scores(days_back: int = 5) -> dict:
    results = {}
    now = dt.datetime.now(dt.timezone.utc)
    dates = [(now - dt.timedelta(days=d)).strftime("%Y%m%d") for d in range(days_back + 1)]
    for d_str in dates:
        for slug in ESPN_SETTLE_SLUGS:
            url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard?dates={d_str}"
            try:
                r = requests.get(url, timeout=3)
                if r.status_code != 200:
                    continue
                for ev in r.json().get("events", []):
                    comp = (ev.get("competitions") or [{}])[0]
                    st = comp.get("status", {}).get("type", {})
                    if not st.get("completed"):
                        continue
                    teams = comp.get("competitors", [])
                    if len(teams) < 2:
                        continue
                    h = next((t for t in teams if t.get("homeAway") == "home"), teams[0])
                    a = next((t for t in teams if t.get("homeAway") == "away"), teams[1])
                    hn = h.get("team", {}).get("displayName", "")
                    an = a.get("team", {}).get("displayName", "")
                    hg = int(h.get("score", 0))
                    ag = int(a.get("score", 0))
                    results[f"{hn} v {an}".lower()] = (hn, an, hg, ag, f"{hg}-{ag}")
            except Exception:
                continue
    return results

def sync_and_grade_ledger(approved_picks: list[dict]) -> dict:
    db = _get_db()
    summary = {
        "enabled": db is not None,
        "total_logged": 0,
        "settled_count": 0,
        "won_count": 0,
        "lost_count": 0,
        "push_count": 0,
        "win_rate_pct": 0.0,
        "roi_pct": 0.0,
        "avg_clv_pct": 0.0,
        "brier_score": None,
        "live_book_count": 0,
        "recent_rows": [],
    }
    if db is None:
        return summary

    col = db.collection("gm_audit_ledger")
    now_iso = dt.datetime.now(dt.timezone.utc).isoformat()

    # 1. Log new approved picks & update pre-kickoff CLV if price moves
    for m in approved_picks:
        pid = _pick_id(m)
        doc_ref = col.document(pid)
        snap = doc_ref.get()
        odds = float(m.get("odds") or 0.0)
        prob = float(m.get("prob_pct") or 50.0) / 100.0
        src = str(m.get("price_source") or "Poisson Model")
        if not snap.exists:
            doc_ref.set({
                "pick_id": pid,
                "created_at": now_iso,
                "slate_day": m.get("slate_day", ""),
                "kickoff_gmt": m.get("kickoff_gmt", ""),
                "fixture": m.get("fixture", ""),
                "league": m.get("league", ""),
                "selection": m.get("selection", ""),
                "price_source": src,
                "prob": round(prob, 4),
                "taken_odds": round(odds, 3),
                "closing_odds": round(odds, 3),
                "clv_pct": 0.0,
                "result": "PENDING",
                "final_score": "-",
                "pnl_units": 0.0,
                "brier": None,
            })
        else:
            d = snap.to_dict() or {}
            if d.get("result") == "PENDING" and odds > 1.01:
                taken = float(d.get("taken_odds") or odds)
                clv = ((taken / odds) - 1.0) * 100.0
                doc_ref.update({
                    "closing_odds": round(odds, 3),
                    "clv_pct": round(clv, 2),
                    "price_source": src,
                })

    # 2. Settle any PENDING picks whose matches have finished
    pending_docs = list(col.where("result", "==", "PENDING").stream())
    if pending_docs:
        scores = _fetch_completed_scores(days_back=5)
        for snap in pending_docs:
            d = snap.to_dict() or {}
            fx_key = str(d.get("fixture", "")).lower().strip()
            if fx_key in scores:
                hn, an, hg, ag, sc_str = scores[fx_key]
                outcome, actual_y = _grade_selection(d.get("selection", ""), hn, an, hg, ag)
                if outcome != "PENDING":
                    taken = float(d.get("taken_odds") or 0.0)
                    prob = float(d.get("prob") or 0.5)
                    pnl = (taken - 1.0) if outcome == "WON" else (-1.0 if outcome == "LOST" else 0.0)
                    brier = round((prob - actual_y) ** 2, 4) if outcome in ("WON", "LOST") else None
                    snap.reference.update({
                        "result": outcome,
                        "final_score": sc_str,
                        "pnl_units": round(pnl, 3),
                        "brier": brier,
                        "settled_at": now_iso,
                    })

    # 3. Aggregate full historical audit scorecard
    all_docs = [s.to_dict() for s in col.order_by("created_at", direction=firestore.Query.DESCENDING).limit(200).stream()]
    summary["total_logged"] = len(all_docs)
    summary["recent_rows"] = all_docs[:15]

    clvs, briers = [], []
    total_pnl = 0.0
    for d in all_docs:
        if "live" in str(d.get("price_source", "")).lower():
            summary["live_book_count"] += 1
        if d.get("clv_pct") is not None:
            clvs.append(float(d["clv_pct"]))
        res = d.get("result")
        if res in ("WON", "LOST", "PUSH"):
            summary["settled_count"] += 1
            total_pnl += float(d.get("pnl_units") or 0.0)
            if res == "WON":
                summary["won_count"] += 1
            elif res == "LOST":
                summary["lost_count"] += 1
            else:
                summary["push_count"] += 1
            if d.get("brier") is not None:
                briers.append(float(d["brier"]))

    decided = summary["won_count"] + summary["lost_count"]
    if decided > 0:
        summary["win_rate_pct"] = round((summary["won_count"] / decided) * 100.0, 1)
        summary["roi_pct"] = round((total_pnl / decided) * 100.0, 1)
    if clvs:
        summary["avg_clv_pct"] = round(sum(clvs) / len(clvs), 2)
    if briers:
        summary["brier_score"] = round(sum(briers) / len(briers), 4)

    return summary
