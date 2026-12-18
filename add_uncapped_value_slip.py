import ast
import pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8")

route_block = """
    @app.route("/api/value-slip", methods=["GET"])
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
        }), 200
"""

if "/api/value-slip" not in src:
    tree = ast.parse(src)
    init_node = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "init_tabs"), None)
    if init_node and init_node.body:
        lines = src.splitlines()
        idx = init_node.body[0].lineno - 1
        lines = lines[:idx] + route_block.strip("\n").splitlines() + lines[idx:]
        src = "\n".join(lines) + "\n"

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("UNCAPPED_VALUE_SLIP_ADDED")
