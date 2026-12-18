import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read()

new_hook = r'''#===GEM_PRO_UI_HOOK===
@app.after_request
def _gem_pro_ui_inject(resp):
    try:
        if "text/html" in (resp.content_type or "").lower() and resp.status_code == 200:
            body = resp.get_data(as_text=True)
            if 'id="gem-clean-v3"' not in body and "</body>" in body:
                c = (
                    '<style id="gem-clean-v3">'
                    'body{background:#0b0f19!important;color:#f8fafc!important;max-width:1440px!important;margin:0 auto!important;padding:12px 18px!important}'
                    '#gem-live-audit-bar{background:#111827!important;border:1px solid #1f2937!important;border-radius:10px!important;padding:8px 14px!important;margin:10px 0!important}'
                    '#gem-audit-drawer{display:none;max-height:320px!important;overflow-y:auto!important;margin-top:8px!important;border-top:1px solid #1f2937!important}'
                    '.slip,#bet-slip{position:sticky!important;top:14px!important;background:#111827!important;border:1px solid #1f2937!important;border-radius:12px!important;padding:14px!important}'
                    'table{font-size:13px!important;border-collapse:collapse!important;width:100%!important}'
                    'table td,table th{font-variant-numeric:tabular-nums!important;padding:7px 10px!important;border-bottom:1px solid #1f2937!important}'
                    '.gem-aud-add{background:#10b981;color:#022c22;border:none;border-radius:5px;padding:3px 9px;font-size:11px;font-weight:700;cursor:pointer}'
                    '.gem-aud-tgl{margin-left:10px;padding:3px 10px;background:#1e293b;color:#38bdf8;border:1px solid #334155;border-radius:6px;cursor:pointer;font-size:11px;font-weight:700}'
                    '</style>'
                )
                j = (
                    '<script id="gem-clean-v3-js">'
                    '(function(){'
                    'function tidy(){'
                    'var bar=document.getElementById("gem-live-audit-bar"),top=document.querySelector(".top");'
                    'if(bar&&top&&bar.previousElementSibling!==top)top.parentNode.insertBefore(bar,top.nextSibling);'
                    'var dr=document.getElementById("gem-audit-drawer"),cnt=document.getElementById("gem-audit-counts");'
                    'if(dr&&!document.getElementById("gem-aud-tgl")){'
                    'dr.style.display="none";'
                    'var btn=document.createElement("button");btn.id="gem-aud-tgl";btn.type="button";btn.className="gem-aud-tgl";btn.textContent="Expand Auditor (120)";'
                    'btn.onclick=function(){var o=dr.style.display==="block";dr.style.display=o?"none":"block";btn.textContent=o?"Expand Auditor (120)":"Hide Auditor";};'
                    '(cnt||bar).appendChild(btn);'
                    '}'
                    'document.querySelectorAll("td").forEach(function(td){'
                    'var h=td.innerHTML;'
                    'if(h.indexOf("Conf. Lg. Slate")!==-1){td.innerHTML=h.replace(/[^\x20-\x7E]+Conf\. Lg\. Slate/g,"[WARN] Conf. Lg.");}'
                    'if(h.indexOf("Belgium")!==-1&&h.indexOf("Saudi")!==-1){td.innerHTML=h.replace(/^.*?\[Saudi Arabia\]/,"[Saudi Arabia]");}'
                    'if(h.indexOf("Scottish Championship")!==-1){td.innerHTML=h.replace(/\[England\]\s*/,"[Scotland] ");}'
                    '});'
                    '}'
                    'document.addEventListener("DOMContentLoaded",tidy);'
                    'setInterval(tidy,2000);'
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
print("[OK] De-cluttered V3 UI hook applied & syntax-verified")