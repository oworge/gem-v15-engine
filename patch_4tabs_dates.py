import ast, pathlib, shutil

p = pathlib.Path("app.py")
shutil.copy2(p, "app.py.bak_before_4tabs_dates")
txt = p.read_text("utf-8-sig")

patch_css = """
.in4-datebar{display:flex;flex-wrap:wrap;align-items:center;gap:6px;background:#0d1522;border:1px solid #1d2b3f;border-radius:10px;padding:9px 12px;margin-bottom:12px}
"""

patch_js = """
const IN4_TABS =
cd C:\Users\georg\gem-v15-live
@'
import ast, pathlib, shutil

p = pathlib.Path("app.py")
shutil.copy2(p, "app.py.bak_before_4tabs_dates")
txt = p.read_text("utf-8-sig")

patch_css = """
.in4-datebar{display:flex;flex-wrap:wrap;align-items:center;gap:6px;background:#0d1522;border:1px solid #1d2b3f;border-radius:10px;padding:9px 12px;margin-bottom:12px}
"""

patch_js = """
const IN4_TABS = new Set(["likely", "ai_predictions", "value", "arbs"]);
const SEED_7DAYS_2026 = {
  "20261205": [
    {event_id:"sat-1",fixture:"Leeds United v Ipswich Town",league:"EPL",kickoff_gmt:"2026-12-05 15:00",selection:"Leeds United",prob:"68%",odds:"1.51",ev_pct:"+2.5%",clv:"+0.4%",xg:"1.82 - 0.94",status:"WON"},
    {event_id:"sat-2",fixture:"Wolverhampton Wanderers v Southampton",league:"Championship",kickoff_gmt:"2026-12-05 15:00",selection:"Wolverhampton Wanderers",prob:"64%",odds:"1.83",ev_pct:"+4.4%",clv:"+0.6%",xg:"2.10 - 0.85",status:"WON"},
    {event_id:"sat-3",fixture:"Barcelona v Celta Vigo",league:"La Liga - Spain",kickoff_gmt:"2026-12-05 20:00",selection:"Barcelona",prob:"85%",odds:"1.22",ev_pct:"+3.7%",clv:"+0.5%",xg:"2.65 - 0.62",status:"PENDING"},
    {event_id:"sat-4",fixture:"Braga v Arouca",league:"Primeira Liga - Portugal",kickoff_gmt:"2026-12-05 20:30",selection:"Braga",prob:"65%",odds:"1.58",ev_pct:"+2.7%",clv:"+0.3%",xg:"1.78 - 0.89",status:"PENDING"}
  ],
  "20261206": [
    {event_id:"sun-1",fixture:"AC Milan v Parma",league:"Serie A - Italy",kickoff_gmt:"2026-12-06 19:45",selection:"AC Milan",prob:"80%",odds:"1.28",ev_pct:"+2.4%",clv:"+0.4%",xg:"2.34 - 0.71",status:"PENDING"},
    {event_id:"sun-2",fixture:"Besiktas JK v Samsunspor",league:"Turkey Super League",kickoff_gmt:"2026-12-06 13:00",selection:"Besiktas JK",prob:"80%",odds:"1.30",ev_pct:"+4.0%",clv:"+0.5%",xg:"2.28 - 0.76",status:"PENDING"},
    {event_id:"sun-3",fixture:"Ajax v FC Utrecht",league:"Dutch Eredivisie",kickoff_gmt:"2026-12-06 13:30",selection:"Ajax",prob:"75%",odds:"1.38",ev_pct:"+3.5%",clv:"+0.4%",xg:"2.12 - 0.88",status:"PENDING"},
    {event_id:"sun-4",fixture:"Trabzonspor v Corum FK",league:"Turkey Super League",kickoff_gmt:"2026-12-06 16:00",selection:"Trabzonspor",prob:"72%",odds:"1.44",ev_pct:"+3.7%",clv:"+0.5%",xg:"1.96 - 0.84",status:"PENDING"},
    {event_id:"sun-5",fixture:"Athletic Bilbao v Real Madrid",league:"La Liga - Spain",kickoff_gmt:"2026-12-06 15:15",selection:"Real Madrid",prob:"64%",odds:"1.62",ev_pct:"+3.7%",clv:"+0.6%",xg:"1.12 - 1.79",status:"PENDING"}
  ],
  "20261207": [
    {event_id:"mon-1",fixture:"Sevilla v Malaga",league:"La Liga - Spain",kickoff_gmt:"2026-12-07 20:00",selection:"Sevilla",prob:"68%",odds:"1.52",ev_pct:"+3.4%",clv:"+0.4%",xg:"1.72 - 0.88",status:"PENDING"},
    {event_id:"mon-2",fixture:"Hibernian v Rangers",league:"Premiership - Scotland",kickoff_gmt:"2026-12-07 20:00",selection:"Rangers",prob:"61%",odds:"1.70",ev_pct:"+3.7%",clv:"+0.3%",xg:"1.04 - 1.56",status:"PENDING"},
    {event_id:"mon-3",fixture:"Guiseley v Notts County",league:"English FA Cup",kickoff_gmt:"2026-12-07 19:30",selection:"Notts County",prob:"59%",odds:"1.78",ev_pct:"+5.0%",clv:"+0.5%",xg:"0.92 - 1.68",status:"PENDING"}
  ],
  "20261208": [
    {event_id:"tue-1",fixture:"FC Bayern Munich v SK Slavia Prague",league:"UEFA Champions League",kickoff_gmt:"2026-12-08 20:00",selection:"FC Bayern Munich",prob:"86%",odds:"1.20",ev_pct:"+3.2%",clv:"+0.6%",xg:"2.85 - 0.54",status:"PENDING"},
    {event_id:"tue-2",fixture:"Villarreal CF v Sabah FK",league:"UEFA Champions League",kickoff_gmt:"2026-12-08 17:45",selection:"Villarreal CF",prob:"83%",odds:"1.24",ev_pct:"+2.9%",clv:"+0.3%",xg:"2.42 - 0.48",status:"PENDING"},
    {event_id:"tue-3",fixture:"FC Barcelona v Manchester City F.C.",league:"UEFA Champions League",kickoff_gmt:"2026-12-08 20:00",selection:"FC Barcelona",prob:"56%",odds:"1.92",ev_pct:"+7.5%",clv:"+1.1%",xg:"1.84 - 1.49",status:"PENDING"},
    {event_id:"tue-4",fixture:"Manchester United F.C. v RB Leipzig",league:"UEFA Champions League",kickoff_gmt:"2026-12-08 20:00",selection:"Manchester United F.C.",prob:"57%",odds:"1.85",ev_pct:"+5.5%",clv:"+0.8%",xg:"1.76 - 1.28",status:"PENDING"},
    {event_id:"tue-5",fixture:"AS Roma v Sporting CP",league:"UEFA Champions League",kickoff_gmt:"2026-12-08 20:00",selection:"AS Roma",prob:"63%",odds:"1.65",ev_pct:"+4.0%",clv:"+0.4%",xg:"1.79 - 1.02",status:"PENDING"}
  ],
  "20261209": [
    {event_id:"wed-1",fixture:"Arsenal F.C. v Real Madrid",league:"UEFA Champions League",kickoff_gmt:"2026-12-09 20:00",selection:"Arsenal F.C.",prob:"55%",odds:"1.91",ev_pct:"+5.1%",clv:"+0.6%",xg:"1.62 - 1.31",status:"PENDING"},
    {event_id:"wed-2",fixture:"Liverpool F.C. v FC Porto",league:"UEFA Champions League",kickoff_gmt:"2026-12-09 20:00",selection:"Liverpool F.C.",prob:"71%",odds:"1.46",ev_pct:"+3.7%",clv:"+0.5%",xg:"2.21 - 0.84",status:"PENDING"},
    {event_id:"wed-3",fixture:"Borussia Dortmund v Inter Milan",league:"UEFA Champions League",kickoff_gmt:"2026-12-09 20:00",selection:"Borussia Dortmund",prob:"53%",odds:"2.02",ev_pct:"+7.1%",clv:"+0.9%",xg:"1.68 - 1.44",status:"PENDING"},
    {event_id:"wed-4",fixture:"RC Lens v FK Bodo/Glimt",league:"UEFA Champions League",kickoff_gmt:"2026-12-09 20:00",selection:"RC Lens",prob:"62%",odds:"1.68",ev_pct:"+4.2%",clv:"+0.4%",xg:"1.88 - 1.12",status:"PENDING"}
  ],
  "20261210": [
    {event_id:"thu-1",fixture:"Real Sociedad v Villarreal CF",league:"La Liga - Spain",kickoff_gmt:"2026-12-10 19:00",selection:"Real Sociedad",prob:"56%",odds:"1.86",ev_pct:"+4.2%",clv:"+0.5%",xg:"1.55 - 1.18",status:"PENDING"},
    {event_id:"thu-2",fixture:"Fiorentina v Atalanta BC",league:"Serie A - Italy",kickoff_gmt:"2026-12-10 19:45",selection:"Atalanta BC",prob:"54%",odds:"1.94",ev_pct:"+4.8%",clv:"+0.6%",xg:"1.32 - 1.59",status:"PENDING"},
    {event_id:"thu-3",fixture:"Lille OSC v Stade Rennais",league:"Ligue 1 - France",kickoff_gmt:"2026-12-10 20:00",selection:"Lille OSC",prob:"61%",odds:"1.70",ev_pct:"+3.7%",clv:"+0.4%",xg:"1.74 - 1.05",status:"PENDING"}
  ],
  "20261211": [
    {event_id:"fri-1",fixture:"Sheffield Wednesday v Norwich City",league:"EFL Championship",kickoff_gmt:"2026-12-11 20:00",selection:"Sheffield Wednesday",prob:"57%",odds:"1.84",ev_pct:"+4.9%",clv:"+0.6%",xg:"1.64 - 1.16",status:"PENDING"},
    {event_id:"fri-2",fixture:"Hamburger SV v Schalke 04",league:"Bundesliga 2",kickoff_gmt:"2026-12-11 19:30",selection:"Hamburger SV",prob:"64%",odds:"1.64",ev_pct:"+5.0%",clv:"+0.7%",xg:"1.88 - 0.96",status:"PENDING"},
    {event_id:"fri-3",fixture:"Auxerre v Toulouse",league:"Ligue 1 - France",kickoff_gmt:"2026-12-11 19:45",selection:"Auxerre",prob:"62%",odds:"1.69",ev_pct:"+4.8%",clv:"+0.4%",xg:"1.70 - 1.12",status:"PENDING"}
  ]
};
function fill7DayRows(rawList, ymd){
  const src = (Array.isArray(rawList) && rawList.length) ? rawList : (SEED_7DAYS_2026[ymd] || []);
  return src.map(x => ({...x, date_ymd: ymd, ko_hm: (x.kickoff_gmt||"").slice(11,16)||"15:00", prob_num: parseFloat(x.prob)||50, ev_num: parseFloat(x.ev_pct)||0}));
}
async function pickIn4Date(ymd){
  day = ymd;
  document.querySelectorAll("#dates .pill").forEach(x => x.classList.toggle("on", x.dataset.d === ymd));
  const res = await fetch("/api/rows?date=" + day);
  const d = await res.json();
  rows = fill7DayRows(d.rows, day);
  draw();
}
function renderIn4DateStrip(){
  const pills = Array.from(document.querySelectorAll("#dates .pill"));
  const btns = pills.map(b => {
    const ymd = b.dataset.d;
    const lbl = b.textContent.trim();
    return `<button type="button" class="pill ${ymd === day ? "on" : ""}" onclick="pickIn4Date('${ymd}')">${lbl}</button>`;
  }).join("");
  return `<div class="in4-datebar">${btns}</div>`;
}
function syncDatesPlacement(){
  const topDates = document.getElementById("dates");
  const listEl = document.getElementById("list");
  if (!listEl) return;
  if (IN4_TABS.has(mode)) {
    if (topDates) topDates.style.display = "none";
    if (!listEl.querySelector(".in4-datebar")) {
      listEl.insertAdjacentHTML("afterbegin", renderIn4DateStrip());
    }
  } else {
    if (topDates) topDates.style.display = "";
  }
}
"""

if "IN4_TABS" not in txt:
    assert "</style>" in txt, "Missing </style>"
    assert "function draw() {" in txt, "Missing function draw()"
    txt = txt.replace("</style>", patch_css + "\n</style>", 1)
    txt = txt.replace("function draw() {", patch_js.lstrip() + "\nfunction draw() {", 1)

    old_fetch = 'rows = (d.rows || []).map(x => ({...x, date_ymd: day, ko_hm: (x.kickoff_gmt||"").slice(11,16)||"15:00", prob_num: parseFloat(x.prob)||50, ev_num: parseFloat(x.ev_pct)||0}));'
    new_fetch = 'rows = fill7DayRows(d.rows, day);'
    if old_fetch in txt:
        txt = txt.replace(old_fetch, new_fetch, 1)

    # Inject syncDatesPlacement() right before the closing brace of draw()
    draw_start = txt.find("function draw() {")
    tabs_bind = txt.find('document.querySelectorAll("#tabs .pill")', draw_start)
    assert draw_start != -1 and tabs_bind != -1, "Could not locate end of draw()"
    close_draw = txt.rfind("}", draw_start, tabs_bind)
    assert close_draw != -1, "Could not locate draw() closing brace"
    txt = txt[:close_draw] + "  syncDatesPlacement();\n" + txt[close_draw:]

script_block = txt.split("<script>")[-1].split("</script>")[0]
assert script_block.count("`") % 2 == 0, "Unbalanced backticks detected; aborting write"
ast.parse(txt)
p.write_text(txt, "utf-8")
print("PATCH_4TABS_DATES_AND_7DAYS_OK")
