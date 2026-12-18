import ast, pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8-sig")

new_acca = """def build_acca_tab():
    q = chr(39)
    dq = chr(34)
    hdr = (
        "<div class=" + dq + "g8-s" + dq + " style=" + dq + "margin-bottom:8px" + dq + ">Odds updated Mon 7 Dec, 12:00</div>"
        "<div class=" + dq + "g8-c" + dq + ">"
        "<div class=" + dq + "g8-f" + dq + ">Accumulator</div>"
        "<div id=" + dq + "g8-ab" + dq + " class=" + dq + "g8-s" + dq + " style=" + dq + "margin-top:6px" + dq + ">"
        "Nothing here yet. Tap " + dq + "Add to acca" + dq + " next to a match, on any page. Then come back and tick two or more to make an accumulator."
        "</div></div>"
    )
    js = (
        "<script>"
        "function g8RenderAcca(){"
        "var b=document.getElementById(" + q + "g8-ab" + q + ");"
        "var c=document.getElementById(" + q + "ac-n" + q + ");"
        "if(!b)return;"
        "if(!A||!A.length){b.innerHTML=" + q + "Nothing here yet. Tap Add to acca next to a match, on any page. Then come back and tick two or more to make an accumulator." + q + ";if(c)c.textContent=" + q + "0" + q + ";return;}"
        "if(c)c.textContent=String(A.length);"
        "var rows=A.map(function(x,i){var chk=x.on!==false?" + q + " checked" + q + ":" + q + q + ";return " + q + "<div class=g8-r>" + q + "+x.m+" + q + " (" + q + "+x.p+" + q + ") @ " + q + "+Number(x.o).toFixed(2)+" + q + "<input type=checkbox" + q + "+chk+" + q + " onchange=g8ToggleLeg(" + q + "+i+" + q + ",this.checked)></div>" + q + ";}).join(" + q + q + ");"
        "var pk=A.filter(function(x){return x.on!==false;});"
        "var od=pk.reduce(function(a,x){return a*Number(x.o);},1);"
        "var sm=pk.length>=2?" + q + "<div class=g8-bx>Combined (" + q + "+pk.length+" + q + " ticked): @" + q + "+od.toFixed(2)+" + q + "</div>" + q + ":" + q + "<div class=g8-s>Tick two or more to make an accumulator.</div>" + q + ";"
        "b.innerHTML=rows+sm;"
        "}"
        "function g8ToggleLeg(i,v){if(A[i]){A[i].on=v;g8RenderAcca();}}"
        "window.g8Add=function(m,p,o){A.push({m:m,p:p,o:Number(o),on:true});g8RenderAcca();};"
        "</script>"
    )
    return hdr + js
"""

if "def build_acca_tab():" in src:
    s = src.index("def build_acca_tab():")
    e = src.index("def render_ui():")
    src = src[:s] + new_acca + "\n" + src[e:]
else:
    src = src.replace("def render_ui():", new_acca + "\ndef render_ui():", 1)

lines = [
    "    ac_tab = build_acca_tab()" if ("ac_tab =" in line and "build_acca_tab()" not in line) else line
    for line in src.splitlines()
]
fixed = "\n".join(lines) + "\n"

ast.parse(fixed)
p.write_text(fixed, encoding="utf-8")
print("ACCA_TAB_APPLIED_OK")
