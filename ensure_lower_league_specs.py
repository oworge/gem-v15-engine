from pathlib import Path
import ast

p = Path("part1_backend.py")
src = p.read_text(encoding="utf-8")

REQUIRED_LOWER_SPECS = [
    ("eng.2", "EFL Championship", "UK & Europe"),
    ("eng.3", "EFL League One", "UK & Europe"),
    ("eng.4", "EFL League Two", "UK & Europe"),
    ("eng.5", "National League", "UK & Europe"),
    ("ger.2", "2. Bundesliga", "UK & Europe"),
    ("ger.3", "3. Liga", "UK & Europe"),
    ("ita.2", "Serie B", "UK & Europe"),
    ("fra.2", "Ligue 2", "UK & Europe"),
    ("esp.2", "Segunda Division", "UK & Europe"),
    ("ned.2", "Eerste Divisie", "UK & Europe"),
    ("swe.1", "Allsvenskan", "UK & Europe"),
    ("nor.1", "Eliteserien", "UK & Europe"),
]

tree = ast.parse(src)
target_node = None
for node in tree.body:
    if isinstance(node, ast.Assign):
        for t in node.targets:
            if isinstance(t, ast.Name) and t.id == "LEAGUE_SPECS":
                target_node = node
                break

if target_node is not None:
    existing_items = ast.literal_eval(target_node.value)
    seen_slugs = {item[0] for item in existing_items if isinstance(item, (list, tuple)) and len(item) >= 1}
    merged = list(existing_items)
    added = []
    for slug, name, region in REQUIRED_LOWER_SPECS:
        if slug not in seen_slugs:
            merged.append((slug, name, region))
            seen_slugs.add(slug)
            added.append(f"{slug}:{name}")
    formatted = "LEAGUE_SPECS = [\n" + "".join(f"    ({repr(s)}, {repr(n)}, {repr(r)}),\n" for s, n, r in merged) + "]\n"
    lines = src.splitlines(keepends=True)
    start_line = target_node.lineno - 1
    end_line = target_node.end_lineno
    new_src = "".join(lines[:start_line]) + formatted + "".join(lines[end_line:])
    p.write_text(new_src, encoding="utf-8")
    print(f"LEAGUE_SPECS_UPDATED total={len(merged)} added={added}")
else:
    fallback = "\nLEAGUE_SPECS = [\n" + "".join(f"    ({repr(s)}, {repr(n)}, {repr(r)}),\n" for s, n, r in REQUIRED_LOWER_SPECS) + "]\n"
    p.write_text(src + fallback, encoding="utf-8")
    print("LEAGUE_SPECS_CREATED")
