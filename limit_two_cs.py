import ast, re
with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

# 1. Tighten gem_top_correct_scores default from top_n=3 to top_n=2
s = s.replace("def gem_top_correct_scores(matrix, top_n=3", "def gem_top_correct_scores(matrix, top_n=2")

# 2. Cap all scoreline slices [:3], [:4], [:5], [:6] down to [:2]
s = re.sub(r'(score[s_a-z]*\s*\[:)\s*[3-9]\s*(\])', r'\g<1>2\g<2>', s, flags=re.IGNORECASE)

# 3. Also prune any DOM Correct Score matrix/list cards to the top 2 picks per section
cs_dom_pruner = '''
  document.querySelectorAll('[id*="correct-score"], [class*="correct-score"], [id*="cs-matrix"], [class*="cs-matrix"]').forEach(function(sec) {
    var rows = sec.querySelectorAll('tbody tr, .cs-pick, .score-item, li');
    if (rows.length > 2) {
      for (var i = 2; i < rows.length; i++) { rows[i].style.display = 'none'; }
    }
  });
'''

if "cs-matrix" not in s and "runTabAudit('All Picks', 'PASS');" in s:
    s = s.replace(
        "runTabAudit('All Picks', 'PASS');",
        "runTabAudit('All Picks', 'PASS');" + cs_dom_pruner
    )

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Reduced Correct Score value picks to Top 2 per section")
