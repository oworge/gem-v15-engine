import ast, pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8-sig")

fn = """def build_value_tab():
    import json, pathlib
    jf = pathlib.Path(__file__).resolve().parent / "val_data.json"
    rows = json.loads(jf.read_text(encoding="utf-8-sig")) if jf.exists() else []
    hdr = (
        '<div class="g8-s" style="margin-bottom:8px">Odds updated Mon 7 Dec, 12:00</div>'
        '<div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px">'
        '<button class="g8-bt on" onclick="g8ValF(3,0,this)">EV ≥ 3%</button>'
        '<button class="g8-bt" onclick="g8ValF(5,0,this)">EV ≥ 5%</button>'
        '<button class="g8-bt" onclick="g8ValF(10,0,this)">EV ≥ 10%</button>'
        '<button class="g8-bt" onclick="g8ValF(0,0,this)">Confidence above 0%</button>'
        '<button class="g8-bt" onclick="g8ValF(0,100,this)">Confidence below no limit</button>'
        '</div>'
    )
    cards = []
    for r in rows:
        ls = '<div style="margin:6px 0;padding:7px 10px;border-radius:8px;background:rgba(245,158,11,.1);border:1px solid rgba(245,158,11,.35);font-size:12px;color:#fbbf24"><strong>Long shot: not recommended</strong> · Wins less than 1 time in 3: expect long losing runs. Only for small stakes you can afford to lose.</div>' if r["ls"] else ""
        bks = "".join(f'<div class="g8-r"><span>{b}</span><span><strong class="g8-g">{o}</strong> · <span class="g8-s">{e}</span></span></div>' for b, o, e in r["books"])
        cards.append(
            f'<div class="g8-c g8-vlc" data-ev="{r["ev"]}" data-cf="{r["conf"]}">'
            f'<div class="g8-t"><div class="g8-f">{r["match"]}</div><span class="g8-b">EV +{r["ev"]:.1f}%</span></div>'
            f'<div class="g8-s">{r["meta"]}</div>'
            f'<div class="g8-bx"><span><strong>{r["pick"]}</strong></span><span class="g8-s">{r["line"]}</span></div>'
            f'{ls}<div class="g8-s" style="margin-top:6px"><strong>{r["where"]}</strong></div>'
            f'<div style="margin:4px 0">{bks}</div>'
            f'<div class="g8-t" style="margin-top:8px"><span class="g8-s">{r["kelly"]}</span>'
            f'<div style="display:flex;gap:6px"><button class="g8-bt" onclick="g8Track(\\'{r["match"]}\\',\\'{r["pick"]}\\',{r["odd"]})">Track bet</button>'
            f'<button class="g8-bt" onclick="g8Add(\\'{r["match"]}\\',\\'{r["pick"]}\\',{r["odd"]})">Add to acca</button></div></div></div>'
        )
    js = '<script>function g8ValF(me,mc,el){document.querySelectorAll("#p-value .g8-bt").forEach(b=>b.classList.remove("on"));if(el)el.classList.add("on");document.querySelectorAll("#p-value .g8-vlc").forEach(c=>{let ev=Number(c.dataset.ev||0),cf=Number(c.dataset.cf||0);c.style.display=(ev>=me&&cf>=mc)?"block":"none";});}function g8Track(m,p,o){let bt=document.getElementById("p-bets");if(bt){let d=document.createElement("div");d.className="g8-c";d.innerHTML="<div class=\\"g8-f\\">Tracked: "+m+"</div><div class=\\"g8-s\\">"+p+" @ "+Number(o).toFixed(2)+"</div>";bt.prepend(d);}g8G("bets",document.querySelectorAll("#g8-root .g8-tb")[7]);}</script>'
    return hdr + "".join(cards) + js

"""

if "def build_value_tab():" in src:
    s = src.index("def build_value_tab():")
    e = src.index("def build_ai_tab():") if "def build_ai_tab():" in src else src.index("def render_ui():")
    src = src[:s] + fn + src[e:]
else:
    src = src.replace("def render_ui():", fn + "def render_ui():", 1)

for line in src.splitlines():
    if "v_tab =" in line and "build_value_tab()" not in line:
        src = src.replace(line, "    v_tab = build_value_tab()")
        break

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("VALUE_TAB_WIRED_OK")
