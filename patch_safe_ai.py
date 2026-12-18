import ast, pathlib

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8-sig")

fallback = {
    "dates": ["Today", "Tomorrow", "Wed 9", "Thu 10", "Fri 11", "Sat 12", "Sun 13"],
    "leagues": [
        {"name": "La Liga - Spain", "footer": "La Liga - Spain table", "matches": [
            {"ko": "20:00", "match": "Sevilla v Málaga", "pick": "Sevilla", "odd": 1.54, "conf": 65,
             "cols": [["65%","was 67% · −2",True],["22%","was 21% · +1",False],["13%","was 13% · same",False],["57%","was 60% · −3",False],["57%","was 61% · −4",False],["48%","was 52% · −4",False],["69%","was 73% · −4",False]],
             "note": "Sevilla scored in 6 of 7 at home; Málaga scored in 3 of 7 away. Sevilla won 3 of 7 at home; Málaga won 0 of 7 away."}
        ]},
        {"name": "Premiership - Scotland", "footer": "Premiership - Scotland table", "matches": [
            {"ko": "20:00", "match": "Hibernian v Rangers", "pick": "Rangers", "odd": 1.56, "conf": 64,
             "cols": [["14%","was 16% · −2",False],["22%","was 21% · +1",False],["64%","was 62% · +2",True],["58%","was 55% · +3",False],["55%","was 54% · +1",False],["59%","was 58% · +1",False],["66%","was 60% · +6",False]],
             "note": "Hibernian scored in 6 of 8 at home; Rangers scored in 8 of 8 away. Hibernian won 1 of 8 at home; Rangers won 5 of 8 away."}
        ]},
        {"name": "Primeira Liga - Portugal", "footer": "Primeira Liga - Portugal table", "matches": [
            {"ko": "20:15", "match": "Alverca v Moreirense FC", "pick": "Alverca", "odd": 2.04, "conf": 49,
             "cols": [["49%","was 52% · −3",True],["28%","was 28% · same",False],["22%","was 21% · +1",False],["50%","was 50% · same",False],["45%","was 45% · same",False],["44%","was 45% · −1",False],["70%","was 68% · +2",False]],
             "note": "Alverca scored in 5 of 6 at home; Moreirense FC scored in 4 of 6 away. Alverca won 1 of 6 at home; Moreirense FC won 2 of 6 away."}
        ]},
        {"name": "Serie A - Italy", "footer": "Serie A - Italy table", "matches": [
            {"ko": "17:30", "match": "Venezia v Sassuolo", "pick": "Venezia", "odd": 2.27, "conf": 44,
             "cols": [["44%","was 42% · +2",True],["27%","was 28% · −1",False],["30%","was 29% · +1",False],["54%","was 58% · −4",False],["55%","was 56% · −1",False],["48%","was 48% · same",False],["43%","was 40% · +3",False]],
             "note": "Venezia scored in 3 of 7 at home; Sassuolo scored in 4 of 6 away. Venezia won 2 of 7 at home; Sassuolo won 0 of 6 away."},
            {"ko": "19:45", "match": "Fiorentina v Cagliari", "pick": "Fiorentina", "odd": 1.92, "conf": 52,
             "cols": [["52%","was 56% · −4",True],["24%","was 24% · same",False],["23%","was 20% · +3",False],["50%","was 48% · +2",False],["47%","was 43% · +4",False],["48%","was 48% · same",False],["40%","was 40% · same",False]],
             "note": "Fiorentina scored in 5 of 6 at home; Cagliari scored in 5 of 7 away. Fiorentina won 0 of 6 at home; Cagliari won 3 of 7 away."}
        ]},
        {"name": "Turkey Super League", "footer": "Turkey Super League table", "empty": "No fixture on this day is in that confidence range.", "matches": []}
    ]
}

target = 'd = json.loads(pathlib.Path("ai_data.json").read_text(encoding="utf-8-sig"))'
repl = 'jf = pathlib.Path(__file__).resolve().parent / "ai_data.json"\n    d = json.loads(jf.read_text(encoding="utf-8-sig")) if jf.exists() else ' + repr(fallback)

if target in src:
    src = src.replace(target, repl, 1)
ast.parse(src)
p.write_text(src, encoding="utf-8")
print("SAFE_AI_PATCH_OK")
