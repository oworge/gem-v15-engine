import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

# Remove any prior /pro UI hook so we don't duplicate
s = re.sub(r'#===GEM_PRO_UI_HOOK===[\s\S]*?#===GEM_PRO_UI_END===', '', s)

new_hook = r'''#===GEM_PRO_UI_HOOK===
@app.after_request
def _gem_pro_ui_inject(resp):
    try:
        if "text/html" in (resp.content_type or "").lower() and resp.status_code == 200:
            body = resp.get_data(as_text=True)
            if 'id="gem-nav-v6"' not in body and "</body>" in body:
                c = (
                    '<style id="gem-nav-v6">'
                    '#gem-live-audit-bar{background:#0f172a!important;border:1px solid #1e293b!important;border-radius:12px!important;padding:10px 14px!important;margin:10px 0!important;display:flex!important;align-items:center!important;gap:6px!important;flex-wrap:wrap!important}'
                    '#gem-audit-counts,#gem-audit-drawer{display:none!important}'
                    '.gem-ref-nav{display:flex;gap:6px;flex-wrap:wrap;align-items:center;width:100%}'
                    '.gem-ref-tab{background:transparent;color:#94a3b8;border:1px solid transparent;border-radius:8px;padding:7px 13px;font-size:13px;font-weight:600;cursor:pointer;text-decoration:none;transition:all .15s}'
                    '.gem-ref-tab:hover,.gem-ref-tab.active{background:#1e293b;color:#f8fafc;border-color:#334155}'
                    '.gem-ref-tab.active{color:#10b981}'
                    '</style>'
                )
                j = (
                    '<script id="gem-nav-v6-js">'
                    '(function(){'
                    'function swapNav(){'
                    'var bar=document.getElementById("gem-live-audit-bar");'
                    'if(!bar||bar.dataset.gemRef==="1")return;'
                    'bar.dataset.gemRef="1";'
                    'var tabs=['
                    '["Matches","/pro#matches"],'
                    '["Today\x27s picks","/pro"],'
                    '["Likely","/pro#likely"],'
                    '["AI predictions","/pro#ai"],'
                    '["Value","/pro#value"],'
                    '["Arbs","/pro#arbs"],'
                    '["Accumulator","/pro#accas"],'
                    '["Bets","/pro#bets"]'
                    '];'
                    'var html=\x27<div class="gem-ref-nav">\x27;'
                    'for(var i=0;i<tabs.length;i++){'
                    'var cls=i===1?"gem-ref-tab active":"gem-ref-tab";'
                    'html+=\x27<a class="\x27+cls+\x27" href="\x27+tabs[i][1]+\x27">\x27+tabs[i][0]+\x27</a>\x27;'
                    '}'
                    'html+=\x27</div>\x27;'
                    'bar.innerHTML=html;'
                    '}'
                    'document.addEventListener("DOMContentLoaded",swapNav);'
                    'setTimeout(swapNav,400);'
                    '})();'
                    '</script>'
                )
                i = body.rfind("</body>")
                resp.set_data(body[:i] + c + j + body[i:])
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
print("[OK] Auditor bar replaced with 8-tab reference nav & syntax-verified!")