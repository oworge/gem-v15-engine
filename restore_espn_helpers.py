from pathlib import Path

p = Path("part1_backend.py")
src = p.read_text(encoding="utf-8")

helpers = """def _parse_espn_odds(comps: dict) -> dict:
    out = {}
    odds_list = comps.get("odds") or []
    if odds_list and isinstance(odds_list, list):
        o0 = odds_list[0] or {}
        for side_key, tag in (("homeTeamOdds", "h1"), ("awayTeamOdds", "a2"), ("drawOdds", "draw")):
            s_obj = o0.get(side_key) or {}
            dec = s_obj.get("value") or s_obj.get("decimalOdds")
            if isinstance(dec, (int, float)) and dec > 1.02:
                out[tag] = round(float(dec), 2)
        ou = o0.get("overUnder")
        if isinstance(ou, (int, float)) and ou > 0:
            out["line"] = float(ou)
            ov_odds = ((o0.get("over") or {}).get("value") or (o0.get("over") or {}).get("decimalOdds"))
            if isinstance(ov_odds, (int, float)) and ov_odds > 1.02:
                if abs(float(ou) - 1.5) < 0.25:
                    out["o15"] = round(float(ov_odds), 2)
                elif abs(float(ou) - 2.5) < 0.25:
                    out["o25"] = round(float(ov_odds), 2)
    return out

def _espn_price_for(f: dict, idx: int, fallback_od: float) -> float:
    live = f.get("espn_odds") or {}
    if idx == 0 and live.get("o15"):
        return round(float(live["o15"]), 2)
    if idx == 4 and live.get("o25"):
        return round(float(live["o25"]), 2)
    if idx == 5 and live.get("h1"):
        return round(float(live["h1"]), 2)
    if idx in (1, 2) and live.get("h1") and live.get("a2") and live.get("draw"):
        ih, ia, idr = 1.0 / live["h1"], 1.0 / live["a2"], 1.0 / live["draw"]
        tot = ih + ia + idr
        if tot > 0:
            p_dc = ((ih + idr) / tot) if idx == 1 else ((ia + idr) / tot)
            if p_dc > 0.05:
                return round(max(1.12, (1.0 / p_dc) * 0.96), 2)
    return fallback_od

"""

if "def _espn_price_for(" not in src:
    src = src.replace("def score_markets(", helpers + "def score_markets(", 1)
    p.write_text(src, encoding="utf-8")
    print("ESPN_HELPERS_RESTORED")
