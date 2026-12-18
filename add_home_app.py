from pathlib import Path
import ast

p = Path("app.py")
src = p.read_text(encoding="utf-8")

if '"/"' not in src and "'/'" not in src:
    target = 'def health():'
    if target in src:
        home_fn = (
            '@app.route("/", methods=["GET"])\n'
            'def home():\n'
            '    return "<html><body><h1>GEM V15 Engine</h1><p><a href=\\"/api/value-slip\\">Value Slip</a> | <a href=\\"/api/model-audit\\">Model Audit</a> | <a href=\\"/api/slate\\">Slate</a></p></body></html>", 200\n\n\n'
        )
        src = src.replace(target, home_fn + target, 1)
        ast.parse(src)
        p.write_text(src, encoding="utf-8")
        print("HOME_ROUTE_ADDED_TO_APP_PY")
