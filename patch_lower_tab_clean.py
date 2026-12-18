from pathlib import Path

p2 = Path("part2_ui.py")
src = p2.read_text(encoding="utf-8")

# Add Lower Leagues tab button right after Value tab button if missing
val_btn = '<button class="tab" onclick="st(\'value\',this)">Value</button>'
lower_btn = '<button class="tab" onclick="st(\'lower\',this)">Lower Leagues</button>'
if val_btn in src and lower_btn not in src:
    src = src.replace(val_btn, val_btn + lower_btn, 1)

# Add clean pane containers + st() switcher + lower-league +EV renderer before </html>
ui_addon = """
<div id="pane-lower" class="tab-pane" style="display:none;padding:12px;">
  <h3>Lower League Priority (+EV)</h3>
  <div id="lower-league-body">Loading lower-league +EV picks...</div>
</div>
<script>
(function(){{
  var LOWER_LEAGUES = [
    "championship","league one","league two","national league",
    "2. bundesliga","3. liga","serie b","ligue 2","segunda",
    "laliga 2","eerste divisie","liga portugal 2","allsvenskan",
    "eliteserien","belgian pro","austrian bundesliga",
    "scottish championship","scottish league","superettan","obos-ligaen","challenge league"
  ];
  function isLowerLeague(name){{
    var s = String(name || "").toLowerCase();
    for (var i = 0; i < LOWER_LEAGUES.length; i++){{
      if (s.indexOf(LOWER_LEAGUES[i]) !== -1) return true;
    }}
    return false;
  }}
  function extractLowerEV(payload){{
    var out = [];
    var fixtures = (payload && Array.isArray(payload.fixtures)) ? payload.fixtures : [];
    for (var i = 0; i < fixtures.length; i++){{
      var fx = fixtures[i] || {{}};
      var lg = fx.league || fx.league_name || fx.competition || "";
      if (!isLowerLeague(lg)) continue;
      var mks = fx.markets || fx.picks || fx.scored_markets || [];
      if (Array.isArray(mks) && mks.length){{
        for (var j = 0; j < mks.length; j++){{
          var m = mks[j] || {{}};
          var ev = Number(m.ev != null ? m.ev : (fx.ev != null ? fx.ev : 0));
          if (ev > 0){{
            out.push({{
              date: fx.date || "",
              ko: fx.ko || fx.time || "",
              match: fx.match || ((fx.h || fx.home || "") + " v " + (fx.a || fx.away || "")),
              league: lg,
              mk: m.mk || m.market || m.pick || fx.mk || fx.market || "Value",
              od: Number(m.od != null ? m.od : (m.odds != null ? m.odds : (fx.od || fx.odds || 0))),
              pr: Number(m.pr != null ? m.pr : (m.prob != null ? m.prob : (fx.pr || fx.prob || 0))),
              ev: ev,
              kelly_pct: Number(m.kelly_pct != null ? m.kelly_pct : (fx.kelly_pct || 1))
            }});
          }}
        }}
      }} else {{
        var fev = Number(fx.ev || 0);
        if (fev > 0){{
          out.push({{
            date: fx.date || "",
            ko: fx.ko || fx.time || "",
            match: fx.match || ((fx.h || fx.home || "") + " v " + (fx.a || fx.away || "")),
            league: lg,
            mk: fx.mk || fx.market || fx.pick || "Value",
            od: Number(fx.od || fx.odds || 0),
            pr: Number(fx.pr || fx.prob || 0),
            ev: fev,
            kelly_pct: Number(fx.kelly_pct || 1)
          }});
        }}
      }}
    }}
    out.sort(function(a, b){{ return b.ev - a.ev; }});
    return out;
  }}
  function renderLowerTab(){{
    var host = document.getElementById("lower-league-body");
    if (!host) return;
    fetch("/api/slate").then(function(r){{ return r.json(); }}).then(function(data){{
      var rows = extractLowerEV(data);
      if (!rows.length){{
        host.innerHTML = "<p>No positive-EV lower-league selections in the current 4-day slate.</p>";
        return;
      }}
      var h = "<table style=\\"width:100%;border-collapse:collapse;\\"><thead><tr><th align=\\"left\\">Kickoff</th><th align=\\"left\\">Match</th><th align=\\"left\\">League</th><th align=\\"left\\">Market</th><th align=\\"left\\">Odds</th><th align=\\"left\\">Prob</th><th align=\\"left\\">EV</th><th align=\\"left\\">Kelly</th></tr></thead><tbody>";
      for (var i = 0; i < rows.length; i++){{
        var r = rows[i];
        h += "<tr><td>" + r.date + " " + r.ko + "</td><td><strong>" + r.match + "</strong></td><td>" + r.league + "</td><td>" + r.mk + "</td><td>" + r.od.toFixed(2) + "</td><td>" + r.pr.toFixed(1) + "%</td><td style=\\"color:#16a34a;font-weight:700;\\">+" + r.ev.toFixed(2) + "%</td><td>" + r.kelly_pct.toFixed(2) + "%</td></tr>";
      }}
      h += "</tbody></table>";
      host.innerHTML = h;
    }}).catch(function(){{
      host.innerHTML = "<p>Unable to load lower-league +EV selections right now.</p>";
    }});
  }}
  var prevSt = window.st;
  window.st = function(tabName, btn){{
    if (typeof prevSt === "function") prevSt(tabName, btn);
    var tabs = document.querySelectorAll(".tab");
    for (var i = 0; i < tabs.length; i++) tabs[i].classList.remove("active");
    if (btn) btn.classList.add("active");
    var panes = document.querySelectorAll(".tab-pane");
    for (var j = 0; j < panes.length; j++) panes[j].style.display = "none";
    var lowerPane = document.getElementById("pane-lower");
    if (tabName === "lower"){{
      if (lowerPane) lowerPane.style.display = "block";
      renderLowerTab();
    }} else if (lowerPane) {{
      lowerPane.style.display = "none";
    }}
  }};
  renderLowerTab();
}})();
</script>
"""

if "id=\"pane-lower\"" not in src and "</html>" in src:
    src = src.replace("</html>", ui_addon + "\n</html>", 1)

p2.write_text(src, encoding="utf-8")
print("LOWER_LEAGUES_UI_PATCHED")
