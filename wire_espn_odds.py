from pathlib import Path

p = Path("part1_backend.py")
src = p.read_text(encoding="utf-8")

# Remove external The Odds API helper if previously added
if "ODDS_API_KEY" in src:
    start = src.index("\nODDS_API_KEY = ")
    end = src.index("\ndef score_markets(")
    src = src[:start] + "\n" + src[end:]

espn_helper = """
def _parse_espn_odds(comps: dict) -> dict:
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
    pred = comps.get("predictor") or {}
    for k_src, tag in ((("homeTeam", "gameProjection"), "p_h"), (("awayTeam", "gameProjection"), "p_a")):
        pass
    h_p = ((pred.get("homeTeam") or {}).get("gameProjection"))
    a_p = ((pred.get("awayTeam") or {}).get("gameProjection"))
    if isinstance(h_p, (int, float)) and h_p > 0:
        out["espn_p_h"] = float(h_p)
    if isinstance(a_p, (int, float)) and a_p > 0:
        out["espn_p_a"] = float(a_p)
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

src = src.replace("def score_markets(", espn_helper + "\ndef score_markets(", 1)
src = src.replace("        od = _live_price_for(f, idx, fallback_od)\n", "")
src = src.replace(
    "        fallback_od = round(max(1.16, min(6.50, (100.0 / pr) / vig)), 2)\n        od = round(max(1.16, min(6.50, (100.0 / pr) / vig)), 2)",
    "        fallback_od = round(max(1.16, min(6.50, (100.0 / pr) / vig)), 2)\n        od = _espn_price_for(f, idx, fallback_od)",
    1,
)
src = src.replace(
    "        fallback_od = round(max(1.16, min(6.50, (100.0 / pr) / vig)), 2)",
    "        fallback_od = round(max(1.16, min(6.50, (100.0 / pr) / vig)), 2)\n        od = _espn_price_for(f, idx, fallback_od)",
    1,
)
src = src.replace(
    "    odds_map = _fetch_live_odds_map([s for s, _, _ in GLOBAL_LEAGUES])\n    tasks = [(s, l, r, t, tz, odds_map) for s, l, r in GLOBAL_LEAGUES for t in toks]",
    "    tasks = [(s, l, r, t, tz) for s, l, r in GLOBAL_LEAGUES for t in toks]",
    1,
)
src = src.replace(
    "def _fetch_one(args):\n    slug, lg, reg, d_tok, tz, odds_map = args",
    "def _fetch_one(args):\n    slug, lg, reg, d_tok, tz = args",
    1,
)
src = src.replace(
    '        l_odds = odds_map.get(f"{hn.lower()}|{an.lower()}", {})\n        base = {"id": f"esn-{slug}-{ev_id}", "day": day_s, "date": date_s, "region": reg, "league": lg, "match": f"{hn} v {an}", "h": hn, "a": an, "ko": ko_s, "h_att": h_att, "h_vuln": h_vuln, "a_att": a_att, "a_vuln": a_vuln, "live_odds": l_odds}',
    '        e_odds = _parse_espn_odds(comps)\n        base = {"id": f"esn-{slug}-{ev_id}", "day": day_s, "date": date_s, "region": reg, "league": lg, "match": f"{hn} v {an}", "h": hn, "a": an, "ko": ko_s, "h_att": h_att, "h_vuln": h_vuln, "a_att": a_att, "a_vuln": a_vuln, "espn_odds": e_odds}',
    1,
)
src = src.replace('"source": "esn_dixon_coles"', '"source": "esn_native_dc"', 1)

p.write_text(src, encoding="utf-8")
print("ESPN_NATIVE_ODDS_WIRED")
