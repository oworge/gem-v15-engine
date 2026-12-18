import ast, pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8-sig")

acca_fn = '''def build_acca_tab():
    hdr = (
        '<div class="g8-s" style="margin-bottom:8px">Odds updated Mon 7 Dec, 12:00</div>'
        '<div class="g8-c">'
        '<div class="g8-f">Accumulator</div>'
        '<div id="g8-ab" class="g8-s" style="margin-top:6px">Nothing here yet. Tap "Add to acca" next to a match, on any page. Then come back and tick two or more to make an accumulator.</div>'
        '</div>'
    )
    js_ac = (
        '<script>'
        'function g8RenderAcca(){'
        'var box=document.getElementById("g8-ab");var cnt=document.getElementById("ac-n");'
        'if(!box)return;'
        'if(!A||!A.length){box.innerHTML=\'Nothing here yet. Tap "Add to acca" next to a match, on any page. Then come back and tick two or more to make an accumulator.\';if(cnt)cnt.textContent="0";return;}'
        'if(cnt)cnt.textContent=String(A.length);'
        'var rows=A.map(function(x,i){var chk=x.on!==false?"checked":"";return \'<div class="g8-r" style="padding:6px 0;border-bottom:1px solid #14332e"><label style="display:flex;gap:8px;align-items:center;cursor:pointer"><input type="checkbox" \'+chk+\' onchange="g8ToggleLeg(\'+i+\',this.checked)"><span><strong>\'+x.m+\'</strong><div class="g8-s">\'+x.p+\'</div></span></label><strong class="g8-g">\'+Number(x.o).toFixed(2)+\'</strong></div>\';}).join("");'
        'var picked=A.filter(function(x){return x.on!==false;});'
        'var comb=picked.reduce(function(acc,x){return acc*Number(x.o);},1);'
        'var sum=picked.length>=2?\'<div class="g8-bx" style="margin-top:8px"><span>Accumulator (\'+picked.length+\' ticked)</span><strong class="g8-g">@ \'+comb.toFixed(2)+\'</strong></div>\':\'<div class="g8-s" style="margin-top:8px">Tick two or more selections to build an accumulator.</div>\';'
        'box.innerHTML=rows+sum;'
        '}'
        'function g8ToggleLeg(i,val){if(A[i]){A[i].on=val;g8RenderAcca();}}'
        'window.g8Add=function(m,p,o){A.push({m:m,p:p,o:Number(o),on:true});g8RenderAcca();};'
        'document.addEventListener("DOMContentLoaded",function(){if(A.length===0)g8RenderAcca();});'
        '</script>'
    )
    return hdr + js_ac
'''

if "def build_acca_tab():" in src:
    s = src.index("def build_acca_tab():")
    e = src.index("def render_ui():")
    src = src[:s] + acca_fn + "\n" + src[e:]
else:
    src = src.replace("def render_ui():", acca_fn + "\ndef render_ui():", 1)

for line in src.splitlines():
    if "ac_tab =" in line and "build_acca_tab()" not in line:
        src = src.replace(line, "    ac_tab = build_acca_tab()")
        break

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("ACCA_TAB_UPDATED_OK")
