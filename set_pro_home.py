import ast
s = open("app.py", "r", encoding="utf-8").read().lstrip("\ufeff")

# Redirect root "/" straight to "/pro" while keeping the old board at "/classic"
if "def _gem_root_redirect():" not in s:
    redir = '''
@app.route("/pro-home")
def _gem_root_redirect():
    from flask import redirect
    return redirect("/pro")
'''
    # Safely replace @app.route("/") only on the first match
    s = s.replace('@app.route("/")', '@app.route("/classic")\ndef _gem_old_root_unused(): pass\n\n@app.route("/")\ndef _gem_redirect_home():\n    from flask import redirect\n    return redirect("/pro")\n\n@app.route("/classic-board")', 1)

ast.parse(s)
open("app.py", "w", encoding="utf-8").write(s)
print("[OK] Root '/' now redirects straight to '/pro'")