import ast, re

with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

# Remove any prior Country Resolver block so script is 100% idempotent
s = re.sub(r'\n?# === GEM LEAGUE COUNTRY RESOLVER START ===.*?# === GEM LEAGUE COUNTRY RESOLVER END ===\n?', '', s, flags=re.S)

country_block = r'''
# === GEM LEAGUE COUNTRY RESOLVER START ===
import json as _gem_c_json

_GEM_COUNTRY_RULES = [
    (r'(premier league|championship|league one|league two|efl|fa cup|england|english|national league|soccer_epl|soccer_efl)', "England"),
    (r'(premiership|scottish|scotland|spfl|soccer_spl)', "Scotland"),
    (r'(la liga|segunda|copa del rey|spain|spanish|soccer_spain)', "Spain"),
    (r'(serie a|serie b|coppa italia|italy|italian|soccer_italy)', "Italy"),
    (r'(bundesliga|2\. bundesliga|dfb|pokal|germany|german|soccer_germany)', "Germany"),
    (r'(ligue 1|ligue 2|coupe de france|france|french|soccer_france)', "France"),
    (r'(eredivisie|eerste divisie|knvb|netherlands|dutch|soccer_netherlands)', "Netherlands"),
    (r'(pro league|challenger pro|jupiler|belgium|belgian|soccer_belgium)', "Belgium"),
    (r'(primeira liga|taca de portugal|portugal|portuguese|soccer_portugal)', "Portugal"),
    (r'(super lig|turkey|turkish|soccer_turkey)', "Turkey"),
    (r'(super league greece|greece|greek|soccer_greece)', "Greece"),
    (r'(ekstraklasa|poland|polish|soccer_poland)', "Poland"),
    (r'(saudi|roshn|saudi pro|soccer_saudi)', "Saudi Arabia"),
    (r'(uae|pro league uae|emirates)', "UAE"),
    (r'(qatar|stars league)', "Qatar"),
    (r'(j1 league|j2 league|japan|japanese|soccer_japan)', "Japan"),
    (r'(k league|korea|korean|soccer_korea)', "South Korea"),
    (r'(a-league|australia|australian|soccer_australia)', "Australia"),
    (r'(mls|major league soccer|us open cup|usa|united states|soccer_usa)', "USA"),
    (r'(liga mx|mexico|mexican|soccer_mexico)', "Mexico"),
    (r'(brasileirao|serie a brazil|copa do brasil|brazil|brazilian|soccer_brazil)', "Brazil"),
    (r'(primera division argentina|liga profesional|argentina|soccer_argentina)', "Argentina"),
    (r'(champions league|europa league|conference league|nations league|euro|uefa)', "Europe (UEFA)"),
    (r'(libertadores|sudamericana|copa america|conmebol)', "South America (CONMEBOL)"),
    (r'(intercontinental|club world cup|world cup|fifa|international)', "International (FIFA)"),
    (r'(swiss|super league switzerland|switzerland)', "Switzerland"),
    (r'(austrian|bundesliga austria|austria)', "Austria"),
    (r'(superliga|denmark|danish|soccer_denmark)', "Denmark"),
    (r'(allsvenskan|sweden|swedish|soccer_sweden)', "Sweden"),
    (r'(eliteserien|norway|norwegian|soccer_norway)', "Norway"),
    (r'(hnl|croatia|croatian)', "Croatia"),
    (r'(superliga serbia|serbia|serbian)', "Serbia"),
    (r'(liga 1|romania|romanian)', "Romania"),
    (r'(fortuna liga|czech|czechia)', "Czech Republic"),
    (r'(nb i|hungary|hungarian)', "Hungary"),
    (r'(premier division ireland|ireland|irish)', "Ireland"),
    (r'(cymru|wales|welsh)', "Wales"),
]

def _gem_resolve_country(league_or_key, explicit_country=""):
    if explicit_country and str(explicit_country).strip():
        return str(explicit_country).strip()
    txt = str(league_or_key or "").strip().lower()
    if not txt:
        return "International"
    for pat, cname in _GEM_COUNTRY_RULES:
        if re.search(pat, txt, re.I):
            return cname
    return "International"

@app.after_request
def gem_inject_country_everywhere(response):
    try:
        ct = (response.content_type or "").lower()
        if "application/json" in ct and response.status_code == 200:
            payload = _gem_c_json.loads(response.get_data(as_text=True))
            changed = False
            if isinstance(payload, dict):
                for key in ("picks", "predictions", "audits", "selections", "bets", "data", "results"):
                    items = payload.get(key)
                    if isinstance(items, list):
                        for item in items:
                            if isinstance(item, dict):
                                lg = item.get("league") or item.get("competition") or item.get("sport_key") or ""
                                c_name = _gem_resolve_country(lg, item.get("country", ""))
                                if item.get("country") != c_name:
                                    item["country"] = c_name
                                    changed = True
                                if lg and f"[{c_name}]" not in str(lg):
                                    item["league_display"] = f"[{c_name}] {lg}"
                                    changed = True
            if changed:
                response.set_data(_gem_c_json.dumps(payload))
        elif "text/html" in ct and response.status_code == 200:
            html = response.get_data(as_text=True)
            if "GEM_COUNTRY_DECORATOR_V1" not in html:
                c_js = """
<!-- GEM_COUNTRY_DECORATOR_V1 -->
<script>
(function(){
  const RULES = [
    [/premier league|championship|league one|league two|efl|fa cup|england|national league/i, '🏴󠁧󠁢󠁥󠁮󠁧󠁿 England'],
    [/premiership|scottish|scotland|spfl/i, '🏴󠁧󠁢󠁳󠁣󠁴󠁿 Scotland'],
    [/la liga|segunda|copa del rey|spain/i, '🇪🇸 Spain'],
    [/serie a|serie b|coppa italia|italy/i, '🇮🇹 Italy'],
    [/bundesliga|dfb|pokal|germany/i, '🇩🇪 Germany'],
    [/ligue 1|ligue 2|coupe de france|france/i, '🇫🇷 France'],
    [/eredivisie|eerste divisie|knvb|netherlands/i, '🇳🇱 Netherlands'],
    [/pro league|challenger pro|jupiler|belgium/i, '🇧🇪 Belgium'],
    [/primeira liga|portugal/i, '🇵🇹 Portugal'],
    [/super lig|turkey/i, '🇹🇷 Turkey'],
    [/super league greece|greece/i, '🇬🇷 Greece'],
    [/ekstraklasa|poland/i, '🇵🇱 Poland'],
    [/saudi|roshn/i, '🇸🇦 Saudi Arabia'],
    [/mls|usa|united states/i, '🇺🇸 USA'],
    [/liga mx|mexico/i, '🇲🇽 Mexico'],
    [/brasileirao|brazil/i, '🇧🇷 Brazil'],
    [/argentina|liga profesional/i, '🇦🇷 Argentina'],
    [/champions league|europa league|conference league|nations league|uefa/i, '🇪🇺 Europe (UEFA)'],
    [/intercontinental|club world cup|world cup|fifa/i, '🌍 International (FIFA)']
  ];
  function getCountry(txt){
    for(const [rx, label] of RULES){
      if(rx.test(txt || '')) return label;
    }
    return '';
  }
  function tagLeagues(){
    document.querySelectorAll('td, span, div').forEach(el => {
      if(el.children.length > 0 || el.dataset.gemCountryTagged === '1') return;
      const t = (el.textContent || '').trim();
      if(t.length < 4 || t.length > 65) return;
      const c = getCountry(t);
      if(c && !t.includes(c.split(' ').slice(1).join(' '))){
        el.dataset.gemCountryTagged = '1';
        el.textContent = c + ' · ' + t;
      }
    });
  }
  const obs = new MutationObserver(() => tagLeagues());
  if(document.readyState === 'loading'){
    document.addEventListener('DOMContentLoaded', () => { tagLeagues(); obs.observe(document.body, {childList:true, subtree:true}); });
  } else {
    tagLeagues();
    obs.observe(document.body, {childList:true, subtree:true});
  }
})();
</script>
"""
                html = html.replace("</body>", c_js + "\n</body>", 1) if "</body>" in html else (html + "\n" + c_js)
                response.set_data(html)
    except Exception:
        pass
    return response
# === GEM LEAGUE COUNTRY RESOLVER END ===
'''

if 'if __name__ == "__main__":' in s:
    s = s.replace('if __name__ == "__main__":', country_block + '\nif __name__ == "__main__":', 1)
else:
    s = s + "\n" + country_block

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Added League-to-Country resolver across all JSON APIs & UI tabs")