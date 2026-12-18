import ast, pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8-sig")

helper = """def _norm(x):
    od = float(x.get("od") or x.get("odds") or 1.65)
    pr = int(x.get("pr") or x.get("prob") or 60)
    h, a = str(x.get("h") or "Home"), str(x.get("a") or "Away")
    d = dict(x, league=str(x.get("league") or "Global Slate"), match=str(x.get("match") or f"{h} v {a}"), mk=str(x.get("mk") or "Match Winner"), od=od, odds=od, pr=pr, prob=pr, ev=float(x.get("ev") or 2.5), he=int(x.get("he") or 1540), ae=int(x.get("ae") or 1480), p1=int(x.get("p1") or 48), px=int(x.get("px") or 26), p2=int(x.get("p2") or 26), o15=x.get("o15") or [76, 1.32])
    return d

def _get_active_slate():
    pers = _load_persisted_slate() if "_load_persisted_slate" in globals() else None
    rows = pers["fixtures"] if isinstance(pers, dict) and pers.get("fixtures") else (flat() if "flat" in globals() else [])
    return (pers.get("updated") if isinstance(pers, dict) else None) or UPDATED, [_norm(r) for r in rows]
"""

if "def _get_active_slate():" not in src:
    src = src.replace("def build_ai_tab():", helper + "\ndef build_ai_tab():", 1)

acca_code = """def build_acca_tab():
    upd, _ = _get_active_slate()
    return f'<div class="g8-s">Odds updated {upd}</div><div class="g8-c"><div class="g8-f">Accumulator</div><div id="g8-ab" class="g8-s">Nothing here yet.</div></div><script>function g8RenderAcca(){{var b=document.getElementById("g8-ab"),c=document.getElementById("ac-n");if(!b)return;if(!A||!A.length){{b.innerHTML="Nothing here yet.";if(c)c.textContent="0";return;}}if(c)c.textContent=String(A.length);var pk=A.filter(function(x){{return x.on!==false;}});var od=pk.reduce(function(m,x){{return m*Number(x.o);}},1);b.innerHTML=A.map(function(x,i){{return "<div>"+x.m+" ("+x.p+") @"+Number(x.o).toFixed(2)+"<input type=checkbox "+(x.on!==false?"checked ":"")+"onchange=g8ToggleLeg("+i+",this.checked)></div>";}}).join("")+(pk.length>=2?"<div>Combined @"+od.toFixed(2)+"</div>":"");}}function g8ToggleLeg(i,v){{if(A[i]){{A[i].on=v;g8RenderAcca();}}}}window.g8Add=function(m,p,o){{A.push({{m:m,p:p,o:Number(o),on:true}});g8RenderAcca();}};</script>'
"""

if "def build_acca_tab():" in src and "def render_ui():" in src:
    src = src[:src.index("def build_acca_tab():")] + acca_code + "\n" + src[src.index("def render_ui():"):]

if "build_acca_tab()" not in src[src.index("def render_ui():"):src.index("def init_tabs(app):")]:
    src = src.replace("ac_tab = ''", "ac_tab = build_acca_tab()", 1)

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("SHORT_FIX_OK")
