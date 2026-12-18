import ast, pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8-sig")

today_leagues_block = '''UPDATED = "Tue 08 Dec 2026, 07:30 GMT"

LEAGUES = {
    "EFL Championship": [
        {"match": "Blackburn Rovers v Norwich City", "h": "Blackburn Rovers", "a": "Norwich City", "ko": "19:45", "mk": "Norwich City", "od": 2.10, "pr": 52, "ev": 4.2, "p1": 31, "px": 27, "p2": 42, "o1": 3.20, "ox": 3.60, "o2": 2.10, "o15": [76, 1.31], "o25": [54, 1.85], "btts": 58},
        {"match": "Millwall v Sheffield United", "h": "Millwall", "a": "Sheffield United", "ko": "19:45", "mk": "Under 2.5 Goals", "od": 1.82, "pr": 58, "ev": 3.1, "p1": 39, "px": 29, "p2": 32, "o1": 2.40, "ox": 3.40, "o2": 2.80, "o15": [68, 1.44], "o25": [42, 2.10], "btts": 46},
        {"match": "QPR v Wolverhampton Wanderers", "h": "QPR", "a": "Wolverhampton Wanderers", "ko": "19:45", "mk": "Wolverhampton Wanderers", "od": 2.15, "pr": 50, "ev": 3.8, "p1": 28, "px": 26, "p2": 46, "o1": 3.10, "ox": 3.40, "o2": 2.15, "o15": [78, 1.28], "o25": [55, 1.82], "btts": 57},
        {"match": "Swansea City v Bolton Wanderers", "h": "Swansea City", "a": "Bolton Wanderers", "ko": "19:45", "mk": "Swansea City", "od": 1.70, "pr": 61, "ev": 2.9, "p1": 58, "px": 23, "p2": 19, "o1": 1.70, "ox": 4.00, "o2": 4.33, "o15": [77, 1.30], "o25": [53, 1.88], "btts": 52},
        {"match": "West Bromwich Albion v Cardiff City", "h": "West Bromwich Albion", "a": "Cardiff City", "ko": "19:45", "mk": "West Bromwich Albion", "od": 1.67, "pr": 63, "ev": 3.4, "p1": 59, "px": 24, "p2": 17, "o1": 1.67, "ox": 4.20, "o2": 4.50, "o15": [75, 1.33], "o25": [51, 1.95], "btts": 49},
        {"match": "Wrexham v Charlton Athletic", "h": "Wrexham", "a": "Charlton Athletic", "ko": "19:45", "mk": "Wrexham", "od": 1.73, "pr": 60, "ev": 2.6, "p1": 58, "px": 24, "p2": 18, "o1": 1.73, "ox": 3.60, "o2": 4.60, "o15": [74, 1.35], "o25": [49, 2.02], "btts": 48},
        {"match": "Birmingham City v Watford", "h": "Birmingham City", "a": "Watford", "ko": "20:00", "mk": "Birmingham City", "od": 1.50, "pr": 68, "ev": 2.4, "p1": 64, "px": 22, "p2": 14, "o1": 1.50, "ox": 4.33, "o2": 5.75, "o15": [79, 1.26], "o25": [56, 1.78], "btts": 51},
        {"match": "West Ham United v Middlesbrough", "h": "West Ham United", "a": "Middlesbrough", "ko": "20:00", "mk": "Middlesbrough (X2)", "od": 1.57, "pr": 66, "ev": 3.5, "p1": 36, "px": 28, "p2": 36, "o1": 2.30, "ox": 3.60, "o2": 2.80, "o15": [80, 1.25], "o25": [58, 1.72], "btts": 61},
    ],
    "National League": [
        {"match": "Boreham Wood v Sutton United", "h": "Boreham Wood", "a": "Sutton United", "ko": "19:00", "mk": "Boreham Wood", "od": 1.29, "pr": 79, "ev": 2.2, "p1": 78, "px": 15, "p2": 7, "o1": 1.29, "ox": 5.20, "o2": 9.00, "o15": [84, 1.19], "o25": [62, 1.61], "btts": 47},
        {"match": "Eastleigh v Hornchurch", "h": "Eastleigh", "a": "Hornchurch", "ko": "19:45", "mk": "Eastleigh", "od": 1.45, "pr": 72, "ev": 3.1, "p1": 70, "px": 18, "p2": 12, "o1": 1.45, "ox": 4.40, "o2": 6.50, "o15": [80, 1.25], "o25": [57, 1.75], "btts": 50},
        {"match": "Harrogate Town v Woking", "h": "Harrogate Town", "a": "Woking", "ko": "19:45", "mk": "Harrogate Town", "od": 1.50, "pr": 70, "ev": 2.8, "p1": 68, "px": 19, "p2": 13, "o1": 1.50, "ox": 4.20, "o2": 6.00, "o15": [81, 1.23], "o25": [59, 1.69], "btts": 53},
        {"match": "Southend United v Boston United", "h": "Southend United", "a": "Boston United", "ko": "19:45", "mk": "Southend United", "od": 1.40, "pr": 74, "ev": 2.5, "p1": 71, "px": 17, "p2": 12, "o1": 1.40, "ox": 4.50, "o2": 7.00, "o15": [82, 1.22], "o25": [60, 1.67], "btts": 49},
        {"match": "Aldershot Town v Altrincham", "h": "Aldershot Town", "a": "Altrincham", "ko": "19:45", "mk": "Aldershot Town", "od": 1.85, "pr": 57, "ev": 2.7, "p1": 55, "px": 24, "p2": 21, "o1": 1.85, "ox": 3.75, "o2": 3.80, "o15": [79, 1.26], "o25": [56, 1.78], "btts": 58},
        {"match": "Solihull Moors v Worthing", "h": "Solihull Moors", "a": "Worthing", "ko": "19:45", "mk": "Worthing", "od": 1.80, "pr": 59, "ev": 3.2, "p1": 23, "px": 22, "p2": 55, "o1": 3.90, "ox": 3.80, "o2": 1.80, "o15": [83, 1.20], "o25": [61, 1.64], "btts": 59},
    ],
}
'''

