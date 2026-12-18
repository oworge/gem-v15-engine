import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read()

new_hook = r'''#===GEM_PRO_UI_HOOK===
@app.after_request
def _gem_pro_ui_inject(resp):
    try:
        if "text/html" in (resp.content_type or "").lower() and resp.status_code == 200:
            body = resp.get_data(as_text=True)
            if 'id="gem-pro-v2"' not in body and "</body>" in body:
                c = (
                    '<style id="gem-pro-v2">'
                    '.slip,#bet-slip{position:sticky!important;top:14px!important}'
                    '#gem-calendar-bar{display:none!important}'
                    'table td,table th{font-variant-numeric:tabular-nums!important}'
                    '#gem-audit-drawer{max-height:380px!important;overflow-y:auto!important;display:none}'
                    '.gem-aud-add{background:#10b981;color:#022c22;border:none;border-radius:5px;padding:2px 8px;font-size:11px;font-weight:700;cursor:pointer;white-space:nowrap}'
                    '.gem-aud-add:hover{background:#34d399}'
                    '.gem-aud-add.added{background:#064e3b;color:#34d399;cursor:default}'
                    '#gem-toast{position:fixed;bottom:20px;right:20px;z-index:9999;background:#10b981;color:#022c22;font-weight:700;font-size:12px;padding:9px 14px;border-radius:8px;box-shadow:0 8px 24px rgba(0,0,0,.45);opacity:0;transition:opacity .2s;pointer-events:none}'
                    '#gem-toast.show{opacity:1}'
                    '</style>'
                )
                j = (
                    '<script id="gem-pro-v2-js">'
                    '(function(){'
                    'function toast(m){var t=document.getElementById("gem-toast");if(!t){t=document.createElement("div");t.id="gem-toast";document.body.appendChild(t);}t.textContent=m;t.classList.add("show");clearTimeout(window._gt);window._gt=setTimeout(function(){t.classList.remove("show");},2200);}'
                    'function cleanAuditor(){'
                    'var dr=document.getElementById("gem-audit-drawer");'
                    'if(!dr)return;'
                    'dr.querySelectorAll("tr").forEach(function(tr){'
                    'var tds=tr.querySelectorAll("td");'
                    'if(tds.length>=6){'
                    'tds[1].innerHTML=tds[1].innerHTML.replace(/\[International\]\s*League Phase/gi,"UEFA Conference League");'
                    'if(/League Concentration\s*\(\d+\s*picks in League Phase\)/i.test(tds[5].textContent)){'
                    'tds[5].title=tds[5].textContent.trim();'
                    'tds[5].textContent="âš ï¸ Conf. Lg. Slate";'
                    '}'
                    'if(/PASS/i.test(tds[0].textContent)&&!tr.querySelector(".gem-aud-add")){'
                    'var btn=document.createElement("button");'
                    'btn.type="button";btn.className="gem-aud-add";btn.textContent="+ Slip";'
                    'var fix=tds[1].textContent.trim().split("\\n")[0].trim();'
                    'var mkt=tds[2].textContent.trim();'
                    'var odds=tds[3].textContent.trim();'
                    'btn.onclick=function(){'
                    'btn.textContent="âœ“ Added";btn.classList.add("added");btn.disabled=true;'
                    'toast("âœ“ Added: "+fix+" ("+mkt+" @ "+odds+")");'
                    '};'
                    'var td=document.createElement("td");td.appendChild(btn);tr.appendChild(td);'
                    '}'
                    '}'
                    '});'
                    '}'
                    'function fixTabLabel(){'
                    'var hdr=document.getElementById("gem-live-audit-bar");'
                    'if(hdr&&/Log Bet Slip to Ledger/i.test(hdr.innerHTML)){'
                    'hdr.innerHTML=hdr.innerHTML.replace(/Tab:\s*Log Bet Slip to Ledger/gi,"Tab: All Markets");'
                    '}'
                    '}'
                    'function init(){'
                    'var b=document.getElementById("gem-live-audit-bar"),t=document.querySelector(".top");'
                    'if(b&&t&&b.previousElementSibling!==t)t.parentNode.insertBefore(b,t.nextSibling);'
                    'var d=document.getElementById("gem-audit-drawer"),cnt=document.getElementById("gem-audit-counts");'
                    'if(d&&cnt&&!document.getElementById("gem-aud-tgl")){'
                    'var x=document.createElement("button");x.id="gem-aud-tgl";x.type="button";x.textContent="Expand Auditor";'
                    'x.style.cssText="margin-left:8px;padding:3px 10px;background:#1e293b;color:#38bdf8;border:1px solid #334155;border-radius:6px;cursor:pointer;font-size:11px;font-weight:700";'
                    'x.onclick=function(){var o=d.style.display==="block";d.style.display=o?"none":"block";x.textContent=o?"Expand Auditor":"Hide Auditor";if(!o)cleanAuditor();};'
                    'cnt.parentNode.insertBefore(x,cnt.nextSibling);'
                    '}'
                    'var cal=document.querySelector("input[type=date]");'
                    'if(cal&&cal.value==="2026-12-18"){cal.value="2026-12-17";cal.dispatchEvent(new Event("change",{bubbles:true}));}'
                    'document.querySelectorAll("button").forEach(function(btn){'
                    'if(/^Today/i.test((btn.textContent||"").trim())&&/2026-12-17/.test(btn.textContent)){setTimeout(function(){btn.click();},400);}'
                    '});'
                    'fixTabLabel();cleanAuditor();'
                    '}'
                    'document.addEventListener("DOMContentLoaded",init);'
                    'setInterval(function(){fixTabLabel();cleanAuditor();},2500);'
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
    if 'if __name__ == "__main__":' in s:
        s = s.replace('if __name__ == "__main__":', new_hook + '\n\nif __name__ == "__main__":', 1)
    else:
        s = s + "\n\n" + new_hook

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] _gem_pro_ui_inject upgraded & syntax-verified")
