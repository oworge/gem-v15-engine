import ast, pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8")

clean_builders = '''def build_picks_tab():
    potd = (
        '<div class="g8-c g8-hi">'
        '<div class="g8-t"><span class="g8-b">Pick of the day</span><span class="g8-p">67%</span></div>'
        '<div class="g8-s">9 wins in a row · record 30–8</div>'
        '<div class="g8-f" style="margin-top:4px">Sevilla v Málaga</div>'
        '<div class="g8-s">Football · La Liga - Spain · Mon 7 Dec, 20:00</div>'
        '<div class="g8-bx"><span>Full time result: <strong>Sevilla</strong></span><strong class="g8-g">1.50</strong></div>'
        '<div class="g8-s">Best <strong>1.50</strong> at 1xBet · fair odds 1.49 · EV <strong class="g8-g">+0.6%</strong></div>'
        '<div class="g8-s">Kelly stake <strong>2.80</strong> (0.3% of bankroll) · Locked before kick-off, every day.</div>'
        '<div class="g8-s" style="margin-top:6px"><a href="#h1" onclick="g8G(\\'bets\\',document.querySelectorAll(\\'#g8-root .g8-tb\\')[7]);return false" class="g8-g">See pick history</a> · <a href="#m1" onclick="g8G(\\'ai\\',document.querySelectorAll(\\'#g8-root .g8-tb\\')[3]);return false" class="g8-g">Model accuracy</a> · History · record 30–8 · +6.68 units</div>'
        '</div>'
        '<div class="g8-c">'
        '<div class="g8-t"><span class="g8-b" style="color:#fbbf24;background:rgba(245,158,11,.15)">Enhanced Pick of the Day</span><span class="g8-s">08:15 GMT</span></div>'
        '<div class="g8-f" style="margin-top:4px">Today\\'s arrives at 8:15am, on the morning\\'s odds</div>'
        '<div class="g8-s">Record 25–7 · <a href="#eh" onclick="g8G(\\'bets\\',document.querySelectorAll(\\'#g8-root .g8-tb\\')[7]);return false" class="g8-g">See its past results</a> · History · record 25–7 · +5.69 units</div>'
        '</div>'
        '<div class="g8-lt">Today\\'s accas</div>'
    )
    accas = [
        ("Daily Double", "2.42", "42%", [
            ("Sevilla · Full time result", "1.50", "67%", "Sevilla v Málaga · La Liga - Spain · Mon 7 Dec, 20:00 · 1xBet"),
            ("Rangers · Full time result", "1.61", "62%", "Hibernian v Rangers · Premiership - Scotland · Mon 7 Dec, 20:00 · Coral"),
        ]),
        ("Treble", "4.20", "24%", [
            ("Fiorentina · Full time result", "1.74", "57%", "Fiorentina v Cagliari · Serie A - Italy · Mon 7 Dec, 19:45 · 1xBet"),
            ("Sevilla · Full time result", "1.50", "67%", "Sevilla v Málaga · La Liga - Spain · Mon 7 Dec, 20:00 · 1xBet"),
            ("Rangers · Full time result", "1.61", "62%", "Hibernian v Rangers · Premiership - Scotland · Mon 7 Dec, 20:00 · Coral"),
        ]),
        ("4-fold", "5.92", "18%", [
            ("Bayern Munich · Full time result", "1.20", "87%", "Bayern Munich v Slavia Praha · UEFA Champions League · Tue 8 Dec, 20:00 · GTbets"),
            ("Napoli · Full time result", "1.85", "55%", "Napoli v Club Brugge · UEFA Champions League · Tue 8 Dec, 20:00 · 1xBet"),
            ("Birmingham City · Full time result", "1.55", "66%", "Birmingham City v Watford · Championship · Tue 8 Dec, 20:00 · Coral"),
            ("West Bromwich Albion · Full time result", "1.72", "59%", "West Bromwich Albion v Cardiff City · Championship · Tue 8 Dec, 19:45 · LeoVegas (SE)"),
        ]),
        ("5-fold", "6.69", "15%", [
            ("AS Roma · Full time result", "1.53", "66%", "AS Roma v Sporting Lisbon · UEFA Champions League · Tue 8 Dec, 20:00 · 1xBet"),
            ("Swansea City · Full time result", "1.73", "58%", "Swansea City v Bolton Wanderers · Championship · Tue 8 Dec, 19:45 · Betfair Sportsbook"),
            ("Villarreal · Full time result", "1.19", "84%", "Villarreal v Sabah FK · UEFA Champions League · Tue 8 Dec, 17:45 · 1xBet"),
            ("Wrexham AFC · Full time result", "1.77", "55%", "Wrexham AFC v Charlton Athletic · Championship · Tue 8 Dec, 19:45 · LeoVegas (SE)"),
            ("Bayern Munich · Full time result", "1.20", "87%", "Bayern Munich v Slavia Praha · UEFA Champions League · Tue 8 Dec, 20:00 · GTbets"),
        ]),
    ]
    cards = "".join(
        '<div class="g8-c"><div class="g8-t"><div class="g8-f">' + title + '</div><span class="g8-p">' + odds + '</span></div>'
        + "".join(
            '<div class="g8-r" style="padding:6px 0;border-bottom:1px solid #14332e"><div><strong>' + sel + '</strong><div class="g8-s">' + meta + '</div></div><div style="text-align:right"><strong class="g8-g">' + od + '</strong><div class="g8-s">' + pr + '</div></div></div>'
            for sel, od, pr, meta in legs
        )
        + '<div class="g8-bx" style="margin-top:8px"><span>Acca odds <strong>' + odds + '</strong> · the model gives it a <strong>' + prob + '</strong> chance of landing</span><button class="g8-bt" onclick="g8LoadAcca(\\'' + title + '\\',' + odds + ')">Load</button></div></div>'
        for title, odds, prob, legs in accas
    )
    footer = '<div class="g8-c"><div class="g8-s"><strong>History</strong> · Daily Double 22–9 · Treble 10–21 · 4-fold 8–22 · 5-fold 3–23</div></div>'
    return potd + cards + footer

def build_likely_tab():
    hdr = (
        '<div class="g8-s" style="margin-bottom:8px">Odds updated Sun 6 Dec, 20:00</div>'
        '<div class="g8-c g8-hi">'
        '<div class="g8-t"><span class="g8-b">Pick of the day</span><span class="g8-p">67%</span></div>'
        '<div class="g8-s">9 wins in a row · record 30–8</div>'
        '<div class="g8-f" style="margin-top:4px">Sevilla v Málaga</div>'
        '<div class="g8-s">Football · La Liga - Spain · Mon 7 Dec, 20:00</div>'
        '<div class="g8-bx"><span>Full time result: <strong>Sevilla</strong></span><strong class="g8-g">1.50</strong></div>'
        '<div class="g8-s">Best <strong>1.50</strong> at 1xBet · fair odds 1.49 · EV <strong class="g8-g">+0.6%</strong></div>'
        '<div class="g8-s">Kelly stake <strong>2.80</strong> (0.3% of bankroll) · Locked before kick-off, every day.</div>'
        '<div class="g8-s" style="margin-top:6px"><a href="#lh" onclick="g8G(\\'bets\\',document.querySelectorAll(\\'#g8-root .g8-tb\\')[7]);return false" class="g8-g">See pick history</a> · <a href="#lm" onclick="g8G(\\'ai\\',document.querySelectorAll(\\'#g8-root .g8-tb\\')[3]);return false" class="g8-g">Model accuracy</a></div>'
        '</div>'
        '<div class="g8-c" style="cursor:pointer;display:flex;justify-content:space-between;align-items:center" onclick="g8G(\\'picks\\',document.querySelectorAll(\\'#g8-root .g8-tb\\')[1])">'
        '<span class="g8-s" style="color:#e6f4f1"><strong>Today\\'s accas</strong> · Daily Double, Treble, 4-fold and 5-fold from the model\\'s likely results</span><span>›</span>'
        '</div>'
        '<div style="display:flex;gap:8px;flex-wrap:wrap;margin:10px 0">'
        '<button class="g8-bt on" id="lk-f60" onclick="g8LkFilter(60,this)">Confidence above 60%</button>'
        '<button class="g8-bt" id="lk-fall" onclick="g8LkFilter(0,this)">Confidence below no limit</button>'
        '</div>'
        '<div class="g8-s" style="margin-bottom:10px">Chances come from sharp bookmaker odds, which already price in team strength, form, history, injuries and line-ups. Likely isn\\'t certain: an 80% pick still loses 1 time in 5.</div>'
    )
    rows = [
        ("Bayern Munich v Slavia Praha", "Football · UEFA Champions League · Tue 8 Dec, 20:00", 87, "Full time result: Bayern Munich", "1.15", 1.20, "GTbets", "EV +4.1%", True),
        ("Villarreal v Sabah FK", "Football · UEFA Champions League · Tue 8 Dec, 17:45", 84, "Full time result: Villarreal", "1.19", 1.19, "1xBet", "EV −0.4%", False),
        ("Sevilla v Málaga", "Football · La Liga - Spain · Mon 7 Dec, 20:00", 67, "Full time result: Sevilla", "1.50", 1.50, "1xBet", "EV −0.2%", False),
        ("AS Roma v Sporting Lisbon", "Football · UEFA Champions League · Tue 8 Dec, 20:00", 66, "Full time result: AS Roma", "1.51", 1.53, "1xBet", "EV +1.1%", False),
        ("Liverpool v Porto", "Football · UEFA Champions League · Wed 9 Dec, 20:00", 66, "Full time result: Liverpool", "1.52", 1.54, "1xBet", "EV +1.0%", False),
        ("Birmingham City v Watford", "Football · Championship · Tue 8 Dec, 20:00", 65, "Full time result: Birmingham City", "1.54", 1.54, "LeoVegas (SE)", "EV +0.2%", False),
        ("Hibernian v Rangers", "Football · Premiership - Scotland · Mon 7 Dec, 20:00", 62, "Full time result: Rangers", "1.60", 1.61, "Coral", "EV +0.5%", False),
    ]
    cards = "".join(
        '<div class="g8-c g8-lkc" data-cf="' + str(pr) + '">'
        '<div class="g8-t"><div><div class="g8-f">' + m + '</div><div class="g8-s">' + meta + '</div></div><span class="g8-p">' + str(pr) + '%</span></div>'
        '<div class="g8-bx"><span>' + pick + '</span><strong class="g8-g">' + f"{best:.2f}" + '</strong></div>'
        '<div class="g8-t"><span class="g8-s">Fair odds ' + fair + ' · best <strong class="g8-g">' + f"{best:.2f}" + '</strong> at ' + book + ' (' + ev + ') ' + ('<span class="g8-b">Value</span>' if is_val else '') + '</span>'
        '<button class="g8-bt" onclick="g8Add(\\'' + m + '\\',\\'' + pick + '\\',' + str(best) + ')">Add to acca</button></div>'
        '</div>'
        for m, meta, pr, pick, fair, best, book, ev, is_val in rows
    )
    js_fn = "<script>function g8LkFilter(minC,el){document.querySelectorAll('#p-likely .g8-bt').forEach(b=>b.classList.remove('on'));if(el)el.classList.add('on');document.querySelectorAll('#p-likely .g8-lkc').forEach(c=>c.style.display=Number(c.dataset.cf)>=minC?'block':'none');}</script>"
    return hdr + cards + js_fn
'''

s_i = src.index("def build_picks_tab():")
e_i = src.index("def render_ui():")
fixed = src[:s_i] + clean_builders + "\n" + src[e_i:]
ast.parse(fixed)
p.write_text(fixed, encoding="utf-8")
print("GEM_TABS_SYNTAX_FIXED_OK")
