import ast, os, pathlib, tempfile

stale = pathlib.Path(tempfile.gettempdir()) / "gem_v15_slate.json"
if stale.exists():
    stale.unlink()
    print("REMOVED_STALE_SLATE:", stale)

for fname in ("app.py", "gem_tabs.py"):
    fp = pathlib.Path(fname)
    if fp.exists():
        txt = fp.read_text(encoding="utf-8-sig")
        for old_term in ("Trabzonspor", "Çorum", "Nations League"):
            if old_term in txt:
                print(f"FOUND_OLD_TERM ({old_term}) in {fname}")

p = pathlib.Path("gem_tabs.py")
src = p.read_text(encoding="utf-8-sig")

new_slate = '''UPDATED = "Tue 08 Dec 2026, 11:36 GMT"
DATES = ["Tue 8 Dec", "Wed 9 Dec", "Thu 10 Dec", "Fri 11 Dec", "Sat 12 Dec", "Sun 13 Dec"]

LEAGUES = {
    "EFL Championship": [
        {"match": "Blackburn Rovers v Norwich City", "h": "Blackburn Rovers", "a": "Norwich City", "ko": "19:45", "mk": "Norwich City", "od": 2.10, "pr": 52, "ev": 4.2, "he": 1520, "ae": 1555, "p1": 31, "px": 27, "p2": 42, "o1": 3.20, "ox": 3.60, "o2": 2.10, "o15": [76, 1.31]},
        {"match": "Millwall v Sheffield United", "h": "Millwall", "a": "Sheffield United", "ko": "19:45", "mk": "Under 2.5 Goals", "od": 1.82, "pr": 58, "ev": 3.1, "he": 1510, "ae": 1530, "p1": 39, "px": 29, "p2": 32, "o1": 2.40, "ox": 3.40, "o2": 2.80, "o15": [68, 1.44]},
        {"match": "QPR v Wolverhampton Wanderers", "h": "QPR", "a": "Wolverhampton Wanderers", "ko": "19:45", "mk": "Wolverhampton Wanderers", "od": 2.15, "pr": 50, "ev": 3.8, "he": 1495, "ae": 1580, "p1": 28, "px": 26, "p2": 46, "o1": 3.10, "ox": 3.40, "o2": 2.15, "o15": [78, 1.28]},
        {"match": "Swansea City v Bolton Wanderers", "h": "Swansea City", "a": "Bolton Wanderers", "ko": "19:45", "mk": "Swansea City", "od": 1.70, "pr": 61, "ev": 2.9, "he": 1535, "ae": 1475, "p1": 58, "px": 23, "p2": 19, "o1": 1.70, "ox": 4.00, "o2": 4.33, "o15": [77, 1.30]},
        {"match": "West Bromwich Albion v Cardiff City", "h": "West Bromwich Albion", "a": "Cardiff City", "ko": "19:45", "mk": "West Bromwich Albion", "od": 1.67, "pr": 63, "ev": 3.4, "he": 1560, "ae": 1465, "p1": 59, "px": 24, "p2": 17, "o1": 1.67, "ox": 4.20, "o2": 4.50, "o15": [75, 1.33]},
        {"match": "Wrexham v Charlton Athletic", "h": "Wrexham", "a": "Charlton Athletic", "ko": "19:45", "mk": "Wrexham", "od": 1.73, "pr": 60, "ev": 2.6, "he": 1525, "ae": 1460, "p1": 58, "px": 24, "p2": 18, "o1": 1.73, "ox": 3.60, "o2": 4.60, "o15": [74, 1.35]},
        {"match": "Birmingham City v Watford", "h": "Birmingham City", "a": "Watford", "ko": "20:00", "mk": "Birmingham City", "od": 1.50, "pr": 68, "ev": 2.4, "he": 1570, "ae": 1470, "p1": 64, "px": 22, "p2": 14, "o1": 1.50, "ox": 4.33, "o2": 5.75, "o15": [79, 1.26]},
        {"match": "West Ham United v Middlesbrough", "h": "West Ham United", "a": "Middlesbrough", "ko": "20:00", "mk": "Middlesbrough (X2)", "od": 1.57, "pr": 66, "ev": 3.5, "he": 1545, "ae": 1550, "p1": 36, "px": 28, "p2": 36, "o1": 2.30, "ox": 3.60, "o2": 2.80, "o15": [80, 1.25]},
    ],
    "National League": [
        {"match": "Boreham Wood v Sutton United", "h": "Boreham Wood", "a": "Sutton United", "ko": "19:00", "mk": "Boreham Wood", "od": 1.29, "pr": 79, "ev": 2.2, "he": 1515, "ae": 1410, "p1": 78, "px": 15, "p2": 7, "o1": 1.29, "ox": 5.20, "o2": 9.00, "o15": [84, 1.19]},
        {"match": "Eastleigh v Hornchurch", "h": "Eastleigh", "a": "Hornchurch", "ko": "19:45", "mk": "Eastleigh", "od": 1.45, "pr": 72, "ev": 3.1, "he": 1465, "ae": 1390, "p1": 70, "px": 18, "p2": 12, "o1": 1.45, "ox": 4.40, "o2": 6.50, "o15": [80, 1.25]},
        {"match": "Harrogate Town v Woking", "h": "Harrogate Town", "a": "Woking", "ko": "19:45", "mk": "Harrogate Town", "od": 1.50, "pr": 70, "ev": 2.8, "he": 1495, "ae": 1400, "p1": 68, "px": 19, "p2": 13, "o1": 1.50, "ox": 4.20, "o2": 6.00, "o15": [81, 1.23]},
        {"match": "Southend United v Boston United", "h": "Southend United", "a": "Boston United", "ko": "19:45", "mk": "Southend United", "od": 1.40, "pr": 74, "ev": 2.5, "he": 1505, "ae": 1395, "p1": 71, "px": 17, "p2": 12, "o1": 1.40, "ox": 4.50, "o2": 7.00, "o15": [82, 1.22]},
    ],
}
'''

if "LEAGUES =" in src and "def flat():" in src:
    start_key = "UPDATED =" if "UPDATED =" in src else "LEAGUES ="
    src = src[:src.index(start_key)] + new_slate + "\n" + src[src.index("def flat():"):]

ast.parse(src)
p.write_text(src, encoding="utf-8")
print("TODAY_SLATE_RESET_OK")
