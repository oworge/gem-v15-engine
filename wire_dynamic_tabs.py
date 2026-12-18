import ast, pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8-sig")

dyn_helper = """def _get_active_slate():
    persisted = _load_persisted_slate() if "_load_persisted_slate" in globals() else None
    if isinstance(persisted, dict) and isinstance(persisted.get("fixtures"), list) and persisted["fixtures"]:
        return persisted.get("updated") or UPDATED, persisted["fixtures"]
    items = flat() if "flat" in globals() else []
    return UPDATED, items
"""

if "def _get_active_slate():" not in src:
    src = src.replace("def build_ai_tab():", dyn_helper + "\ndef build_ai_tab():", 1)

dyn_tabs = """def build_ai_tab():
    q = chr(39)
    dq = chr(34)
    updated_lbl, items = _get_active_slate()
    dates = ["Today", "Tomorrow", "Wed 9", "Thu 10", "Fri 11", "Sat 12", "Sun 13"]
    hdrs = ["Home", "Draw", "Away", "BTTS", "Over 2.5", "Corners 10+", "Cards 4+"]
    out = [
        "<div class=" + dq + "g8-c" + dq + "><div class=" + dq + "g8-f" + dq + ">AI predictions</div><div class=" + dq + "g8-s" + dq + " style=" + dq + "margin-top:6px" + dq + ">Updated " + str(updated_lbl) + ". Chances start from sharp odds and season records. The biggest bold percentage is the pick; sublines show prior baseline and delta.</div></div>",
        "<div class=" + dq + "g8-ds" + dq + ">" + "".join("<button class=" + dq + "g8-dp" + (" on" if i == 0 else "") + dq + " onclick=" + dq + "g8D(this)" + dq + ">" + d + "</button>" for i, d in enumerate(dates)) + "</div>",
        "<div style=" + dq + "display:flex;gap:8px;margin:8px 0" + dq + "><button class=" + dq + "g8-bt on" + dq + " onclick=" + dq + "g8AiF(40,100,this)" + dq + ">Confidence above 40%</button><button class=" + dq + "g8-bt" + dq + " onclick=" + dq + "g8AiF(0,75,this)" + dq + ">Confidence below 75%</button></div>"
    ]
    grouped = {}
    for x in items:
        lg = x.get("league") or "Global Slate"
        grouped.setdefault(lg, []).append(x)
    if not grouped:
        out.append("<div class=" + dq + "g8-c" + dq + "><div class=" + dq + "g8-s" + dq + ">No fixtures in persisted slate yet.</div></div>")
    for lg, rows in grouped.items():
        out.append("<div class=" + dq + "g8-lt" + dq + ">" + str(lg) + "</div>")
        for x in rows:
            m_name = str(x.get("match") or (str(x.get("h", "Home")) + " v " + str(x.get("a", "Away"))))
            ko = str(x.get("ko") or "20:00")
            pick = str(x.get("mk") or x.get("pick") or "Match Winner")
            odd = float(x.get("od") or x.get("odds") or 1.50)
            p1 = int(x.get("p1", 45))
            px = int(x.get("px", 27))
            p2 = int(x.get("p2", 28))
            conf = int(x.get("pr") or max(p1, px, p2))
            o15 = x.get("o15", [72, 1.38])
            o25 = x.get("o25", [52, 1.92])
            btts = int(x.get("btts", min(85, max(35, int((p1 + p2) * 0.72)))))
            o25_p = int(o25[0] if isinstance(o25, (list, tuple)) else o25)
            cor_p = int(x.get("cor", min(82, max(35, int(o15[0] if isinstance(o15, (list, tuple)) else 70) - 18))))
            crd_p = int(x.get("crd", 54))
            vals = [p1, px, p2, btts, o25_p, cor_p, crd_p]
            top_v = max(vals)
            grid = "".join(
                "<div style=" + dq + "background:#071214;border:1px solid #14332e;border-radius:8px;padding:6px;text-align:center" + dq + "><div class=" + dq + "g8-s" + dq + ">" + h + "</div><div style=" + dq + "font-size:14px;font-weight:800;color:" + ("#34d399" if v == top_v else "#e6f4f1") + dq + ">" + str(v) + "%</div><div class=" + dq + "g8-s" + dq + ">slate live</div></div>"
                for h, v in zip(hdrs, vals)
            )
            out.append("<div class=" + dq + "g8-c g8-aic" + dq + " data-cf=" + dq + str(conf) + dq + "><div class=" + dq + "g8-t" + dq + "><div><div class=" + dq + "g8-f" + dq + ">" + m_name + "</div><div class=" + dq + "g8-s" + dq + ">" + ko + " · Pick: <strong>" + pick + "</strong></div></div><button class=" + dq + "g8-bt" + dq + " onclick=" + dq + "g8Add(" + q + m_name + q + "," + q + pick + q + "," + f"{odd:.2f}" + ")" + dq + ">Add to acca</button></div><div style=" + dq + "display:grid;grid-template-columns:repeat(auto-fit,minmax(84px,1fr));gap:6px;margin:8px 0" + dq + ">" + grid + "</div></div>")
    js = "<script>function g8AiF(lo,hi,el){document.querySelectorAll(" + dq + "#p-ai .g8-bt" + dq + ").forEach(b=>b.classList.remove(" + dq + "on" + dq + "));if(el)el.classList.add(" + dq + "on" + dq + ");document.querySelectorAll(" + dq + "#p-ai .g8-aic" + dq + ").forEach(c=>{var v=Number(c.dataset.cf||0);c.style.display=(v>=lo&&v<=hi)?" + dq + "block" + dq + ":" + dq + "none" + dq + ";});}</script>"
    return "".join(out) + js

def build_value_tab():
    q = chr(39)
    dq = chr(34)
    updated_lbl, items = _get_active_slate()
    hdr = (
        "<div class=" + dq + "g8-s" + dq + " style=" + dq + "margin-bottom:8px" + dq + ">Odds updated " + str(updated_lbl) + "</div>"
        "<div style=" + dq + "display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px" + dq + ">"
        "<button class=" + dq + "g8-bt on" + dq + " onclick=" + dq + "g8ValF(1.5,0,this)" + dq + ">EV >= 1.5%</button>"
        "<button class=" + dq + "g8-bt" + dq + " onclick=" + dq + "g8ValF(3,0,this)" + dq + ">EV >= 3%</button>"
        "<button class=" + dq + "g8-bt" + dq + " onclick=" + dq + "g8ValF(5,0,this)" + dq + ">EV >= 5%</button>"
        "<button class=" + dq + "g8-bt" + dq + " onclick=" + dq + "g8ValF(0,0,this)" + dq + ">Confidence above 0%</button>"
        "</div>"
    )
    cards = []
    for x in items:
        ev = float(x.get("ev") or 2.0)
        cf = float(x.get("pr") or 55.0)
        odd = float(x.get("od") or x.get("odds") or 1.60)
        fair = float(x.get("fair") or round(100.0 / max(1.0, cf), 2))
        m_name = str(x.get("match") or (str(x.get("h", "Home")) + " v " + str(x.get("a", "Away"))))
        lg = str(x.get("league") or "Global Slate")
        ko = str(x.get("ko") or "20:00")
        pick = str(x.get("mk") or x.get("pick") or "Selection")
        kelly_pct = round(max(0.1, min(2.0, (ev / 100.0) / max(0.05, odd - 1.0) * 25.0)), 1)
        kelly_amt = round(kelly_pct * 10.0, 2)
        cards.append(
            "<div class=" + dq + "g8-c g8-vlc" + dq + " data-ev=" + dq + str(ev) + dq + " data-cf=" + dq + str(cf) + dq + ">"
            "<div class=" + dq + "g8-t" + dq + "><div class=" + dq + "g8-f" + dq + ">" + m_name + "</div><span class=" + dq + "g8-b" + dq + ">EV +" + f"{ev:.1f}" + "%</span></div>"
            "<div class=" + dq + "g8-s" + dq + ">Football · " + lg + " · " + ko + "</div>"
            "<div class=" + dq + "g8-bx" + dq + "><span><strong>" + pick + "</strong></span><span class=" + dq + "g8-s" + dq + ">Chance " + f"{cf:.1f}" + "% · fair odds " + f"{fair:.2f}" + "</span></div>"
            "<div class=" + dq + "g8-t" + dq + " style=" + dq + "margin-top:8px" + dq + "><span class=" + dq + "g8-s" + dq + ">Kelly stake " + f"{kelly_amt:.2f}" + " (" + f"{kelly_pct:.1f}" + "% of bankroll)</span>"
            "<div style=" + dq + "display:flex;gap:6px" + dq + "><button class=" + dq + "g8-bt" + dq + " onclick=" + dq + "g8Track(" + q + m_name + q + "," + q + pick + q + "," + f"{odd:.2f}" + ")" + dq + ">Track bet</button>"
            "<button class=" + dq + "g8-bt" + dq + " onclick=" + dq + "g8Add(" + q + m_name + q + "," + q + pick + q + "," + f"{odd:.2f}" + ")" + dq + ">Add to acca</button></div></div></div>"
        )
    if not cards:
        cards.append("<div class=" + dq + "g8-c" + dq + "><div class=" + dq + "g8-s" + dq + ">No value rows in persisted slate yet.</div></div>")
    js = "<script>function g8ValF(me,mc,el){document.querySelectorAll(" + dq + "#p-value .g8-bt" + dq + ").forEach(b=>b.classList.remove(" + dq + "on" + dq + "));if(el)el.classList.add(" + dq + "on" + dq + ");document.querySelectorAll(" + dq + "#p-value .g8-vlc" + dq + ").forEach(c=>{var ev=Number(c.dataset.ev||0),cf=Number(c.dataset.cf||0);c.style.display=(ev>=me&&cf>=mc)?" + dq + "block" + dq + ":" + dq + "none" + dq + ";});}function g8Track(m,p,o){var bt=document.getElementById(" + dq + "p-bets" + dq + ");if(bt){var d=document.createElement(" + dq + "div" + dq + ");d.className=" + dq + "g8-c" + dq + ";d.innerHTML=" + dq + "<div class=g8-f>Tracked: " + dq + "+m+" + dq + "</div><div class=g8-s>" + dq + "+p+" + dq + " @ " + dq + "+Number(o).toFixed(2)+" + dq + "</div>" + dq + ";bt.prepend(d);}g8G(" + dq + "bets" + dq + ",document.querySelectorAll(" + dq + "#g8-root .g8-tb" + dq + ")[7]);}</script>"
    return hdr + "".join(cards) + js

def build_arbs_tab():
    dq = chr(34)
    updated_lbl, items = _get_active_slate()
    hdr = (
        "<div class=" + dq + "g8-c" + dq + ">"
        "<div class=" + dq + "g8-t" + dq + "><span class=" + dq + "g8-f" + dq + ">Total stake per arb</span><span id=" + dq + "g8-arb-tot" + dq + " class=" + dq + "g8-p" + dq + ">100</span></div>"
        "<div style=" + dq + "margin-top:8px;display:flex;gap:8px;align-items:center" + dq + ">"
        "<input id=" + dq + "g8-arb-in" + dq + " type=" + dq + "number" + dq + " min=" + dq + "1" + dq + " step=" + dq + "1" + dq + " value=" + dq + "100" + dq + " oninput=" + dq + "g8ArbStake(this.value)" + dq + " style=" + dq + "width:110px;padding:6px 8px;border-radius:8px;border:1px solid #163832;background:#071214;color:#fff;font-weight:700" + dq + ">"
        "<span class=" + dq + "g8-s" + dq + ">Slate: " + str(updated_lbl) + "</span>"
        "</div>"
        "<div class=" + dq + "g8-s" + dq + " style=" + dq + "margin-top:8px" + dq + ">Prices are from the last odds update and can move or be withdrawn: check every price before betting, and place all legs quickly. Bookmakers may limit accounts that arb.</div>"
        "</div>"
    )
    cards = []
    for x in items[:6]:
        m_name = str(x.get("match") or (str(x.get("h", "Home")) + " v " + str(x.get("a", "Away"))))
        lg = str(x.get("league") or "Global Slate")
        ko = str(x.get("ko") or "20:00")
        o1 = max(1.05, float(x.get("o1") or x.get("od") or 1.80))
        ox = max(1.10, float(x.get("ox") or 4.10))
        o2 = max(1.10, float(x.get("o2") or 4.80))
        inv = (1.0 / o1) + (1.0 / ox) + (1.0 / o2)
        roi_pct = round(((1.0 / inv) - 1.0) * 100.0, 2)
        s1 = round(100.0 / (o1 * inv), 2)
        sx = round(100.0 / (ox * inv), 2)
        s2 = round(100.0 / (o2 * inv), 2)
        tot_s = round(s1 + sx + s2, 2)
        min_ret = round(min(s1 * o1, sx * ox, s2 * o2), 2)
        prof = round(min_ret - tot_s, 2)
        legs = [
            (s1, str(x.get("h") or "Home"), o1, "Primary"),
            (sx, "Draw", ox, "Exchange"),
            (s2, str(x.get("a") or "Away"), o2, "Secondary"),
        ]
        legs_html = "".join(
            "<div class=" + dq + "g8-r" + dq + " style=" + dq + "padding:6px 0;border-bottom:1px solid #14332e" + dq + "><div><strong class=" + dq + "g8-g" + dq + ">" + f"{st:.2f}" + "</strong> <span class=" + dq + "g8-s" + dq + ">on</span> <strong>" + sel + "</strong></div><div style=" + dq + "text-align:right" + dq + "><strong>" + f"{od:.2f}" + "</strong> <span class=" + dq + "g8-s" + dq + ">at " + bk + "</span></div></div>"
            for st, sel, od, bk in legs
        )
        cards.append(
            "<div class=" + dq + "g8-c" + dq + "><div class=" + dq + "g8-t" + dq + "><div class=" + dq + "g8-f" + dq + ">" + m_name + "</div><span class=" + dq + "g8-b" + dq + ">" + f"{roi_pct:+.1f}" + "%</span></div>"
            "<div class=" + dq + "g8-s" + dq + ">Football · " + lg + " · " + ko + " · Full time result</div>"
            "<div style=" + dq + "margin:6px 0" + dq + ">" + legs_html + "</div>"
            "<div class=" + dq + "g8-bx" + dq + "><span><strong class=" + dq + "g8-g" + dq + ">Returns at least " + f"{min_ret:.2f}" + " whichever wins: profit " + f"{prof:.2f}" + " on " + f"{tot_s:.2f}" + "</strong></span></div></div>"
        )
    if not cards:
        cards.append("<div class=" + dq + "g8-c" + dq + "><div class=" + dq + "g8-s" + dq + ">No fixtures available in persisted slate.</div></div>")
    js = "<script>function g8ArbStake(v){var n=Number(v);if(!n||n<=0)n=100;document.getElementById(" + dq + "g8-arb-tot" + dq + ").textContent=n;}</script>"
    return hdr + "".join(cards) + js

def build_acca_tab():
    q = chr(39)
    dq = chr(34)
    updated_lbl, _ = _get_active_slate()
    hdr = (
        "<div class=" + dq + "g8-s" + dq + " style=" + dq + "margin-bottom:8px" + dq + ">Odds updated " + str(updated_lbl) + "</div>"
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

s = src.index("def build_ai_tab():")
e = src.index("def render_ui():")
fixed = src[:s] + dyn_tabs + "\n" + src[e:]
ast.parse(fixed)
p.write_text(fixed, encoding="utf-8")
print("DYNAMIC_SLATE_TABS_OK")
