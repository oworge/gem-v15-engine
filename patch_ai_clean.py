import ast, pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8-sig")

new_ai = """def build_ai_tab():
    import json, pathlib
    d = json.loads(pathlib.Path("ai_data.json").read_text(encoding="utf-8-sig"))
    hdrs = ["Home", "Draw", "Away", "BTTS", "Over 2.5", "Corners 10+", "Cards 4+"]
    out = [
        '<div class="g8-c"><div class="g8-f">AI predictions</div><div class="g8-s" style="margin-top:6px">The chances here start from the sharp bookmaker odds and are moved by both teams\\' records this season, so they differ from the bookies\\'. For example, a home side that always scores at home and an away side that always scores away push both teams to score up. When we tested this on the last two seasons, form didn\\'t beat the closing odds for results or goals, so it moves those only a little. Corners and cards have no bookmaker price here and start from the league\\'s average. These are probabilities, not certainties. The biggest, bold percentage is the pick. Under each one is the original prediction and the change.</div></div>',
        '<div class="g8-c"><div class="g8-f" style="margin-bottom:6px">AI against the original predictions, last 7 days</div><table style="width:100%;font-size:12px;border-collapse:collapse"><tr style="color:#8bb0a8;border-bottom:1px solid #163832"><th align="left">Market</th><th align="left">AI</th><th align="left">Original</th></tr><tr><td>Match results</td><td><strong class="g8-g">50.0%</strong> 87 of 174</td><td>50.0% 87 of 174</td></tr><tr><td>Both teams to score</td><td><strong class="g8-g">56.2%</strong> 77 of 137</td><td>56.2% 77 of 137</td></tr><tr><td>Over / under 2.5 goals</td><td><strong class="g8-g">62.8%</strong> 86 of 137</td><td>59.9% 82 of 137</td></tr></table><div class="g8-s" style="margin-top:6px">Both graded on the same 174 finished matches. A few days of results can swing either way.</div></div>',
        '<div class="g8-ds">' + "".join('<button class="g8-dp' + (" on" if i == 0 else "") + '" onclick="g8D(this)">' + x + "</button>" for i, x in enumerate(d["dates"])) + "</div>",
        '<div style="display:flex;gap:8px;margin:8px 0"><button class="g8-bt on" onclick="g8AiF(40,75,this)">Confidence 40% - 75%</button><button class="g8-bt" onclick="g8AiF(0,100,this)">Show All</button></div>'
    ]
    for lg in d["leagues"]:
        out.append('<div class="g8-lt">' + lg["name"] + "</div>")
        if lg.get("empty"):
            out.append('<div class="g8-c"><div class="g8-s">' + lg["empty"] + "</div></div>")
        for m in lg["matches"]:
            grid = "".join(
                '<div style="background:#071214;border:1px solid #14332e;border-radius:8px;padding:6px;text-align:center"><div class="g8-s">' + h + '</div><div style="font-size:14px;font-weight:800;color:' + ("#34d399" if top else "#e6f4f1") + '">' + v + '</div><div class="g8-s">' + chg + "</div></div>"
                for h, (v, chg, top) in zip(hdrs, m["cols"])
            )
            out.append('<div class="g8-c g8-aic" data-cf="' + str(m["conf"]) + '"><div class="g8-t"><div><div class="g8-f">' + m["match"] + '</div><div class="g8-s">' + m["ko"] + " · Pick: <strong>" + m["pick"] + '</strong></div></div><button class="g8-bt" onclick="g8Add(\\'' + m["match"] + "\\',\\'" + m["pick"] + "\\'," + str(m["odd"]) + ')">Add to acca</button></div><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(84px,1fr));gap:6px;margin:8px 0">' + grid + '</div><div class="g8-s">' + m["note"] + "</div></div>")
        out.append('<div class="g8-s" style="margin-bottom:10px">' + lg["footer"] + "</div>")
    out.append('<div class="g8-c"><div class="g8-s">The original is the odds with the margin taken out; for corners and cards, the league\\'s average. In the Champions League and Europa League, each team\\'s recent results come from its own league, or its European games if we don\\'t have its league. With no recent results for either team, the chances are simply the odds. <strong>18+ only.</strong></div></div>')
    out.append('<script>function g8AiF(lo,hi,el){document.querySelectorAll("#p-ai .g8-bt").forEach(b=>b.classList.remove("on"));el.classList.add("on");document.querySelectorAll("#p-ai .g8-aic").forEach(c=>{let v=Number(c.dataset.cf);c.style.display=(v>=lo&&v<=hi)?"block":"none";})}</script>')
    return "".join(out)

"""

start = src.index("def build_ai_tab():")
end = src.index("def render_ui():")
fixed = src[:start] + new_ai + src[end:]
assert "m_row" not in fixed
ast.parse(fixed)
p.write_text(fixed, encoding="utf-8")
print("BUILD_AI_TAB_REPLACED_OK")
