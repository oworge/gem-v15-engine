import ast, pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8-sig")

ai_fn = '''def build_ai_tab():
    intro = (
        '<div class="g8-c">'
        '<div class="g8-f">AI predictions</div>'
        '<div class="g8-s" style="margin-top:6px">The chances here start from the sharp bookmaker odds and are moved by both teams\\' records this season, so they differ from the bookies\\'. For example, a home side that always scores at home and an away side that always scores away push both teams to score up. When we tested this on the last two seasons, form didn\\'t beat the closing odds for results or goals, so it moves those only a little. Corners and cards have no bookmaker price here and start from the league\\'s average. These are probabilities, not certainties. The biggest, bold percentage is the pick. Under each one is the original prediction and the change.</div>'
        '</div>'
        '<div class="g8-c">'
        '<div class="g8-f" style="margin-bottom:8px">AI against the original predictions, last 7 days</div>'
        '<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;font-size:12px">'
        '<thead><tr style="border-bottom:1px solid #163832;text-align:left;color:#8bb0a8"><th>Market</th><th>AI</th><th>Original</th></tr></thead>'
        '<tbody>'
        '<tr style="border-bottom:1px solid #132e2a"><td>Match results</td><td><strong class="g8-g">50.0%</strong> 87 of 174</td><td>50.0% 87 of 174</td></tr>'
        '<tr style="border-bottom:1px solid #132e2a"><td>Both teams to score</td><td><strong class="g8-g">56.2%</strong> 77 of 137</td><td>56.2% 77 of 137</td></tr>'
        '<tr><td>Over / under 2.5 goals</td><td><strong class="g8-g">62.8%</strong> 86 of 137</td><td>59.9% 82 of 137</td></tr>'
        '</tbody></table></div>'
        '<div class="g8-s" style="margin-top:8px">Both graded on the same 174 finished matches. A few days of results can swing either way.</div>'
        '</div>'
    )

    ai_dates = ["Today", "Tomorrow", "Wed 9", "Thu 10", "Fri 11", "Sat 12", "Sun 13"]
    dstrip = '<div class="g8-ds">' + "".join(
        '<button class="g8-dp' + (' on' if i == 0 else '') + '" onclick="g8AiDate(this)">' + d + '</button>'
        for i, d in enumerate(ai_dates)
    ) + '</div>'

    filters = (
        '<div style="display:flex;gap:8px;flex-wrap:wrap;margin:8px 0">'
        '<button class="g8-bt on" id="ai-f40" onclick="g8AiFilter(40,100,this)">Confidence above 40%</button>'
        '<button class="g8-bt" id="ai-f75" onclick="g8AiFilter(0,75,this)">Confidence below 75%</button>'
        '<button class="g8-bt" id="ai-fall" onclick="g8AiFilter(0,100,this)">All</button>'
        '</div>'
    )

    def m_row(ko, match, pick, odd, conf, h_v, w_v, d_v, a_v, btts_v, o25_v, cor_v, crd_v, note):
        cells = [
            ("Home", h_v), ("Draw", d_v), ("Away", a_v),
            ("BTTS", btts_v), ("Over 2.5", o25_v), ("Corners 10+", cor_v), ("Cards 4+", crd_v)
        ]
        c_html = "".join(
            '<div style="background:#071214;border:1px solid #14332e;border-radius:8px;padding:6px;text-align:center">'
            '<div class="g8-s">' + lbl + '</div>'
            '<div style="font-size:15px;font-weight:800;color:' + ('#34d399' if is_top else '#e6f4f1') + '">' + val + '%</div>'
            '<div class="g8-s">' + chg + '</div></div>'
            for lbl, (val, chg, is_top) in zip([c[0] for c in cells], [h_v, d_v, a_v, btts_v, o25_v, cor_v, crd_v])
        )
        return (
            '<div class="g8-c g8-aic" data-cf="' + str(conf) + '">'
            '<div class="g8-t"><div><div class="g8-f">' + match + '</div><div class="g8-s">' + ko + ' · Pick: <strong>' + pick + '</strong></div></div>'
            '<button class="g8-bt" onclick="g8Add(\'' + match + '\',\'' + pick + '\',' + f"{odd:.2f}" + ')">Add to acca</button></div>'
            '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(88px,1fr));gap:6px;margin:8px 0">' + c_html + '</div>'
            '<div class="g8-s">' + note + '</div>'
            '</div>'
        )

    leagues = [
        ("La Liga - Spain", [
            m_row("20:00", "Sevilla v Málaga", "Sevilla", 1.54, 65,
                  ("65", "was 67% · −2", True), ("22", "was 21% · +1", False), ("13", "was 13% · same", False),
                  ("57", "was 60% · −3", False), ("57", "was 61% · −4", False), ("48", "was 52% · −4", False), ("69", "was 73% · −4", False),
                  "Sevilla scored in 6 of 7 at home; Málaga scored in 3 of 7 away. Sevilla won 3 of 7 at home; Málaga won 0 of 7 away.")
        ], "La Liga - Spain table"),
        ("Premiership - Scotland", [
            m_row("20:00", "Hibernian v Rangers", "Rangers", 1.56, 64,
                  ("14", "was 16% · −2", False), ("22", "was 21% · +1", False), ("64", "was 62% · +2", True),
                  ("58", "was 55% · +3", False), ("55", "was 54% · +1", False), ("59", "was 58% · +1", False), ("66", "was 60% · +6", False),
                  "Hibernian scored in 6 of 8 at home; Rangers scored in 8 of 8 away. Hibernian won 1 of 8 at home; Rangers won 5 of 8 away.")
        ], "Premiership - Scotland table"),
        ("Primeira Liga - Portugal", [
            m_row("20:15", "Alverca v Moreirense FC", "Alverca", 2.04, 49,
                  ("49", "was 52% · −3", True), ("28", "was 28% · same", False), ("22", "was 21% · +1", False),
                  ("50", "was 50% · same", False), ("45", "was 45% · same", False), ("44", "was 45% · −1", False), ("70", "was 68% · +2", False),
                  "Alverca scored in 5 of 6 at home; Moreirense FC scored in 4 of 6 away. Alverca won 1 of 6 at home; Moreirense FC won 2 of 6 away.")
        ], "Primeira Liga - Portugal table"),
        ("Serie A - Italy", [
            m_row("17:30", "Venezia v Sassuolo", "Venezia", 2.27, 44,
                  ("44", "was 42% · +2", True), ("27", "was 28% · −1", False), ("30", "was 29% · +1", False),
                  ("54", "was 58% · −4", False), ("55", "was 56% · −1", False), ("48", "was 48% · same", False), ("43", "was 40% · +3", False),
                  "Venezia scored in 3 of 7 at home; Sassuolo scored in 4 of 6 away. Venezia won 2 of 7 at home; Sassuolo won 0 of 6 away."),
            m_row("19:45", "Fiorentina v Cagliari", "Fiorentina", 1.92, 52,
                  ("52", "was 56% · −4", True), ("24", "was 24% · same", False), ("23", "was 20% · +3", False),
                  ("50", "was 48% · +2", False), ("47", "was 43% · +4", False), ("48", "was 48% · same", False), ("40", "was 40% · same", False),
                  "Fiorentina scored in 5 of 6 at home; Cagliari scored in 5 of 7 away. Fiorentina won 0 of 6 at home; Cagliari won 3 of 7 away.")
        ], "Serie A - Italy table"),
        ("Turkey Super League", [
            '<div class="g8-c"><div class="g8-s">No fixture on this day is in that confidence range.</div></div>'
        ], "Turkey Super League table"),
    ]

    lgs_html = "".join(
        '<div class="g8-lt">' + lg + '</div>'
        + "".join(cards)
        + '<div class="g8-s" style="margin-bottom:10px">' + tbl_lbl + '</div>'
        for lg, cards, tbl_lbl in leagues
    )

    foot = (
        '<div class="g8-c">'
        '<div class="g8-s">The original is the odds with the margin taken out; for corners and cards, the league\\'s average. In the Champions League and Europa League, each team\\'s recent results come from its own league, or its European games if we don\\'t have its league. With no recent results for either team, the chances are simply the odds. <strong>18+ only.</strong></div>'
        '</div>'
    )

    js_ai = (
        "<script>"
        "function g8AiDate(el){document.querySelectorAll('#p-ai .g8-dp').forEach(p=>p.classList.remove('on'));if(el)el.classList.add('on')}"
        "function g8AiFilter(lo,hi,el){document.querySelectorAll('#p-ai .g8-bt').forEach(b=>b.classList.remove('on'));if(el)el.classList.add('on');document.querySelectorAll('#p-ai .g8-aic').forEach(c=>{var v=Number(c.dataset.cf||0);c.style.display=(v>=lo&&v<=hi)?'block':'none'})}"
        "</script>"
    )

    return intro + dstrip + filters + lgs_html + foot + js_ai
'''

if "def build_ai_tab():" in src:
    s_i = src.index("def build_ai_tab():")
    e_i = src.index("def render_ui():")
    src = src[:s_i] + ai_fn + "\n" + src[e_i:]
else:
    e_i = src.index("def render_ui():")
    src = src[:e_i] + ai_fn + "\n" + src[e_i:]

old_ai = '    ai_tab = "".join(\'<div class="g8-c"><div class="g8-f">\' + x["match"] + \'</div><div class="g8-s">Elo \' + str(x["helo"]) + \' v \' + str(x["aelo"]) + \' · Fair \' + f"{x[\'fair\']:.2f}" + \' · Market \' + f"{x[\'odds\']:.2f}" + \' · EV +\' + str(x["ev"]) + \'%</div></div>\' for x in items)'
if old_ai in src:
    src = src.replace(old_ai, "    ai_tab = build_ai_tab()")

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("AI_TAB_UPDATED_OK")
