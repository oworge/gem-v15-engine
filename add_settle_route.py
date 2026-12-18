import ast
import pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8")

settle_route = """
    @app.route("/api/settle-match", methods=["POST"])
    def _gem_api_settle_match():
        data = request.get_json(silent=True) or {}
        fixture_id = str(data.get("fixture_id") or "").strip()
        if not fixture_id:
            return jsonify({"status": "error", "error": "fixture_id is required"}), 400
        outcome = float(data.get("outcome", 0))
        closing_odds = data.get("closing_odds")

        _, fixtures = _get_active_slate()
        match_row = next(
            (f for f in (fixtures or []) if str(f.get("id") or "").strip() == fixture_id),
            None,
        )
        prob_dec = float((match_row or {}).get("pr") or 75.0) / 100.0
        open_odds = float((match_row or {}).get("od") or 1.30)
        brier = round((prob_dec - outcome) ** 2, 4)

        clv_pct = None
        if closing_odds is not None:
            try:
                c_od = float(closing_odds)
                if c_od > 1.0:
                    clv_pct = round(((open_odds / c_od) - 1.0) * 100.0, 2)
            except (TypeError, ValueError):
                clv_pct = None

        entry = {
            "fixture_id": fixture_id,
            "match": (match_row or {}).get("match", fixture_id),
            "outcome": outcome,
            "prob_dec": prob_dec,
            "open_odds": open_odds,
            "closing_odds": closing_odds,
            "brier_score": brier,
            "clv_pct": clv_pct,
        }

        persisted = {}
        try:
            if "_load_persisted_slate" in globals():
                persisted = _load_persisted_slate() or {}
        except Exception:
            persisted = {}
        settled_list = list(persisted.get("settled_audit") or [])
        settled_list.append(entry)
        persisted["settled_audit"] = settled_list
        try:
            if "_save_persisted_slate" in globals():
                _save_persisted_slate(persisted)
        except Exception:
            pass

        return jsonify({"status": "ok", "settled": entry, "settled_sample_size": len(settled_list)}), 200
"""

if "/api/settle-match" not in src:
    tree = ast.parse(src)
    init_node = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "init_tabs"), None)
    if init_node and init_node.body:
        lines = src.splitlines()
        idx = init_node.body[0].lineno - 1
        lines = lines[:idx] + settle_route.strip("\n").splitlines() + lines[idx:]
        src = "\n".join(lines) + "\n"

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("SETTLE_MATCH_ROUTE_READY")
