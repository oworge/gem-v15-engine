import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

new_hook = r'''#===GEM_PRO_UI_HOOK===
@app.after_request
def _gem_pro_ui_inject(resp):
    try:
        if "text/html" in (resp.content_type or "").lower() and resp.status_code == 200:
            body = resp.get_data(as_text=True)
            if 'id="gem-declutter-v5"' not in body and "</body>" in body:
                c = (
                    '<style id="gem-declutter-v5">'
                    '#gem-audit-drawer{display:none!important;max-height:320px!important;overflow-y:auto!important}'
                    '#gem-audit-drawer.gem-open{display:block!important}'
                    '#gem-calendar-bar{display:none!important}'
                    '.gem-aud-tgl{margin-left:10px;padding:3px 10px;background:#1e293b;color:#38bdf8;border:1px solid #334155;border-radius:6px;cursor:pointer;font-size:11px;font-weight:700}'
                    'table td,table th{font-variant-numeric:tabular-nums!important}'
                    '</style>'
                )
                j = (
                    '<script id="gem-declutter-v5-js">'
                    '(function(){'
                    'function init(){'
                    'var dr=document.getElementById("gem-audit-drawer");'
                    'var bar=document.getElementById("gem-live-audit-bar");'
                    'var cnt=document.getElementById("gem-audit-counts");'
                    'if(dr&&bar&&!document.getElementById("gem-aud-tgl")){'
                    'dr.classList.remove("gem-open");'
                    'var b=document.createElement("button");'
                    'b.id="gem-aud-tgl";b.type="button";b.className="gem-aud-tgl";'
                    'b.textContent="Expand Auditor";'
                    'b.onclick=function(){'
                    'var open=dr.classList.toggle("gem-open");'
                    'b.textContent=open?"Hide Auditor":"Expand Auditor";'
                    '};'
                    '(cnt||bar).appendChild(b);'
                    '}'
                    'var cal=document.querySelector("input[type=date]");'
                    'if(cal&&cal.value==="2026-12-18"){'
                    'cal.value="2026-12-17";'
                    'cal.dispatchEvent(new Event("change",{bubbles:true}));'
                    '}'
                    'document.querySelectorAll("button").forEach(function(btn){'
                    'if(/^Today/i.test((btn.textContent||"").trim())&&/2026-12-17/.test(btn.textContent)){'
                    'setTimeout(function(){btn.click();},300);'
                    '}'
                    '});'
                    '}'
                    'document.addEventListener("DOMContentLoaded",init);'
                    '})();'
                    '</script>'
                )
                i = body.rfind("</body>")
                resp.set_data(body[:i] + c + j + body[i:])
    except Exception:
        pass
    return resp
#===GEM_PRO_UI_END==='''

pattern = r'#===GEM_PRO_UI_HOOK===[\s\S]*?#===GEM_PRO_UI_END==='
if re.search(pattern, s):
    s = re.sub(pattern, lambda m: new_hook, s, count=1)
else:
    s = s + "\n\n" + new_hook

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Declutter V5 hook applied & syntax-verified")