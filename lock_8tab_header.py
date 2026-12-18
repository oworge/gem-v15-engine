import ast, re, os

HEADER_LINKS = (
    '<a href="/matches">Matches</a>'
    '<a href="/pro">Today&#39;s picks</a>'
    '<a href="/likely">Likely</a>'
    '<a href="/pro#ai">AI predictions</a>'
    '<a href="/pro#value">Value</a>'
    '<a href="/pro#arbs">Arbs</a>'
    '<a href="/pro#accas">Accumulator</a>'
    '<a href="/pro#bets">Bets</a>'
)

# 1. Update app.py (/pro nav + unified after_request header for legacy pages)
with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

# Replace any <div class="nav">...</div> in /pro route with the exact 8 tabs
s = re.sub(
    r'<div class="nav">[\s\S]*?<span class="stamp">',
    '<div class="nav">' + HEADER_LINKS + '<span class="stamp">',
    s
)

# Replace _gem_pro_ui_inject so legacy pages (like /) get the EXACT same 8-tab sticky header, once, at the very top
s = re.sub(r'#===GEM_PRO_UI_HOOK===[\s\S]*?#===GEM_PRO_UI_END===', '', s)

new_hook = r'''#===GEM_PRO_UI_HOOK===
@app.after_request
def _gem_pro_ui_inject(resp):
    try:
        from flask import request as _rq
        if "text/html" in (resp.content_type or "").lower() and resp.status_code == 200 and _rq.path not in ("/matches", "/likely", "/pro"):
            body = resp.get_data(as_text=True)
            if 'id="gem-8tab-header"' not in body and "</body>" in body:
                css = (
                    '<style id="gem-8tab-css">'
                    '#gem-live-audit-bar,#gem-audit-drawer,#gem-audit-counts,#gem-calendar-bar{display:none!important}'
                    '#gem-8tab-header{position:sticky;top:0;z-index:99999;background:#0b0f19;border-bottom:1px solid #1f2937;padding:10px 16px;display:flex;gap:6px;align-items:center;flex-wrap:wrap;font-family:Inter,system-ui,Segoe UI,sans-serif}'
                    '#gem-8tab-header a{color:#94a3b8;text-decoration:none;font-size:13px;font-weight:600;padding:6px 12px;border-radius:8px;transition:all .15s}'
                    '#gem-8tab-header a:hover,#gem-8tab-header a.active{background:#1e293b;color:#f8fafc}'
                    '#gem-8tab-header a.active{color:#10b981}'
                    '</style>'
                )
                js = (
                    '<script id="gem-8tab-js">'
                    '(function(){'
                    'function mount(){'
                    'if(document.getElementById("gem-8tab-header"))return;'
                    'var h=document.createElement("header");'
                    'h.id="gem-8tab-header";'
                    'h.innerHTML=\'' + HEADER_LINKS.replace("'", "\\'") + '\';'
                    'document.body.insertBefore(h,document.body.firstChild);'
                    '}'
                    'if(document.readyState==="loading"){document.addEventListener("DOMContentLoaded",mount);}else{mount();}'
                    '})();'
                    '</script>'
                )
                i = body.rfind("</body>")
                resp.set_data(body[:i] + css + js + body[i:])
    except Exception:
        pass
    return resp
#===GEM_PRO_UI_END==='''

if 'if __name__ == "__main__":' in s:
    s = s.replace('if __name__ == "__main__":', new_hook + '\n\nif __name__ == "__main__":', 1)
else:
    s = s + "\n\n" + new_hook

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] app.py updated with unified 8-tab header")

# 2. Confirm templates/matches.html & templates/likely.html also use the exact same 8 links
for tpl, active_href in [("templates/matches.html", "/matches"), ("templates/likely.html", "/likely")]:
    if os.path.exists(tpl):
        with open(tpl, "r", encoding="utf-8") as f:
            t = f.read()
        nav_html = HEADER_LINKS.replace(f'href="{active_href}"', f'href="{active_href}" class="active"')
        t = re.sub(r'<div class="nav">[\s\S]*?<span class="stamp">', '<div class="nav">' + nav_html + '<span class="stamp">', t)
        with open(tpl, "w", encoding="utf-8") as f:
            f.write(t)
        print(f"[OK] {tpl} header synced")