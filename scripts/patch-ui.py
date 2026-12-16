
from pathlib import Path
root = Path('/workspace/kol-sentiment')
p = root / 'app.js'
s = p.read_text()
start = s.index("      pnHtml += (pn.items || []).map((it) =>")
marker = "      </article>" + chr(96) + ").join('');"
end = s.index(marker, start) + len(marker)
B = chr(96)
D = chr(36) + '{'
def tpl(x): return x.replace('[[', D).replace(']]', '}')
new = tpl("""      pnHtml += (pn.items || []).map((it) => {
        const acts = [""" + B + """<a href="[[esc(it.url)]]" target="_blank" rel="noopener">新聞來源</a>""" + B + """];
        (it.relatedX || []).forEach((r) => {
          acts.push(""" + B + """<a href="[[esc(r.url)]]" target="_blank" rel="noopener">相關 @[[esc(r.username)]]</a>""" + B + """);
        });
        return """ + B + """<article class="news-item">
        <p class="t"><strong>[[esc(it.time || '')]]</strong> · [[esc(it.title)]]</p>
        <p class="s">[[esc(it.summary || '')]]</p>
        <div class="acts">[[acts.join('')]]</div>
      </article>""" + B + """;
      }).join('');
      if (pnSt.verified) pnHtml += """ + B + """<p class="note">來源：PANews RSS（type=NEWS）。[[esc(pnSt.verified)]]。</p>""" + B + ";")
s = s[:start] + new + s[end:]
old2 = "    renderCoverage(data.coverage || {});"
if "incompleteNote" not in s:
    s = s.replace(old2, old2 + "\n    if (data.coverage && data.coverage.incompleteNote) {\n      $('covSummary').textContent += ' · ' + data.coverage.incompleteNote;\n    }", 1)
p.write_text(s)
idx = root / 'index.html'
idx.write_text(idx.read_text().replace('v=0.1.0', 'v=0.1.1').replace('<span class="ver">v0.1</span>', '<span class="ver">v0.1.1</span>'))
sw = root / 'sw.js'
sw.write_text(sw.read_text().replace('kol-sentiment-v0.1.0', 'kol-sentiment-v0.1.1').replace('v=0.1.0', 'v=0.1.1'))
print('patched')
