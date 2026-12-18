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

# Verify AST parses cleanly; if LEAGUE_SPECS is malformed, rebuild it cleanly
try:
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
        seen = {x[0] for x in existing_items if isinstance(x, (list, tuple)) and x}
        merged = list(existing_items)
        for item in REQUIRED_LOWER_SPECS:
            if item[0] not in seen:
                merged.append(item)
                seen.add(item[0])
        formatted = "LEAGUE_SPECS = [\n" + "".join(f"    ({repr(s)}, {repr(n)}, {repr(r)}),\n" for s, n, r in merged) + "]\n"
        lines = src.splitlines(keepends=True)
        new_src = "".join(lines[:target_node.lineno - 1]) + formatted + "".join(lines[target_node.end_lineno:])
        ast.parse(new_src)
        p.write_text(new_src, encoding="utf-8")
        print("REPAIRED_LEAGUE_SPECS_OK")
except SyntaxError as e:
    print("SYNTAX_ERROR_IN_PART1:", e)
