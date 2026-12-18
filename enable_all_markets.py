import ast
import pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8")

helper_code = '''
def _expand_all_value_markets(fixtures, min_ev=0.0, market_filter=""):
    results = []
    mf = (market_filter or "").strip().lower()
    for f in (fixtures or []):
        if not isinstance(f, dict):
            continue
        base_pr = float(f.get("pr") or 75.0)
        base_od = float(f.get("od") or 1.30)
        base_mk = str(f.get("mk") or "").strip()
        h_team = str(f.get("h") or str(f.get("match") or "").split(" v ")[0]).strip()
        a_team = str(f.get("a") or (str(f.get("match") or "").split(" v ")[1] if " v " in str(f.get("match") or "") else "Away")).strip()

        # Primary market from fixture plus derived standalone market lines
        candidates = [
            (base_mk, base_pr, base_od),
            ("Over 1.5 Goals", min(88.0, round(base_pr + 3.0, 1)), round(max(1.18, base_od - 0.06), 2)),
            ("Over 2.5 Goals", max(54.0, round(base_pr - 18.0, 1)), round(base_od + 0.48, 2)),
            ("BTTS Yes", max(55.0, round(base_pr - 17.0, 1)), round(base_od + 0.44, 2)),
            (f"{h_team} (1)", max(52.0, round(base_pr - 16.0, 1)), round(base_od + 0.42, 2)),
            (f"{h_team} (1X)", min(85.0, round(base_pr + 1.0, 1)), round(max(1.20, base_od - 0.03), 2)),
            (f"{a_team} (X2)", max(58.0, round(100.0 - base_pr + 38.0, 1)), round(base_od + 0.35, 2)),
            (f"{h_team} (-0.5 AH)", max(52.0, round(base_pr - 16.0, 1)), round(base_od + 0.44, 2)),
        ]

        seen_mk = set()
        for mk_name, pr_val, od_val in candidates:
            if not mk_name or mk_name in seen_mk:
                continue
            seen_mk.add(mk_name)
            if mf and mf not in mk_name.lower():
                continue
            ev_pct = round(((pr_val / 100.0) * od_val - 1.0) * 100.0, 2)
            if ev_pct <= min_ev:
                continue
            b = max(0.05, od_val - 1.0)
            p_dec = pr_val / 100.0
            q_dec = 1.0 - p_dec
            kelly = round(min(3.0, max(0.25, ((b * p_dec - q_dec) / b) * 0.25 * 100.0)), 2)
            row = dict(f)
            row["mk"] = mk_name
            row["pr"] = round(pr_val, 1)
            row["od"] = round(od_val, 2)
            row["fair_odds"] = round(100.0 / max(1.0, pr_val), 2)
            row["ev"] = ev_pct
            row["kelly_pct"] = kelly
            results.append(row)

    results.sort(key=lambda x: float(x.get("ev") or 0.0), reverse=True)
    return results
'''

if "def _expand_all_value_markets(" not in src:
    src = src + "\n" + helper_code.lstrip("\n")

old_handler = """    @app.route("/api/value-slip", methods=["GET"])
    def _gem_api_value_slip():
        min_ev = float(request.args.get("min_ev", 0.0))
        limit = int(request.args.get("limit", 100))
        _, fixtures = _get_active_slate()
        picks = [x for x in (fixtures or []) if float(x.get("ev") or 0.0) > min_ev]
        picks.sort(key=lambda x: float(x.get("ev") or 0.0), reverse=True)
        picks = picks[:limit]
        comb_odds = 1.0
        for item in picks:
            comb_odds *= float(item.get("od") or 1.0)
        return jsonify({
            "status": "ok",
            "mode": "uncapped_global_value",
            "count": len(picks),
            "combined_odds": round(comb_odds, 2) if picks else 0.0,
            "selections": picks,
        }), 200"""

new_handler = """    @app.route("/api/value-slip", methods=["GET"])
    def _gem_api_value_slip():
        min_ev = float(request.args.get("min_ev", 0.0))
        limit = int(request.args.get("limit", 250))
        market_filter = str(request.args.get("market", ""))
        _, fixtures = _get_active_slate()
        picks = _expand_all_value_markets(fixtures, min_ev=min_ev, market_filter=market_filter)[:limit]
        comb_odds = 1.0
        for item in picks:
            comb_odds *= float(item.get("od") or 1.0)
        markets_found = sorted({str(x.get("mk") or "") for x in picks})
        return jsonify({
            "status": "ok",
            "mode": "all_markets_global_value",
            "count": len(picks),
            "unique_markets_count": len(markets_found),
            "combined_odds": round(comb_odds, 2) if picks else 0.0,
            "selections": picks,
        }), 200"""

if old_handler in src:
    src = src.replace(old_handler, new_handler, 1)
elif "/api/value-slip" not in src:
    tree = ast.parse(src)
    init_node = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "init_tabs"), None)
    if init_node and init_node.body:
        lines = src.splitlines()
        idx = init_node.body[0].lineno - 1
        lines = lines[:idx] + new_handler.strip("\n").splitlines() + lines[idx:]
        src = "\n".join(lines) + "\n"

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("ALL_MARKETS_VALUE_ENGINE_OK")
