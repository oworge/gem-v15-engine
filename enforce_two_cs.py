import ast, re
with open("app.py", "r", encoding="utf-8") as f:
    s = f.read().replace("\ufeff", "")

# 1. Cap any backend Correct Score / Dixon-Coles list or loop to [:2]
s = re.sub(
    r'(for\s+\w+\s+in\s+[a-zA-Z0-9_.]*(?:cs|score|matrix|dixon)[a-zA-Z0-9_.]*)\s*:',
    r'\1[:2]:',
    s,
    flags=re.IGNORECASE
)
s = re.sub(r'(\[:)\s*(?:3|4|5|6|8|9|10|12|15|16|20|25|36)\s*(\])', r'\g<1>2\g<2>', s)

# 2. Heading-aware DOM pruner: find every section/card mentioning "Correct Score" or "Dixon-Coles"
#    and keep ONLY the top 2 score items/cards/rows per fixture/section
heading_pruner = '''
  (function pruneCS() {
    var nodes = document.querySelectorAll('section, article, div, table');
    nodes.forEach(function(el) {
      var txt = (el.innerText || '');
      if (txt.indexOf('Correct Score') === -1 && txt.indexOf('Dixon-Coles') === -1) return;
      if (el.querySelectorAll('section, article').length > 2) return;
      var grids = el.querySelectorAll('tbody, .grid, ul, .cs-list, .scores');
      grids.forEach(function(g) {
        var kids = Array.prototype.slice.call(g.children);
        if (kids.length > 2 && kids.length <= 49) {
          for (var i = 2; i < kids.length; i++) { kids[i].style.display = 'none'; }
        }
      });
    });
  })();
'''

if "function pruneCS()" not in s and "runTabAudit('All Picks', 'PASS');" in s:
    s = s.replace(
        "runTabAudit('All Picks', 'PASS');",
        "runTabAudit('All Picks', 'PASS');\n  setTimeout(function(){" + heading_pruner + "}, 350);\n  setInterval(function(){" + heading_pruner + "}, 1500);"
    )

ast.parse(s)
with open("app.py", "w", encoding="utf-8") as f:
    f.write(s)
print("[OK] Capped backend CS loops + added heading-aware 2-pick CS pruner")
