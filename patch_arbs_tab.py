import ast, pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8-sig")

arb_code = '''def build_arbs_tab():
    import json, pathlib
    fallback = [
        {"match": "Fiorentina v Cagliari", "roi": "+1.2%", "meta": "Football · Serie A - Italy · Mon 7 Dec, 19:45", "market": "Full time result",
         "legs": [{"stake": 56.22, "sel": "Fiorentina", "odd": 1.80, "book": "Betfred (UK)"}, {"stake": 24.68, "sel": "Draw", "odd": 4.10, "book": "Unibet (SE)"}, {"stake": 19.09, "sel": "Cagliari", "odd": 5.30, "book": "Unibet (SE)"}],
         "summary": "Returns at least 101.18 whichever wins: profit 1.19 on 99.99"},
        {"match": "Sevilla v Málaga", "roi": "+0.4%", "meta": "Football · La Liga - Spain · Mon 7 Dec, 20:00", "market": "Full time result",
         "legs": [{"stake": 66.95, "sel": "Sevilla", "odd": 1.50, "book": "1xBet"}, {"stake": 20.50, "sel": "Draw", "odd": 4.90, "book": "Unibet (NL)"}, {"stake": 12.55, "sel": "Málaga", "odd": 8.00, "book": "Unibet (NL)"}],
         "summary": "Returns at least 100.40 whichever wins: profit 0.40 on 100.00"},
        {"match": "Napoli v Club Brugge", "roi": "+0.2%", "meta": "Football · UEFA Champions League · Tue 8 Dec, 20:00", "market": "Full time result",
         "legs": [{"stake": 55.06, "sel": "Napoli", "odd": 1.82, "book": "GTbets"}, {"stake": 22.27, "sel": "Draw", "odd": 4.50, "book": "Unibet (NL)"}, {"stake": 22.67, "sel": "Club Brugge", "odd": 4.42, "book": "1xBet"}],
         "summary": "Returns at least 100.20 whichever wins: profit 0.20 on 100.00"},
        {"match": "Manchester United v RB Leipzig", "roi": "+0.1%", "meta": "Football · UEFA Champions League · Tue 8 Dec, 20:00", "market": "Full time result",
         "legs": [{"stake": 49.56, "sel": "Manchester United", "odd": 2.02, "book": "Unibet (NL)"}, {"stake": 22.55, "sel": "Draw", "odd": 4.44, "book": "Pinnacle"}, {"stake": 27.89, "sel": "RB Leipzig", "odd": 3.59, "book": "1xBet"}],
         "summary": "Returns at least 100.11 whichever wins: profit 0.11 on 100.00"},
        {"match": "AS Roma v Sporting Lisbon", "roi": "+0.0%", "meta": "Football · UEFA Champions League · Tue 8 Dec, 20:00", "market": "Full time result",
         "legs": [{"stake": 65.37, "sel": "AS Roma", "odd": 1.53, "book": "1xBet"}, {"stake": 19.81, "sel": "Draw", "odd": 5.05, "book": "BetAnything"}, {"stake": 14.82, "sel": "Sporting Lisbon", "odd": 6.75, "book": "Unibet (NL)"}],
         "summary": "Returns at least 100.02 whichever wins: profit 0.02 on 100.00"},
    ]
    jf = pathlib.Path(__file__).resolve().parent / "arb_data.json"
    rows = json.loads(jf.read_text(encoding="utf-8-sig")) if jf.exists() else fallback
    hdr = (
        '<div class="g8-c">'
        '<div class="g8-t"><span class="g8-f">Total stake per arb</span><span id="g8-arb-tot" class="g8-p">100</span></div>'
        '<div style="margin-top:8px;display:flex;gap:8px;align-items:center">'
        '<input id="g8-arb-in" type="number" min="1" step="1" value="100" oninput="g8ArbStake(this.value)" style="width:110px;padding:6px 8px;border-radius:8px;border:1px solid #163832;background:#071214;color:#fff;font-weight:700">'
        '<span class="g8-s">Adjust total stake</span>'
        '</div>'
        '<div class="g8-s" style="margin-top:8px">Prices are from the last odds update and can move or be withdrawn: check every price before betting, and place all legs quickly. Bookmakers may limit accounts that arb.</div>'
        '</div>'
    )
    cards = []
    for r in rows:
        legs_html = "".join(
            '<div class="g8-r" style="padding:6px 0;border-bottom:1px solid #14332e">'
            '<div><strong class="g8-g">' + f"{lg['stake']:.2f}" + '</strong> <span class="g8-s">on</span> <strong>' + lg["sel"] + '</strong></div>'
            '<div style="text-align:right"><strong>' + f"{lg['odd']:.2f}" + '</strong> <span class="g8-s">at ' + lg["book"] + '</span></div>'
            '</div>'
            for lg in r["legs"]
        )
        cards.append(
            '<div class="g8-c">'
            '<div class="g8-t"><div class="g8-f">' + r["match"] + '</div><span class="g8-b">' + r["roi"] + '</span></div>'
            '<div class="g8-s">' + r["meta"] + ' · ' + r["market"] + '</div>'
            '<div style="margin:6px 0">' + legs_html + '</div>'
            '<div class="g8-bx"><span><strong class="g8-g">' + r["summary"] + '</strong></span></div>'
            '</div>'
        )
    js_arb = '<script>function g8ArbStake(v){var n=Number(v);if(!n||n<=0)n=100;document.getElementById("g8-arb-tot").textContent=n;}</script>'
    return hdr + "".join(cards) + js_arb
'''

if "def build_arbs_tab():" in src:
    s = src.index("def build_arbs_tab():")
    e = src.index("def render_ui():")
    src = src[:s] + arb_code + "\n" + src[e:]
else:
    src = src.replace("def render_ui():", arb_code + "\ndef render_ui():", 1)

for line in src.splitlines():
    if "ar_tab =" in line and "build_arbs_tab()" not in line:
        src = src.replace(line, "    ar_tab = build_arbs_tab()")
        break

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("ARBS_TAB_UPDATED_OK")
