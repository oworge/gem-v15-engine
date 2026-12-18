import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

new_hook = r'''#===GEM_PRO_UI_HOOK===
@app.after_request
def _gem_pro_ui_inject(resp):
    try:
        if "text/html" in (resp.content_type or "").lower() and resp.status_code == 200:
            body = resp.get_data(as_text=True)
            if 'id="gem-safe-v4"' not in body and "</body>" in body:
                c = (
                    '<style id="gem-safe-v4">'
                    '#gem-audit-drawer{display:none;max-height:340px;overflow-y:auto}'
                    'table td,table th{font-variant-numeric:tabular-nums}'
                    '.gem-aud-tgl{margin-left:10px;padding:3px 10px;background:#1e293b;color:#38bdf8;border:1px solid #334155;border-radius:6px;cursor:pointer;font-size:11px;font-weight:700}'
                    '</style>'
                )
                j = (
                    '<script id="gem-safe-v4-js">'
                    '(function(){'
                    'function run(){'
                    'var dr=document.getElementById("gem-audit-drawer");'
                    'var bar=document.getElementById("gem-live-audit-bar");'
                    'var cnt=document.getElementById("gem-audit-counts");'
                    'if(dr&&bar&&!document.getElementById("gem-aud-tgl")){'
                    'var b=document.createElement("button");'
                    'b.id="gem-aud-tgl";b.type="button";b.className="gem-aud-tgl";'
                    'b.textContent="Expand Auditor";'
                    'b.onclick=function(){'
                    'var open=dr.style.display==="block";'
                    'dr.style.display=open?"none":"block";'
                    'b.textContent=open?"Expand Auditor":"Hide Auditor";'
                    '};'
                    '(cnt||bar).appendChild(b);'
                    '}'
                    'document.querySelectorAll("td").forEach(function(td){'
                    'var t=td.textContent;'
                    'if(t.indexOf("Belgium")!==-1&&t.indexOf("Saudi")!==-1){'
                    'td.textContent=t.replace(/^.*?\\[Saudi Arabia\\]/,"[Saudi Arabia]");'
                    '}'
                    'if(t.indexOf("Scottish Championship")!==-1&&t.indexOf("[England]")!==-1){'
                    'td.textContent=t.replace("[England]","[Scotland]");'
                    '}'
                    '});'
                    '}'
                    'document.addEventListener("DOMContentLoaded",run);'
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
print("[OK] Safe V4 UI hook applied & syntax-verified")