if "LEAGUES =" in src and "def flat():" in src:
    u_idx = src.index("UPDATED =") if "UPDATED =" in src else src.index("LEAGUES =")
    f_idx = src.index("def flat():")
    src = src[:u_idx] + today_leagues_block + "\n" + src[f_idx:]

flat_fn = '''def flat():
    rows = []
    for lg, games in LEAGUES.items():
        for g in games:
            item = dict(g)
            item["league"] = lg
            rows.append(item)
    return rows
'''

if "def flat():" in src and "def _build_slate_payload" in src:
    f_start = src.index("def flat():")
    f_end = src.index("def _build_slate_payload")
    src = src[:f_start] + flat_fn + "\n" + src[f_end:]

top_tabs_fn = '''def _grouped_active_slate():
    updated_lbl, items = _get_active_slate()
    grouped = {}
    for x in items:
        grouped.setdefault(x.get("league") or "Global Slate", []).append(x)
    return updated_lbl, items, grouped

def build_matches_tab():
    q, dq = chr(39), chr(34)
    updated_lbl, items, grouped = _grouped_active_slate()
    out = [
        "<div class=" + dq + "g8-c" + dq + "><div class=" + dq + "g8-t" + dq + "><span class=" + dq + "g8-f" + dq + ">Today's Match Slate (" + str(len(items)) + ")</span><span class=" + dq + "g8-s" + dq + ">" + str(updated_lbl) + "</span></div></div>"
    ]
    for lg, rows in grouped.items():
        out.append("<div class=" + dq + "g8-lt" + dq + ">" + str(lg) + " (" + str(len(rows)) + ")</div>")
        for x in rows:
            m = str(x.get("match") or (str(x.get("h")) + " v " + str(x.get("a"))))
            ko = str(x.get("ko") or "19:45")
            mk = str(x.get("mk") or "Match Winner")
            od = float(x.get("od") or 1.50)
            p1, px, p2 = int(x.get("p1", 45)), int(x.get("px", 27)), int(x.get("p2", 28))
            out.append(
                "<div class=" + dq + "g8-c" + dq + ">"
                "<div class=" + dq + "g8-t" + dq + "><div><div class=" + dq + "g8-f" + dq + ">" + m + "</div><div class=" + dq + "g8-s" + dq + ">" + ko + " GMT · 1X2: " + str(p1) + "% / " + str(px) + "% / " + str(p2) + "%</div></div>"
                "<button class=" + dq + "g8-bt" + dq + " onclick=" + dq + "g8Add(" + q + m + q + "," + q + mk + q + "," + f"{od:.2f}" + ")" + dq + ">Add to acca</button></div>"
                "<div class=" + dq + "g8-bx" + dq + "><span>Lean: <strong>" + mk + "</strong></span><span class=" + dq + "g8-p" + dq + ">@" + f"{od:.2f}" + "</span></div>"
                "</div>"
            )
    return "".join(out)

def build_picks_tab():
    q, dq = chr(39), chr(34)
    updated_lbl, items, _ = _grouped_active_slate()
    ranked = sorted(items, key=lambda r: (float(r.get("ev", 0)), int(r.get("pr", 0))), reverse=True)
    out = [
        "<div class=" + dq + "g8-c" + dq + "><div class=" + dq + "g8-f" + dq + ">Today's Picks — Standalone Single Markets</div><div class=" + dq + "g8-s" + dq + " style=" + dq + "margin-top:4px" + dq + ">Updated " + str(updated_lbl) + " · Ranked by positive EV & model confidence</div></div>"
    ]
    for x in ranked:
        m = str(x.get("match"))
        lg = str(x.get("league"))
        ko = str(x.get("ko"))
        mk = str(x.get("mk"))
        od = float(x.get("od"))
        pr = int(x.get("pr", 60))
        ev = float(x.get("ev", 2.5))
        out.append(
            "<div class=" + dq + "g8-c" + dq + ">"
            "<div class=" + dq + "g8-t" + dq + "><div class=" + dq + "g8-f" + dq + ">" + m + "</div><span class=" + dq + "g8-b" + dq + ">" + str(pr) + "% · EV +" + f"{ev:.1f}" + "%</span></div>"
            "<div class=" + dq + "g8-s" + dq + ">" + lg + " · " + ko + " GMT</div>"
            "<div class=" + dq + "g8-bx" + dq + "><span><strong>" + mk + "</strong> @ " + f"{od:.2f}" + "</span>"
            "<div style=" + dq + "display:flex;gap:6px" + dq + "><button class=" + dq + "g8-bt" + dq + " onclick=" + dq + "g8Track(" + q + m + q + "," + q + mk + q + "," + f"{od:.2f}" + ")" + dq + ">Track bet</button>"
            "<button class=" + dq + "g8-bt" + dq + " onclick=" + dq + "g8Add(" + q + m + q + "," + q + mk + q + "," + f"{od:.2f}" + ")" + dq + ">Add to acca</button></div></div>"
            "</div>"
        )
    return "".join(out)

def build_likely_tab():
    q, dq = chr(39), chr(34)
    updated_lbl, items, _ = _grouped_active_slate()
    likely = sorted([x for x in items if int(x.get("pr", 0)) >= 58], key=lambda r: int(r.get("pr", 0)), reverse=True)
    out = [
        "<div class=" + dq + "g8-c" + dq + "><div class=" + dq + "g8-f" + dq + ">Most Likely Outcomes (>= 58% Model Confidence)</div><div class=" + dq + "g8-s" + dq + " style=" + dq + "margin-top:4px" + dq + ">Updated " + str(updated_lbl) + " · " + str(len(likely)) + " high-probability legs</div></div>"
    ]
    for x in likely:
        m = str(x.get("match"))
        lg = str(x.get("league"))
        ko = str(x.get("ko"))
        mk = str(x.get("mk"))
        od = float(x.get("od"))
        pr = int(x.get("pr", 60))
        out.append(
            "<div class=" + dq + "g8-c" + dq + ">"
            "<div class=" + dq + "g8-t" + dq + "><div><div class=" + dq + "g8-f" + dq + ">" + m + "</div><div class=" + dq + "g8-s" + dq + ">" + lg + " · " + ko + " GMT</div></div><span class=" + dq + "g8-p" + dq + ">" + str(pr) + "%</span></div>"
            "<div class=" + dq + "g8-bx" + dq + "><span><strong>" + mk + "</strong> @ " + f"{od:.2f}" + "</span>"
            "<button class=" + dq + "g8-bt" + dq + " onclick=" + dq + "g8Add(" + q + m + q + "," + q + mk + q + "," + f"{od:.2f}" + ")" + dq + ">Add to acca</button></div>"
            "</div>"
        )
    return "".join(out)
'''

if "def build_matches_tab():" in src and "def _get_active_slate():" in src:
    m_start = src.index("def build_matches_tab():")
    m_end = src.index("def _get_active_slate():")
    src = src[:m_start] + top_tabs_fn + "\n" + src[m_end:]

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("ALL_8_TABS_POPULATED_OK")
