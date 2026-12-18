import ast
import pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8")

# Remove any existing _gem_api_* route blocks to rebuild cleanly without duplicate/stacked routes
lines = src.splitlines()
cleaned = []
skip_depth = 0
i = 0
target_funcs = {"_gem_api_value_slip", "_gem_api_model_audit", "_gem_api_settle_match"}

tree = ast.parse(src)
remove_ranges = []
for node in ast.walk(tree):
    if isinstance(node, ast.FunctionDef) and node.name in target_funcs:
        start_ln = min([node.lineno] + [d.lineno for d in node.decorator_list])
        end_ln = node.end_lineno
        remove_ranges.append((start_ln, end_ln))

remove_line_nums = set()
for s_ln, e_ln in remove_ranges:
    for ln in range(s_ln, e_ln + 1):
        remove_line_nums.add(ln)

kept_lines = [ln for idx, ln in enumerate(lines, start=1) if idx not in remove_line_nums]
clean_src = "\n".join(kept_lines) + "\n"

clean_routes = """
    @app.route("/api/value-slip", methods=["GET"])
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
        }), 200

    @app.route("/api/model-audit", methods=["GET"])
    def _gem_api_model_audit():
        return jsonify(_build_model_audit_payload()), 200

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
        settled_list = list(persisted.get("settled_audit") or globals().get("_GEM_SETTLED_AUDIT") or [])
        settled_list.append(entry)
        if "_GEM_SETTLED_AUDIT" in globals():
            globals()["_GEM_SETTLED_AUDIT"][:] = settled_list
        persisted["settled_audit"] = settled_list
        try:
            if "_save_persisted_slate" in globals():
                _save_persisted_slate(persisted)
        except Exception:
            pass

        return jsonify({"status": "ok", "settled": entry, "settled_sample_size": len(settled_list)}), 200
"""

tree2 = ast.parse(clean_src)
init_node = next((n for n in tree2.body if isinstance(n, ast.FunctionDef) and n.name == "init_tabs"), None)
if init_node and init_node.body:
    c_lines = clean_src.splitlines()
    idx = init_node.body[0].lineno - 1
    c_lines = c_lines[:idx] + clean_routes.strip("\n").splitlines() + c_lines[idx:]
    final_src = "\n".join(c_lines) + "\n"
else:
    final_src = clean_src

ast.parse(final_src)
p.write_text(final_src, encoding="utf-8")
print("ROUTES_CLEANED_AND_VERIFIED")
