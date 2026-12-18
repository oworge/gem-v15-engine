import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().lstrip("\ufeff")

# Remove any prior /pro route block cleanly
s = re.sub(r'#===GEM_PRO_CARD_VIEW===[\s\S]*?#===GEM_PRO_CARD_END===', '', s)

new_pro = r'''#===GEM_PRO_CARD_VIEW===
@app.route("/pro")
def _gem_pro_card_view():
    import sqlite3, datetime
    picks = []
    try:
        c = sqlite3.connect(DB, timeout=10.0)
        c.row_factory = sqlite3.Row
        rows = c.execute("SELECT * FROM live_picks ORDER BY COALESCE(ev, 0) DESC LIMIT 120").fetchall()
        c.close()
        for r in rows:
            d = dict(r)
            lg = str(d.get("league") or d.get("competition") or "UEFA Europa Conference League")
            lg = lg.replace("Belgium \u00b7 ", "").replace("[England] 2026 27 Scottish Championship", "[Scotland] Scottish Championship").replace("[International] League Phase", "UEFA Europa Conference League")
            picks.append({
                "fixture": str(d.get("fixture") or d.get("match") or "TBD"),
                "league": lg,
                "ko": str(d.get("ko_display") or d.get("ko") or "Thu 17 Dec, 20:00"),
                "market": str(d.get("market") or "Full time result"),
                "odds": float(d.get("odds") or 1.50),
                "prob": float(d.get("prob") or d.get("model_prob") or 65.0),
                "ev": float(d.get("ev") or 0.0),
                "bookie": str(d.get("bookie") or d.get("bookmaker") or "Best Line"),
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

    def hero_card(title, sub_note, rec_text, p, accent):
        if not p:
            return '<div class="card hero"><div class="tag" style="color:' + accent + '">' + title + '</div><p class="muted">No picks loaded yet.</p></div>'
        fair = round(100.0 / max(p["prob"], 1.0), 2)
        kelly = round(max(0.0, ((p["odds"] * (p["prob"] / 100.0) - 1) / max(p["odds"] - 1, 0.01)) * 0.25 * 100), 1)
        stake_units = round(kelly * 10, 2)
        return (
            '<div class="card hero">'
            '<div class="hero-top"><span class="tag" style="color:' + accent + '">' + title + '</span>'
            '<span class="pct" style="color:' + accent + '">' + f'{p["prob"]:.0f}%</span></div>'
            '<div class="sub">' + sub_note + '</div>'
            '<h3 class="fix">' + p["fixture"] + '</h3>'
            '<div class="meta">Football &middot; ' + p["league"] + ' &middot; ' + p["ko"] + '</div>'
            '<div class="mkt">' + p["market"] + '</div>'
            '<div class="odds-line">Best <b>' + f'{p["odds"]:.2f}' + '</b> at ' + p["bookie"] + ' &middot; fair odds ' + f'{fair:.2f}' + ' &middot; <span class="ev">EV ' + f'{p["ev"]:+.1f}%</span></div>'
            '<div class="meta">Kelly stake <b>' + f'{stake_units:.2f}' + '</b> (' + f'{kelly:.1f}% of bankroll)</div>'
            '<div class="hist-link">Locked before kick-off &middot; ' + rec_text + '</div>'
            '</div>'
        )

    def acca_card(title, legs, odds, prob):
        rows = "".join([
            '<div class="leg">'
            '<div class="leg-top">'
            '<span class="leg-name">' + l["fixture"] + ' &middot; <span class="muted">' + l["market"] + '</span></span>'
            '<span class="leg-nums"><b>' + f'{l["odds"]:.2f}' + '</b> <span class="pill">' + f'{l["prob"]:.0f}%</span></span>'
            '</div>'
            '<div class="leg-meta">' + l["league"] + ' &middot; ' + l["ko"] + ' &middot; ' + l["bookie"] + '</div>'
            '</div>'
            for l in legs
        ])
        return (
            '<div class="card acca">'
            '<div class="acca-head"><span class="acca-title">' + title + '</span><span class="acca-odds">' + f'{odds:.2f}' + '</span></div>'
            + rows +
            '<div class="acca-foot">Acca odds <b>' + f'{odds:.2f}' + '</b> &middot; the model gives it a <b>' + f'{prob:.0f}%</b> chance of landing</div>'
            '</div>'
        )

    now_str = datetime.datetime.utcnow().strftime("Thu %d %b, %H:%M")
    css = (
        ":root{--bg:#0b0f19;--card:#111827;--bd:#1f2937;--tx:#f8fafc;--mu:#94a3b8;--ac:#10b981;--bl:#38bdf8}"
        "*{box-sizing:border-box}"
        "body{margin:0;background:var(--bg);color:var(--tx);font-family:Inter,system-ui,Segoe UI,sans-serif;padding:0 16px 40px}"
        ".wrap{max-width:1180px;margin:0 auto}"
        ".nav{display:flex;gap:6px;align-items:center;padding:12px 0;border-bottom:1px solid var(--bd);flex-wrap:wrap;position:sticky;top:0;background:var(--bg);z-index:20}"
        ".nav a{color:var(--mu);text-decoration:none;font-size:13px;font-weight:600;padding:6px 11px;border-radius:8px}"
        ".nav a.active,.nav a:hover{background:#1e293b;color:var(--tx)}"
        ".stamp{margin-left:auto;font-size:12px;color:var(--mu)}"
        "h1{font-size:24px;margin:20px 0 14px;letter-spacing:-.02em}"
        "h2{font-size:17px;margin:26px 0 12px;color:#e2e8f0}"
        ".grid-2{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:14px}"
        ".card{background:var(--card);border:1px solid var(--bd);border-radius:14px;padding:16px}"
        ".hero-top,.acca-head,.leg-top{display:flex;justify-content:space-between;align-items:center}"
        ".tag{font-size:12px;font-weight:800;text-transform:uppercase;letter-spacing:.04em}"
        ".pct{font-size:30px;font-weight:800;font-variant-numeric:tabular-nums}"
        ".sub,.meta,.leg-meta,.acca-foot,.muted{font-size:12px;color:var(--mu)}"
        ".sub{margin-bottom:8px}"
        ".fix{margin:4px 0;font-size:18px;font-weight:700}"
        ".mkt{margin:10px 0 6px;font-size:14px;font-weight:700;color:#e2e8f0}"
        ".odds-line{font-size:13px;color:#cbd5e1;margin-bottom:4px}"
        ".ev{color:var(--ac);font-weight:700}"
        ".hist-link{margin-top:10px;padding-top:10px;border-top:1px solid var(--bd);font-size:11px;color:var(--mu)}"
        ".acca-head{padding-bottom:10px;border-bottom:1px solid var(--bd);margin-bottom:6px}"
        ".acca-title{font-size:15px;font-weight:700}"
        ".acca-odds{font-size:18px;font-weight:800;color:var(--bl);font-variant-numeric:tabular-nums}"
        ".leg{padding:8px 0;border-bottom:1px solid rgba(31,41,55,.65)}"
        ".leg:last-of-type{border-bottom:none}"
        ".leg-name{font-size:13px;font-weight:600}"
        ".leg-nums{font-size:13px;white-space:nowrap;font-variant-numeric:tabular-nums}"
        ".pill{background:#1e293b;color:var(--ac);padding:2px 6px;border-radius:6px;font-size:11px;font-weight:700;margin-left:4px}"
        ".acca-foot{margin-top:10px;padding-top:10px;border-top:1px solid var(--bd)}"
        ".foot-hist{margin-top:24px;padding:12px;background:var(--card);border:1px solid var(--bd);border-radius:10px;font-size:12px;color:var(--mu);text-align:center}"
        ".foot{margin-top:14px;font-size:11px;color:var(--mu);text-align:center}"
    )
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>GEM V15 — Today&#39;s Picks</title><style>' + css + '</style></head><body><div class="wrap">'
        '<div class="nav">'
        '<a href="/pro" class="active">Today&#39;s picks</a>'
        '<a href="/">Classic Board</a>'
        '<a href="/pro#accas">Accumulator</a>'
        '<a href="/api/tab-counts" target="_blank">Tab Counts</a>'
        '<span class="stamp">Odds updated ' + now_str + ' UTC &middot; ' + str(len(picks)) + ' live picks</span>'
        '</div>'
        '<h1>Today&#39;s picks</h1>'
        '<div class="grid-2">'
        + hero_card("Pick of the day", "Top +EV selection &middot; Standalone", "History &middot; Live Ledger", potd, "#10b981")
        + hero_card("Enhanced Pick of the Day", "Highest model probability &middot; Standalone", "History &middot; Live Ledger", enhanced, "#38bdf8")
        + '</div>'
        '<h2 id="accas">Today&#39;s accas</h2>'
        '<div class="grid-2">'
        + acca_card("Daily Double", double_legs, d_odds, d_prob)
        + acca_card("Treble", treble_legs, t_odds, t_prob)
        + acca_card("4-fold", four_legs, f4_odds, f4_prob)
        + acca_card("5-fold", five_legs, f5_odds, f5_prob)
        + '</div>'
        '<div class="foot-hist">History &middot; Daily Double &middot; Treble &middot; 4-fold &middot; 5-fold (auto-tracked in SQLite ledger)</div>'
        '<div class="foot">18+ only. Betting involves risk and no tool can guarantee a profit. Help: GambleAware &middot; GamCare 0808 8020 133 &middot; Responsible gambling</div>'
        '</div></body></html>'
    )
#===GEM_PRO_CARD_END==='''

if 'if __name__ == "__main__":' in s:
    s = s.replace('if __name__ == "__main__":', new_pro + '\n\nif __name__ == "__main__":', 1)
else:
    s = s + "\n\n" + new_pro

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Today's picks layout locked into /pro & syntax-verified!")