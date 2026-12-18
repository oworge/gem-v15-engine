import ast

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

if '@app.route("/pro")' not in s:
    pro_route = """
@app.route("/pro")
def _gem_pro_card_view():
    import sqlite3, datetime
    picks = []
    try:
        c = sqlite3.connect(DB, timeout=10.0)
        c.row_factory = sqlite3.Row
        rows = c.execute("SELECT * FROM live_picks ORDER BY COALESCE(ev, 0) DESC LIMIT 100").fetchall()
        c.close()
        for r in rows:
            d = dict(r)
            lg = str(d.get("league") or d.get("competition") or "International")
            lg = lg.replace("Belgium \\u00b7 ", "").replace("[England] 2026 27 Scottish Championship", "[Scotland] Scottish Championship").replace("[International] League Phase", "UEFA Europa Conference League")
            picks.append({
                "fixture": d.get("fixture") or d.get("match") or "TBD",
                "league": lg,
                "ko": str(d.get("ko_display") or d.get("ko") or "Thu 17 Dec, 20:00"),
                "market": str(d.get("market") or "Match Win"),
                "odds": float(d.get("odds") or 1.50),
                "prob": float(d.get("prob") or d.get("model_prob") or 65.0),
                "ev": float(d.get("ev") or 0.0),
            })
    except Exception:
        pass

    potd = max(picks, key=lambda x: x["ev"], default=None)
    enhanced = max([p for p in picks if p != potd], key=lambda x: x["prob"], default=potd)

    def build_acca(n, sort_key):
        seen, out = set(), []
        for p in sorted(picks, key=sort_key, reverse=True):
            if p["fixture"] not in seen:
                seen.add(p["fixture"])
                out.append(p)
            if len(out) == n:
                break
        comb_odds, joint_prob = 1.0, 1.0
        for x in out:
            comb_odds *= x["odds"]
            joint_prob *= (x["prob"] / 100.0)
        return out, round(comb_odds, 2), round(joint_prob * 100, 1)

    double_legs, d_odds, d_prob = build_acca(2, lambda x: x["prob"])
    treble_legs, t_odds, t_prob = build_acca(3, lambda x: x["prob"] * 0.7 + x["ev"] * 3)
    four_legs, f4_odds, f4_prob = build_acca(4, lambda x: x["ev"])
    five_legs, f5_odds, f5_prob = build_acca(5, lambda x: x["prob"])

    def hero_html(title, badge, p, accent):
        if not p:
            return '<div class="card hero"><div class="tag">' + title + '</div><p class="muted">No picks loaded yet.</p></div>'
        fair = round(100.0 / max(p["prob"], 1.0), 2)
        kelly = round(max(0.0, ((p["odds"] * (p["prob"] / 100.0) - 1) / max(p["odds"] - 1, 0.01)) * 0.25 * 100), 1)
        return (
            '<div class="card hero">'
            '<div class="hero-top"><span class="tag" style="color:' + accent + '">' + title + '</span>'
            '<span class="pct" style="color:' + accent + '">' + f'{p["prob"]:.0f}%</span></div>'
            '<div class="sub">' + badge + '</div>'
            '<h3 class="fix">' + p["fixture"] + '</h3>'
            '<div class="meta">Football &middot; ' + p["league"] + ' &middot; ' + p["ko"] + '</div>'
            '<div class="mkt">' + p["market"] + '</div>'
            '<div class="odds-line">Best <b>' + f'{p["odds"]:.2f}' + '</b> &middot; fair odds ' + f'{fair:.2f}' + ' &middot; <span class="ev">EV ' + f'{p["ev"]:+.1f}%</span></div>'
            '<div class="meta">Quarter-Kelly stake <b>' + f'{kelly:.1f}%</b> of bankroll</div>'
            '</div>'
        )

    def acca_html(title, legs, odds, prob):
        rows = "".join([
            '<div class="leg"><div class="leg-top"><span class="leg-name">' + l["fixture"] + ' &middot; <span class="muted">' + l["market"] + '</span></span>'
            '<span class="leg-nums"><b>' + f'{l["odds"]:.2f}' + '</b> <span class="pill">' + f'{l["prob"]:.0f}%</span></span></div>'
            '<div class="leg-meta">' + l["league"] + ' &middot; ' + l["ko"] + '</div></div>'
            for l in legs
        ])
        return (
            '<div class="card acca"><div class="acca-head"><span class="acca-title">' + title + '</span>'
            '<span class="acca-odds">' + f'{odds:.2f}' + '</span></div>' + rows +
            '<div class="acca-foot">Acca odds <b>' + f'{odds:.2f}' + '</b> &middot; model gives it a <b>' + f'{prob:.0f}%</b> chance</div></div>'
        )

    now_str = datetime.datetime.utcnow().strftime("Thu %d %b, %H:%M")
    css = ":root{--bg:#0b0f19;--card:#111827;--bd:#1f2937;--tx:#f8fafc;--mu:#94a3b8;--ac:#10b981;--bl:#38bdf8}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font-family:Inter,system-ui,sans-serif;padding:0 16px 40px}.wrap{max-width:1180px;margin:0 auto}.nav{display:flex;gap:8px;align-items:center;padding:14px 0;border-bottom:1px solid var(--bd);flex-wrap:wrap}.nav a{color:var(--mu);text-decoration:none;font-size:13px;font-weight:600;padding:6px 11px;border-radius:8px}.nav a.active,.nav a:hover{background:#1e293b;color:var(--tx)}.stamp{margin-left:auto;font-size:12px;color:var(--mu)}h1{font-size:24px;margin:20px 0 14px}h2{font-size:17px;margin:26px 0 12px}.grid-2{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:14px}.card{background:var(--card);border:1px solid var(--bd);border-radius:14px;padding:16px}.hero-top,.acca-head,.leg-top{display:flex;justify-content:space-between;align-items:center}.tag{font-size:12px;font-weight:800;text-transform:uppercase}.pct{font-size:28px;font-weight:800}.sub,.meta,.leg-meta,.acca-foot,.muted{font-size:12px;color:var(--mu)}.fix{margin:6px 0 4px;font-size:18px}.mkt{margin:10px 0 6px;font-size:14px;font-weight:700}.ev{color:var(--ac);font-weight:700}.acca-head{padding-bottom:10px;border-bottom:1px solid var(--bd);margin-bottom:8px}.acca-odds{font-size:18px;font-weight:800;color:var(--bl)}.leg{padding:8px 0;border-bottom:1px solid rgba(31,41,55,.65)}.pill{background:#1e293b;color:var(--ac);padding:2px 6px;border-radius:6px;font-size:11px;font-weight:700;margin-left:4px}.acca-foot{margin-top:10px;padding-top:10px;border-top:1px solid var(--bd)}.foot{margin-top:28px;font-size:11px;color:var(--mu);text-align:center}"
    return (
        '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>GEM V15 — Today</title><style>' + css + '</style></head><body><div class="wrap">'
        '<div class="nav"><a href="/pro" class="active">Today&#39;s picks</a><a href="/">Classic Board</a><a href="/pro#accas">Accumulator</a>'
        '<span class="stamp">Updated ' + now_str + ' UTC &middot; ' + str(len(picks)) + ' live picks</span></div>'
        '<h1>Today&#39;s picks</h1><div class="grid-2">'
        + hero_html("Pick of the day", "Top +EV selection &middot; Standalone", potd, "#10b981")
        + hero_html("Enhanced Pick of the Day", "Highest model probability", enhanced, "#38bdf8")
        + '</div><h2 id="accas">Today&#39;s accas</h2><div class="grid-2">'
        + acca_html("Daily Double", double_legs, d_odds, d_prob)
        + acca_html("Treble", treble_legs, t_odds, t_prob)
        + acca_html("4-fold", four_legs, f4_odds, f4_prob)
        + acca_html("5-fold", five_legs, f5_odds, f5_prob)
        + '</div><div class="foot">18+ only &middot; GambleAware &middot; GamCare 0808 8020 133</div></div></body></html>'
    )
"""
    if 'if __name__ == "__main__":' in s:
        s = s.replace('if __name__ == "__main__":', pro_route + '\n\nif __name__ == "__main__":', 1)
    else:
        s = s + "\n\n" + pro_route

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] /pro injected into app.py & syntax-verified!")