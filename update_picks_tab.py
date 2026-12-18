import pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8")

picks_fn = '''def build_picks_tab():
    potd = """
    <div class="g8-c g8-hi">
      <div class="g8-t"><span class="g8-b">Pick of the day</span><span class="g8-p">67%</span></div>
      <div class="g8-s">9 wins in a row · record 30–8</div>
      <div class="g8-f" style="margin-top:4px">Sevilla v Málaga</div>
      <div class="g8-s">Football · La Liga - Spain · Mon 7 Dec, 20:00</div>
      <div class="g8-bx"><span>Full time result: <strong>Sevilla</strong></span><strong class="g8-g">1.50</strong></div>
      <div class="g8-s">Best <strong>1.50</strong> at 1xBet · fair odds 1.49 · EV <strong class="g8-g">+0.6%</strong></div>
      <div class="g8-s">Kelly stake <strong>2.80</strong> (0.3% of bankroll) · Locked before kick-off, every day.</div>
      <div class="g8-s" style="margin-top:6px"><a href="#h1" onclick="g8G('bets',document.querySelectorAll('#g8-root .g8-tb')[7]);return false" class="g8-g">See pick history</a> · <a href="#m1" onclick="g8G('ai',document.querySelectorAll('#g8-root .g8-tb')[3]);return false" class="g8-g">Model accuracy</a> · History · record 30–8 · +6.68 units</div>
    </div>
    <div class="g8-c">
      <div class="g8-t"><span class="g8-b" style="color:#fbbf24;background:rgba(245,158,11,.15)">Enhanced Pick of the Day</span><span class="g8-s">08:15 GMT</span></div>
      <div class="g8-f" style="margin-top:4px">Today's arrives at 8:15am, on the morning's odds</div>
      <div class="g8-s">Record 25–7 · <a href="#eh" onclick="g8G('bets',document.querySelectorAll('#g8-root .g8-tb')[7]);return false" class="g8-g">See its past results</a> · History · record 25–7 · +5.69 units</div>
    </div>
    <div class="g8-lt">Today's accas</div>
    """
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
        f'<div class="g8-c"><div class="g8-t"><div class="g8-f">{title}</div><span class="g8-p">{odds}</span></div>'
        + "".join(
            f'<div class="g8-r" style="padding:6px 0;border-bottom:1px solid #14332e"><div><strong>{sel}</strong><div class="g8-s">{meta}</div></div><div style="text-align:right"><strong class="g8-g">{od}</strong><div class="g8-s">{pr}</div></div></div>'
            for sel, od, pr, meta in legs
        )
        + f'<div class="g8-bx" style="margin-top:8px"><span>Acca odds <strong>{odds}</strong> · the model gives it a <strong>{prob}</strong> chance of landing</span><button class="g8-bt" onclick="g8LoadAcca(\'{title}\',{odds})">Load</button></div></div>'
        for title, odds, prob, legs in accas
    )
    footer = '<div class="g8-c"><div class="g8-s"><strong>History</strong> · Daily Double 22–9 · Treble 10–21 · 4-fold 8–22 · 5-fold 3–23</div></div>'
    return potd + cards + footer
'''

if "def build_picks_tab():" in src:
    s_i = src.index("def build_picks_tab():")
    e_i = src.index("def render_ui():")
    src = src[:s_i] + picks_fn + "\n" + src[e_i:]
else:
    e_i = src.index("def render_ui():")
    src = src[:e_i] + picks_fn + "\n" + src[e_i:]

old_line = '    p_tab = f\'<div class="g8-c"><div class="g8-t"><div class="g8-f">Daily 3-Fold Treble</div><span class="g8-b">Odds {comb:.2f}</span></div>\' + "".join(f\'<div class="g8-r"><span>{x["match"]} — <strong>{x["pick"]}</strong></span><strong class="g8-g">{x["odds"]:.2f}</strong></div>\' for x in top3) + f\'<div class="g8-s" style="margin-top:8px">£1.50 Kelly Return: £{1.5*comb:.2f}</div></div>\''
if old_line in src:
    src = src.replace(old_line, "    p_tab = build_picks_tab()")

p.write_text(src, encoding="utf-8")
print("PICKS_TAB_UPDATED_OK")
