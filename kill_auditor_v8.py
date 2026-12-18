import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

# Remove any prior UI hook cleanly
s = re.sub(r'#===GEM_PRO_UI_HOOK===[\s\S]*?#===GEM_PRO_UI_END===', '', s)

new_hook = r'''#===GEM_PRO_UI_HOOK===
@app.after_request
def _gem_pro_ui_inject(resp):
    try:
        from flask import request as _rq
        if "text/html" in (resp.content_type or "").lower() and resp.status_code == 200 and _rq.path not in ("/matches", "/likely", "/pro"):
            body = resp.get_data(as_text=True)
            if 'id="gem-kill-aud-v8"' not in body and "</body>" in body:
                css = (
                    '<style id="gem-kill-aud-v8">'
                    '#gem-main-header{position:sticky;top:0;z-index:99999;background:#0b0f19;border-bottom:1px solid #1f2937;padding:10px 16px;display:flex;gap:6px;align-items:center;flex-wrap:wrap;font-family:Inter,system-ui,Segoe UI,sans-serif}'
                    '#gem-main-header a{color:#94a3b8;text-decoration:none;font-size:13px;font-weight:600;padding:6px 12px;border-radius:8px}'
                    '#gem-main-header a:hover,#gem-main-header a.active{background:#1e293b;color:#f8fafc}'
                    '#gem-main-header a.active{color:#10b981}'
                    '</style>'
                )
                js = (
                    '<script id="gem-kill-aud-v8-js">'
                    '(function(){'
                    'function killAuditor(){'
                    'var all=document.querySelectorAll("div,section,header,nav");'
                    'for(var i=0;i<all.length;i++){'
                    'var el=all[i];'
                    'if(el.id==="gem-main-header")continue;'
                    'var t=(el.innerText||"").trim();'
                    'if((t.indexOf("picks audited")>-1 && t.indexOf("Filter Status")>-1) || (t.indexOf("GEM LIVE TAB AUDITOR")>-1) || (t.indexOf("Engine Audit Notes")>-1 && el.tagName==="DIV")){'
                    'if(t.length<4000){el.style.setProperty("display","none","important");}'
                    '}'
                    '}'
                    'var hdrs=document.querySelectorAll("#gem-main-header");'
                    'for(var j=1;j<hdrs.length;j++){hdrs[j].remove();}'
                    'if(!document.getElementById("gem-main-header")){'
                    'var h=document.createElement("header");'
                    'h.id="gem-main-header";'
                    'h.innerHTML='
                    '\x27<a href="/matches">Matches</a>\x27+'
                    '\x27<a href="/pro" class="active">Today&#39;s picks</a>\x27+'
                    '\x27<a href="/likely">Likely</a>\x27+'
                    '\x27<a href="/pro#ai">AI predictions</a>\x27+'
                    '\x27<a href="/pro#value">Value</a>\x27+'
                    '\x27<a href="/pro#arbs">Arbs</a>\x27+'
                    '\x27<a href="/pro#accas">Accumulator</a>\x27+'
                    '\x27<a href="/pro#bets">Bets</a>\x27;'
                    'document.body.insertBefore(h,document.body.firstChild);'
                    '}'
                    '}'
                    'killAuditor();'
                    'document.addEventListener("DOMContentLoaded",killAuditor);'
                    'setTimeout(killAuditor,250);'
                    'setTimeout(killAuditor,1000);'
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
print("[OK] Text-matching Auditor killer & single 8-tab header installed!")