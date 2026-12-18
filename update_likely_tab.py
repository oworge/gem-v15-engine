import pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8")

likely_fn = '''def build_likely_tab():
    hdr = """
    <div class="g8-s" style="margin-bottom:8px">Odds updated Sun 6 Dec, 20:00</div>
    <div class="g8-c g8-hi">
      <div class="g8-t"><span class="g8-b">Pick of the day</span><span class="g8-p">67%</span></div>
      <div class="g8-s">9 wins in a row · record 30–8</div>
      <div class="g8-f" style="margin-top:4px">Sevilla v Málaga</div>
      <div class="g8-s">Football · La Liga - Spain · Mon 7 Dec, 20:00</div>
      <div class="g8-bx"><span>Full time result: <strong>Sevilla</strong></span><strong class="g8-g">1.50</strong></div>
      <div class="g8-s">Best <strong>1.50</strong> at 1xBet · fair odds 1.49 · EV <strong class="g8-g">+0.6%</strong></div>
      <div class="g8-s">Kelly stake <strong>2.80</strong> (0.3% of bankroll) · Locked before kick-off, every day.</div>
      <div class="g8-s" style="margin-top:6px"><a href="#lh" onclick="g8G('bets',document.querySelectorAll('#g8-root .g8-tb')[7]);return false" class="g8-g">See pick history</a> · <a href="#lm" onclick="g8G('ai',document.querySelectorAll('#g8-root .g8-tb')[3]);return false" class="g8-g">Model accuracy</a></div>
    </div>
    <div class="g8-c" style="cursor:pointer;display:flex;justify-content:space-between;align-items:center" onclick="g8G('picks',document.querySelectorAll('#g8-root .g8-tb')[1])">
      <span class="g8-s" style="color:#e6f4f1"><strong>Today's accas</strong> · Daily Double, Treble, 4-fold and 5-fold from the model's likely results</span><span>›</span>
    </div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;margin:10px 0">
      <button class="g8-bt on" id="lk-f60" onclick="g8LkFilter(60,this)">Confidence above 60%</button>
      <button class="g8-bt" id="lk-fall" onclick="g8LkFilter(0,this)">Confidence below no limit</button>
    </div>
    <div class="g8-s" style="margin-bottom:10px">Chances come from sharp bookmaker odds, which already price in team strength, form, history, injuries and line-ups. Likely isn't certain: an 80% pick still loses 1 time in 5.</div>
    """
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
        f'<div class="g8-c g8-lkc" data-cf="{pr}">'
        f'<div class="g8-t"><div><div class="g8-f">{m}</div><div class="g8-s">{meta}</div></div><span class="g8-p">{pr}%</span></div>'
        f'<div class="g8-bx"><span>{pick}</span><strong class="g8-g">{best:.2f}</strong></div>'
        f'<div class="g8-t"><span class="g8-s">Fair odds {fair} · best <strong class="g8-g">{best:.2f}</strong> at {book} ({ev}) {"<span class=\'g8-b\'>Value</span>" if is_val else ""}</span>'
        f'<button class="g8-bt" onclick="g8Add(\'{m}\',\'{pick}\',{best})">Add to acca</button></div>'
        f'</div>'
        for m, meta, pr, pick, fair, best, book, ev, is_val in rows
    )
    js_fn = "<script>function g8LkFilter(minC,el){document.querySelectorAll('#p-likely .g8-bt').forEach(b=>b.classList.remove('on'));if(el)el.classList.add('on');document.querySelectorAll('#p-likely .g8-lkc').forEach(c=>c.style.display=Number(c.dataset.cf)>=minC?'block':'none');}</script>"
    return hdr + cards + js_fn
'''

if "def build_likely_tab():" in src:
    s_i = src.index("def build_likely_tab():")
    e_i = src.index("def render_ui():")
    src = src[:s_i] + likely_fn + "\n" + src[e_i:]
else:
    e_i = src.index("def render_ui():")
    src = src[:e_i] + likely_fn + "\n" + src[e_i:]

old_l = '    l_tab = "".join(f\'<div class="g8-c"><div class="g8-t"><div class="g8-f">{x["match"]}</div><span class="g8-p">{x["prob"]}%</span></div><div class="g8-s">{x["league"]} · {x["pick"]} @ {x["odds"]:.2f}</div></div>\' for x in sorted(items,key=lambda r:-r["prob"]))'
if old_l in src:
    src = src.replace(old_l, "    l_tab = build_likely_tab()")

p.write_text(src, encoding="utf-8")
print("LIKELY_TAB_UPDATED_OK")
