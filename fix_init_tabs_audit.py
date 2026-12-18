import ast, pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8")

bad_marker = '@app.route("/api/model-audit", methods=["GET"])'
if bad_marker in src:
    idx = src.index(bad_marker)
    # Trim back to preceding blank line before @app.route("/api/model-audit")
    start = src.rfind("\n\n", 0, idx)
    end = src.find("\n\n", idx)
    if start != -1:
        src = src[:start] + (src[end:] if end != -1 else "")

helper_and_route = '''
from gem_quant_predict import score_fixture_quant, compute_clv_pct, brier_score_binary

def _build_model_audit_payload():
    fixtures = []
    try:
        if "_get_active_slate" in globals():
            _, fixtures = _get_active_slate()
    except Exception:
        fixtures = []
    scored = [score_fixture_quant(f) for f in (fixtures or []) if isinstance(f, dict)]
    n = len(scored)
    avg_sharp = round(sum(float(x.get("sharpness") or 0.0) for x in scored) / max(n, 1), 1)
    xg_cov = round(sum(1 for x in scored if x.get("has_independent_xg")) / max(n, 1) * 100.0, 1)
    pos_ev = [x for x in scored if float(x.get("ev") or 0.0) > 0.0]

    persisted = {}
    try:
        if "_load_persisted_slate" in globals():
            persisted = _load_persisted_slate() or {}
    except Exception:
        persisted = {}
    settled = list(persisted.get("settled_audit") or [])
    b_vals = [float(s["brier_score"]) for s in settled if isinstance(s, dict) and s.get("brier_score") is not None]
    c_vals = [float(s["clv_pct"]) for s in settled if isinstance(s, dict) and s.get("clv_pct") is not None]

    return {
        "status": "ok",
        "fixtures_evaluated": n,
        "positive_ev_count": len(pos_ev),
        "avg_sharpness": avg_sharp,
        "independent_xg_coverage_pct": xg_cov,
        "settled_sample_size": len(settled),
        "avg_brier_score": round(sum(b_vals) / len(b_vals), 4) if b_vals else None,
        "avg_clv_pct": round(sum(c_vals) / len(c_vals), 2) if c_vals else None,
    }
'''

if "_build_model_audit_payload" not in src:
    src = src + helper_and_route

init_sig = "def init_tabs("
if init_sig in src and "/api/model-audit" not in src:
    pos = src.index(init_sig)
    body_start = src.index(":\n", pos) + 2
    # Detect indentation of first line inside init_tabs
    rest = src[body_start:]
    first_line = rest.splitlines()[0] if rest.splitlines() else "    pass"
    indent = first_line[: len(first_line) - len(first_line.lstrip(" \t"))] or "    "
    bind_code = (
        f"{indent}@app.route('/api/model-audit', methods=['GET'])\n"
        f"{indent}def _gem_api_model_audit():\n"
        f"{indent}    return jsonify(_build_model_audit_payload()), 200\n"
    )
    src = src[:body_start] + bind_code + src[body_start:]

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("FIXED_INIT_TABS_AUDIT_OK")
