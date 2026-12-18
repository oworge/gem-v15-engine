import ast, pathlib, re, shutil

p = pathlib.Path("app.py")
shutil.copy2(p, "app.py.bak_header_a3a0f7")
txt = p.read_text("utf-8-sig")

new_tabs_html = """<div id="tabs" class="mint-nav">
  <button class="pill" data-m="matches"><span class="nav-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg></span><span>Matches</span></button>
  <button class="pill" data-m="todays_picks"><span class="nav-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg></span><span>Today's picks</span></button>
  <button class="pill" data-m="likely"><span class="nav-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M7 11v10H4a1 1 0 0 1-1-1v-8a1 1 0 0 1 1-1h3zm0 0 4.5-7.5A2 2 0 0 1 15 4.5V9h4.5a2 2 0 0 1 1.96 2.4l-1.2 6A2 2 0 0 1 18.3 19H7"/></svg></span><span>Likely</span></button>
  <button class="pill" data-m="ai_predictions"><span class="nav-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 3l1.9 4.6L18.5 9.5l-4.6 1.9L12 16l-1.9-4.6L5.5 9.5l4.6-1.9L12 3z"/><path d="M19 15l.9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9L19 15z"/></svg></span><span>AI predictions</span></button>
  <button class="pill" data-m="value"><span class="nav-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/></svg></span><span>Value</span></button>
  <button class="pill" data-m="arbs"><span class="nav-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="17 1 21 5 17 9"/><path d="M3 11V9a4 4 0 0 1 4-4h14"/><polyline points="7 23 3 19 7 15"/><path d="M21 13v2a4 4 0 0 1-4 4H3"/></svg></span><span>Arbs</span></button>
  <button class="pill" data-m="accumulator"><span class="nav-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><circle cx="4" cy="6" r="1"/><circle cx="4" cy="12" r="1"/><circle cx="4" cy="18" r="1"/></svg></span><span>Accumulator</span></button>
  <button class="pill" data-m="bets"><span class="nav-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 2h12v20l-3-2-3 2-3-2-3 2V2z"/><line x1="9" y1="7" x2="15" y2="7"/><line x1="9" y1="11" x2="15" y2="11"/></svg></span><span>Bets</span></button>
</div>"""

mint_css = """
#tabs.mint-nav{display:flex!important;flex-wrap:wrap;align-items:center;gap:6px;background:#7ce09e!important;border:1px solid #5ac982!important;border-radius:10px;padding:6px 10px!important;margin-bottom:12px!important;overflow-x:auto}
#tabs.mint-nav .pill{display:inline-flex!important;align-items:center;gap:6px;background:transparent!important;color:#0f291e!important;border:1px solid transparent!important;border-radius:8px!important;padding:7px 12px!important;font-size:13px!important;font-weight:600!important;white-space:nowrap;cursor:pointer}
#tabs.mint-nav .pill:hover{background:rgba(15,41,30,0.08)!important}
#tabs.mint-nav .pill.on{background:#52be7a!important;color:#081f15!important;border:1px solid #2b7a4b!important;font-weight:800!important;box-shadow:inset 0 1px 0 rgba(255,255,255,0.25)}
#tabs.mint-nav .nav-ico{display:inline-flex;width:15px;height:15px;flex:0 0 15px}
#tabs.mint-nav .nav-ico svg{width:15px;height:15px;stroke:currentColor}
"""

m = re.search(r'<div[^>]*id=["\']tabs["\'][^>]*>[\s\S]*?</div>', txt)
assert m, "Could not locate #tabs container in app.py"
txt = txt[:m.start()] + new_tabs_html + txt[m.end():]

if "mint-nav" not in txt and "</style>" in txt:
    txt = txt.replace("</style>", mint_css + "\n</style>", 1)

# Default initial mode to matches or todays_picks cleanly
txt = txt.replace('let mode = "todays_picks";', 'let mode = "matches";', 1)

p.write_text(txt, "utf-8")
ast.parse(p.read_text("utf-8"))
print("MINT_HEADER_A3A0F7_OK")
