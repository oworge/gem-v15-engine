import ast
s = open("app.py", encoding="utf-8").read()
hook = """
#===GEM_PRO_UI_HOOK===
@app.after_request
def _gem_pro_ui_inject(resp):
    try:
        if "text/html" in (resp.content_type or "").lower() and resp.status_code == 200:
            body = resp.get_data(as_text=True)
            if 'id="gem-pro"' not in body and "</body>" in body:
                c = '<style id="gem-pro">.slip,#bet-slip{position:sticky!important;top:14px!important}#gem-calendar-bar{display:none!important}table td,table th{font-variant-numeric:tabular-nums!important}#gem-audit-drawer{max-height:360px!important;overflow-y:auto!important;display:none}</style>'
                j = '<script>document.addEventListener("DOMContentLoaded",function(){var b=document.getElementById("gem-live-audit-bar"),t=document.querySelector(".top");if(b&&t)t.parentNode.insertBefore(b,t.nextSibling);var d=document.getElementById("gem-audit-drawer"),c=document.getElementById("gem-audit-counts");if(d&&c){var x=document.createElement("button");x.textContent="Expand Auditor";x.style.cssText="margin-left:8px;padding:3px 10px;background:#1e293b;color:#38bdf8;border:1px solid #334155;border-radius:6px;cursor:pointer;font-size:11px;font-weight:700";x.onclick=function(){var o=d.style.display==="block";d.style.display=o?"none":"block";x.textContent=o?"Expand Auditor":"Hide Auditor"};c.parentNode.insertBefore(x,c.nextSibling)}});</script>'
                i = body.rfind("</body>")
                resp.set_data(body[:i] + c + j + body[i:])
    except Exception:
        pass
    return resp
#===GEM_PRO_UI_END===
"""
if "#===GEM_PRO_UI_HOOK===" not in s:
    if 'if __name__ == "__main__":' in s:
        s = s.replace('if __name__ == "__main__":', hook + '\nif __name__ == "__main__":', 1)
    else:
        s = s + "\n" + hook
ast.parse(s)
open("app.py", "w", encoding="utf-8").write(s)
print("[OK] Pro UI hook appended & syntax-verified")