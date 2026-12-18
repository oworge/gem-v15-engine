import ast, pathlib, re

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8")

GLOBAL_LEAGUES_CODE = '''
GLOBAL_LEAGUES = [
    # UK (England & Scotland)
    ("eng.1", "Premier League", "UK"),
    ("eng.2", "Sky Bet Championship", "UK"),
    ("eng.3", "Sky Bet League One", "UK"),
    ("eng.4", "Sky Bet League Two", "UK"),
    ("eng.5", "National League", "UK"),
    ("eng.fa", "FA Cup", "UK"),
    ("eng.league_cup", "EFL Cup", "UK"),
    ("sco.1", "Scottish Premiership", "UK"),
    ("sco.2", "Scottish Championship", "UK"),
    # Spain 1 & 2
    ("esp.1", "LaLiga", "Spain"),
    ("esp.2", "Segunda Division", "Spain"),
    ("esp.copa_del_rey", "Copa del Rey", "Spain"),
    # France 1 & 2
    ("fra.1", "Ligue 1", "France"),
    ("fra.2", "Ligue 2", "France"),
    ("fra.coupe_de_france", "Coupe de France", "France"),
    # Germany 1 & 2
    ("ger.1", "Bundesliga", "Germany"),
    ("ger.2", "2. Bundesliga", "Germany"),
    ("ger.dfb_pokal", "DFB-Pokal", "Germany"),
    # Italy 1 & 2
    ("ita.1", "Serie A", "Italy"),
    ("ita.2", "Serie B", "Italy"),
    ("ita.coppa_italia", "Coppa Italia", "Italy"),
    # European Club & Rest of Europe
    ("uefa.champions", "UEFA Champions League", "Europe"),
    ("uefa.europa", "UEFA Europa League", "Europe"),
    ("uefa.europa.conf", "UEFA Conference League", "Europe"),
    ("uefa.wchampions", "UEFA Women's Champions League", "Europe"),
    ("ned.1", "Eredivisie", "Europe"),
    ("por.1", "Primeira Liga", "Europe"),
    ("bel.1", "Belgian Pro League", "Europe"),
    ("tur.1", "Turkish Super Lig", "Europe"),
    ("gre.1", "Greek Super League", "Europe"),
    ("sui.1", "Swiss Super League", "Europe"),
    ("aut.1", "Austrian Bundesliga", "Europe"),
    ("den.1", "Danish Superliga", "Europe"),
    ("nor.1", "Norwegian Eliteserien", "Europe"),
    ("swe.1", "Swedish Allsvenskan", "Europe"),
    # Americas
    ("usa.1", "MLS", "Americas"),
    ("usa.2", "USL Championship", "Americas"),
    ("mex.1", "Liga MX", "Americas"),
    ("bra.1", "Brasileirao Serie A", "Americas"),
    ("bra.2", "Brasileirao Serie B", "Americas"),
    ("arg.1", "Liga Profesional Argentina", "Americas"),
    ("conmebol.libertadores", "Copa Libertadores", "Americas"),
    ("conmebol.sudamericana", "Copa Sudamericana", "Americas"),
    ("concacaf.champions", "CONCACAF Champions Cup", "Americas"),
    # Rest of World (ROW)
    ("ksa.1", "Saudi Pro League", "ROW"),
    ("jpn.1", "J1 League", "ROW"),
    ("kor.1", "K League 1", "ROW"),
    ("aus.1", "A-League Men", "ROW"),
    ("chn.1", "Chinese Super League", "ROW"),
    ("rsa.1", "South African Premiership", "ROW"),
    ("fifa.cwc", "FIFA Club World Cup", "ROW"),
    ("fifa.friendly", "International Friendlies", "ROW"),
]
'''

if "GLOBAL_LEAGUES =" not in src:
    src = GLOBAL_LEAGUES_CODE.lstrip("\n") + "\n" + src

# Replace any smaller LEAGUES = [...] list if present
src = re.sub(
    r"(?ms)^LEAGUES\s*=\s*\[.*?^\]",
    "LEAGUES = [(code, name) for code, name, _ in GLOBAL_LEAGUES]",
    src,
    count=1,
)

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("GLOBAL_LEAGUES_INSTALLED_OK")
