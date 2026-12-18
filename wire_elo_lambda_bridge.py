import ast, os, re

DB_DEFAULT = os.environ.get("DB_PATH", "gem_v15.db")

def resolve_db_expr(src: str) -> str:
    if re.search(r'\bDB_PATH\b', src):
        return "DB_PATH"
    if re.search(r'\bDB\b', src):
        return "DB"
    return f'os.environ.get("DB_PATH", "{DB_DEFAULT}")'

def patch_solver_file(filename: str) -> bool:
    if not os.path.exists(filename):
        print(f"[SKIP] {filename} not found")
        return False

    with open(filename, "r", encoding="utf-8") as f:
        src = f.read()

    # Clean any prior bridge block if re-running
    src = re.sub(r'\n?# === GEM ELO LAMBDA BRIDGE START ===.*?# === GEM ELO LAMBDA BRIDGE END ===\n?', '', src, flags=re.S)

    tree = ast.parse(src)
    lines = src.splitlines(keepends=True)
    db_expr = resolve_db_expr(src)

    # Find candidate functions returning (lam_h, lam_a) or accepting home/away + lambdas
    target_funcs = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            args = [a.arg for a in node.args.args]
            name_l = node.name.lower()
            has_teams = any("home" in a for a in args) and any("away" in a for a in args)
            is_lambda_fn = any(k in name_l for k in ("lambda", "solve", "predict", "xg", "poisson", "rate"))
            if has_teams and is_lambda_fn:
                target_funcs.append((node, args))

    print(f"[SCAN] {filename}: candidate functions = {[f[0].name for f in target_funcs]}")

    # Inject safe wrapper at the bottom of the module that wraps matching callables cleanly
    wrapped_names = []
    for node, args in target_funcs:
        # Skip private helpers or functions already named with _raw_elo
        if node.name.startswith("_") or node.name.endswith("_raw_elo"):
            continue
        wrapped_names.append((node.name, args))

    if not wrapped_names:
        print(f"[INFO] No direct (home, away) lambda function signature matched in {filename}")
        return False

    wrapper_lines = [
        "\n# === GEM ELO LAMBDA BRIDGE START ===\n",
        "import os as _gem_os\n",
        "try:\n",
        "    import elo_engine as _gem_elo\n",
        "except Exception:\n",
        "    _gem_elo = None\n\n",
        "def _gem_apply_elo_to_result(res, home_name, away_name, league_name=''):\n",
        "    if _gem_elo is None or not home_name or not away_name:\n",
        "        return res\n",
        f"    _db = {db_expr}\n",
        "    try:\n",
        "        # Case 1: function returns (lam_h, lam_a) tuple or list of 2 floats\n",
        "        if isinstance(res, (tuple, list)) and len(res) >= 2 and isinstance(res[0], (int, float)) and isinstance(res[1], (int, float)):\n",
        "            ah, aa, _, _, _ = _gem_elo.modulate_lambdas(_db, str(home_name), str(away_name), float(res[0]), float(res[1]), str(league_name))\n",
        "            if isinstance(res, tuple):\n",
        "                return (ah, aa) + tuple(res[2:])\n",
        "            out = list(res)\n",
        "            out[0], out[1] = ah, aa\n",
        "            return out\n",
        "        # Case 2: function returns dict containing lambda/xg keys\n",
        "        if isinstance(res, dict):\n",
        "            for hk, ak in (('lam_h', 'lam_a'), ('lambda_home', 'lambda_away'), ('home_xg', 'away_xg'), ('xg_h', 'xg_a')):\n",
        "                if hk in res and ak in res and isinstance(res[hk], (int, float)) and isinstance(res[ak], (int, float)):\n",
        "                    ah, aa, eh, ea, ep = _gem_elo.modulate_lambdas(_db, str(home_name), str(away_name), float(res[hk]), float(res[ak]), str(league_name))\n",
        "                    res[hk], res[ak] = ah, aa\n",
        "                    res['elo_home'], res['elo_away'], res['elo_win_prob'] = eh, ea, ep\n",
        "                    break\n",
        "            return res\n",
        "    except Exception:\n",
        "        return res\n",
        "    return res\n\n",
    ]

    for fn_name, args in wrapped_names:
        home_arg = next((a for a in args if "home" in a), None)
        away_arg = next((a for a in args if "away" in a), None)
        league_arg = next((a for a in args if any(k in a for k in ("league", "comp", "div"))), None)
        home_idx = args.index(home_arg)
        away_idx = args.index(away_arg)
        lg_idx = args.index(league_arg) if league_arg else -1

        wrapper_lines.append(f"_orig_{fn_name} = {fn_name}\n")
        wrapper_lines.append(f"def {fn_name}(*args, **kwargs):\n")
        wrapper_lines.append(f"    _res = _orig_{fn_name}(*args, **kwargs)\n")
        wrapper_lines.append(f"    _h = kwargs.get('{home_arg}') if '{home_arg}' in kwargs else (args[{home_idx}] if len(args) > {home_idx} else '')\n")
        wrapper_lines.append(f"    _a = kwargs.get('{away_arg}') if '{away_arg}' in kwargs else (args[{away_idx}] if len(args) > {away_idx} else '')\n")
        if league_arg:
            wrapper_lines.append(f"    _lg = kwargs.get('{league_arg}') if '{league_arg}' in kwargs else (args[{lg_idx}] if len(args) > {lg_idx} else '')\n")
        else:
            wrapper_lines.append(f"    _lg = kwargs.get('league', kwargs.get('competition', ''))\n")
        wrapper_lines.append(f"    return _gem_apply_elo_to_result(_res, _h, _a, _lg)\n\n")

    wrapper_lines.append("# === GEM ELO LAMBDA BRIDGE END ===\n")

    new_src = src + "".join(wrapper_lines)
    ast.parse(new_src)  # Validate syntax before writing
    with open(filename, "w", encoding="utf-8") as f:
        f.write(new_src)
    print(f"[PATCHED] {filename} -> wrapped {[w[0] for w in wrapped_names]}")
    return True

p1 = patch_solver_file("sharp_lambda_solver.py")
p2 = patch_solver_file("v154_engine.py")
if not (p1 or p2):
    patch_solver_file("app.py")