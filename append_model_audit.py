import ast, pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8")

addition = """

from gem_quant_predict import score_fixture_quant, compute_clv_pct, brier_score_binary

@app.route("/api/model-audit", methods=["GET"])
def api_model_audit():
    _, fixtures = _get_active_slate()
    scored = [score_fixture_quant(f) for f in (fixtures or [])]
    n = len(scored)
    avg_sharp = round(sum(float(x.get("sharpness") or 0.0) for x in scored) / max(n, 1), 1)
    xg_cov = round(sum(1 for x in scored if x.get("has_independent_xg")) / max(n, 1) * 100.0, 1)
    pos_ev = [x for x in scored if float(x.get("ev") or 0.0) > 0.0]

    persisted = _load_persisted_slate() or {}
    settled = list(persisted.get("settled_audit") or [])
    b_vals = [float(s["brier_score"]) for s in settled if s.get("brier_score") is not None]
    c_vals = [float(s["clv_pct"]) for s in settled if s.get("clv_pct") is not None]

    return jsonify({
        "status": "ok",
        "fixtures_evaluated": n,
        "positive_ev_count": len(pos_ev),
        "avg_sharpness": avg_sharp,
        "independent_xg_coverage_pct": xg_cov,
        "settled_sample_size": len(settled),
        "avg_brier_score": round(sum(b_vals) / len(b_vals), 4) if b_vals else None,
        "avg_clv_pct": round(sum(c_vals) / len(c_vals), 2) if c_vals else None,
    }), 200
"""

if "/api/model-audit" not in src:
    new_src = src + addition
    ast.parse(new_src)
    p.write_text(new_src, encoding="utf-8")
    print("APPENDED_MODEL_AUDIT_OK")
else:
    print("ALREADY_PRESENT")
