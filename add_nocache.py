import pathlib

app_py = pathlib.Path("app.py")
txt = app_py.read_text(encoding="utf-8")

after_req = '''
@app.after_request
def _no_cache_dashboard(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    return response
'''

if "_no_cache_dashboard" not in txt:
    txt = txt.rstrip() + "\n" + after_req
    app_py.write_text(txt, encoding="utf-8")
    print("Added no-cache headers to app.py")