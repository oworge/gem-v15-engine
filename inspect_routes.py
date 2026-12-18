import pathlib

lines = pathlib.Path("gem_tabs.py").read_text(encoding="utf-8").splitlines()
for i, ln in enumerate(lines, start=1):
    if "@app.route" in ln or "def _gem_api_" in ln or "def _build_model_audit_payload" in ln:
        print(f"=== Line {i}: {ln.strip()} ===")
        start = max(0, i - 2)
        end = min(len(lines), i + 12)
        for j in range(start, end):
            print(f"  {j+1}: {lines[j]}")
