import ast, pathlib

p = pathlib.Path("gem_tabs.py")
lines = p.read_text(encoding="utf-8").splitlines()

# Remove any top-level @app.route("/api/model-audit") decorator or orphan handler lines
filtered = []
skip = False
for ln in lines:
    st = ln.strip()
    if st in (
        '@app.route("/api/model-audit", methods=["GET"])',
        "@app.route('/api/model-audit', methods=['GET'])",
        "def _gem_api_model_audit():",
        "def api_model_audit():",
    ):
        skip = True
        continue
    if skip:
        if ln and not ln[0].isspace() and not st.startswith("@"):
            skip = False
        else:
            continue
    filtered.append(ln)

src = "\n".join(filtered) + "\n"

if "from gem_quant_predict import score_fixture_quant, compute_clv_pct, brier_score_binary" not in src:
    src = "from gem_quant_predict import score_fixture_quant, compute_clv_pct, brier_score_binary\n" + src

helper = """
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
"""
if "def _build_model_audit_payload():" not in src:
    src = src + helper

tree = ast.parse(src)
init_node = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "init_tabs"), None)
if init_node and init_node.body and "_gem_api_model_audit" not in src:
    first_stmt_line = init_node.body[0].lineno - 1
    out_lines = src.splitlines()
    route_lines = [
        "    @app.route('/api/model-audit', methods=['GET'])",
        "    def _gem_api_model_audit():",
        "        return jsonify(_build_model_audit_payload()), 200",
    ]
    out_lines = out_lines[:first_stmt_line] + route_lines + out_lines[first_stmt_line:]
    src = "\n".join(out_lines) + "\n"

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("CLEAN_AUDIT_FIX_OK")
