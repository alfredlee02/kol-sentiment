(() => {
  // 相關 X 連結暫緩：唔喺畫面顯示，只留「新聞來源」。
  const DATA_URL = './data/latest.json';
  let snapshot = null;
  let sentFilter = 'all';

  const $ = (id) => document.getElementById(id);

  function esc(s) {
    return String(s ?? '').replace(/[&<>"']/g, (c) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    })[c]);
  }

  function fmtTime(iso) {
    if (!iso) return '—';
    try {
      const d = new Date(iso);
      return new Intl.DateTimeFormat('zh-HK', {
        timeZone: 'Asia/Shanghai',
        month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false
      }).format(d) + ' Asia/Shanghai';
    } catch { return iso; }
  }

  // 收起一行空間有限：時間只顯示 月/日 時:分（Asia/Shanghai），唔重複寫時區。
  function fmtShort(iso) {
    if (!iso) return '—';
    try {
      const d = new Date(iso);
      return new Intl.DateTimeFormat('en-GB', {
        timeZone: 'Asia/Shanghai',
        month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false
      }).format(d).replace(',', '');
    } catch { return iso; }
  }

  function showFail(msg) {
    $('failCard').hidden = false;
    $('failMsg').textContent = msg || '讀唔到自己最新一份資料。唔會用舊資料頂住。';
    ['coverageCard','ratioCard','levelsCard','postsCard','newsCard','btaCard'].forEach((id) => {
      $(id).hidden = true;
    });
    $('metaLine').textContent = '載入失敗';
  }


  const ROLE_ZH = { support: '支撐', resistance: '壓力', target: '目標', conditional: '條件位' };
  const ROLE_ORDER = ['target', 'support', 'resistance', 'conditional'];

  function renderLevels(priceLevels) {
    const card = $('levelsCard');
    if (!card) return;
    const marks = (priceLevels && priceLevels.marks) || [];
    const stats = (priceLevels && priceLevels.stats) || {};
    // 兩段說明收成一行；色點圖例一行。
    $('levelsNote').textContent = '一粒色點＝一次講過；撳一行睇帳號、原句同原帖。';
    if (!marks.length) {
      $('levelsSummary').textContent = '近 14 日未抽出寫明角色嘅價位。';
      $('levelLadder').innerHTML = '<p class="note">未有可標嘅價位。</p>';
      return;
    }
    $('levelsSummary').innerHTML = ROLE_ORDER.map((r) =>
      `<span class="lg role-${r}"><i></i>${ROLE_ZH[r]}</span>`).join('');

    // Group by price high→low (marks already sorted)
    const groups = [];
    const map = new Map();
    for (const m of marks) {
      const key = m.price;
      if (!map.has(key)) {
        const g = { price: m.price, priceLabel: m.priceLabel, items: [] };
        map.set(key, g);
        groups.push(g);
      }
      map.get(key).items.push(m);
    }

    $('levelLadder').innerHTML = groups.map((g) => {
      const dots = g.items.map((m) => {
        const role = ROLE_ZH[m.role] || m.role;
        return `<span class="dot role-${esc(m.role)}" data-role="${esc(m.role)}" title="@${esc(m.username)} ${esc(role)}" aria-label="@${esc(m.username)} ${esc(role)}"></span>`;
      }).join('');
      const details = g.items.map((m) => {
        const role = ROLE_ZH[m.role] || m.role;
        return `<div class="lv-item">
          <div class="lv-head">
            <i class="dot-sm role-${esc(m.role)}"></i>
            <span class="who">@${esc(m.username)}</span>
            <span class="role role-${esc(m.role)}">${esc(role)}</span>
            <a class="lv-link" href="${esc(m.url)}" target="_blank" rel="noopener">原帖</a>
          </div>
          <p class="lv-ex">${esc(m.excerpt || '')}</p>
        </div>`;
      }).join('');
      const summaryLabel = `${g.priceLabel}：${g.items.length} 次，撳開睇明細`;
      return `<details class="ladder-row" data-price="${esc(g.priceLabel)}" data-value="${esc(g.price)}">
        <summary aria-label="${esc(summaryLabel)}">
          <span class="ladder-price">${esc(g.priceLabel)}</span>
          <span class="ladder-line" aria-hidden="true"></span>
          <span class="ladder-dots">${dots}</span>
          <span class="ladder-caret" aria-hidden="true"></span>
        </summary>
        <div class="ladder-detail">${details}</div>
      </details>`;
    }).join('');
  }


  // BTC 現價：瀏覽器自己向公開市場 API 攞（Coinbase BTC-USD 現貨），唔讀其他專案資料。
  const SPOT_URL = 'https://api.coinbase.com/v2/prices/BTC-USD/spot';
  const SPOT_REFRESH_MS = 60 * 1000;
  let spotTimer = null;
  let spotSeq = 0;

  function fmtSpot(v) {
    if (v >= 1000) {
      const k = v / 1000;
      if (Math.abs(k - Math.round(k)) < 0.0005) return Math.round(k) + 'K';
      return k.toFixed(3).replace(/0+$/, '').replace(/\.$/, '') + 'K';
    }
    return String(Math.round(v * 100) / 100);
  }

  function clearSpotRow() {
    document.querySelectorAll('#levelLadder .ladder-now').forEach((el) => el.remove());
  }

  function placeSpot(price) {
    const ladder = $('levelLadder');
    clearSpotRow();
    const row = document.createElement('div');
    row.className = 'ladder-now';
    row.dataset.value = String(price);
    row.setAttribute('aria-label', 'BTC 現價 ' + price + ' 美元');
    row.innerHTML = '<span class="now-price">' + esc(fmtSpot(price)) + '</span>' +
      '<span class="now-line" aria-hidden="true"><i class="now-line-fill"></i></span>' +
      '<span class="now-label">現價</span>' +
      '<span class="now-src">Coinbase BTC-USD · ' + esc(price) + '</span>';
    const rows = [...ladder.querySelectorAll('.ladder-row')];
    // 價位由高至低；現價 >= 某 KOL 價位就放喺嗰行上面（相等都係貼住嗰行，唔合併）
    const before = rows.find((r) => price >= Number(r.dataset.value));
    if (before) ladder.insertBefore(row, before);
    else ladder.appendChild(row);
    $('spotNote').hidden = true;
  }

  function spotFailed() {
    clearSpotRow();
    $('spotNote').hidden = false;
  }

  async function fetchSpot() {
    const seq = ++spotSeq;
    try {
      const res = await fetch(SPOT_URL + '?_=' + Date.now(), { cache: 'no-store' });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const j = await res.json();
      const price = Number(j && j.data && j.data.amount);
      if (!Number.isFinite(price) || price <= 0) throw new Error('現價格式唔正確');
      if (seq !== spotSeq) return;
      placeSpot(price);
    } catch (err) {
      if (seq !== spotSeq) return;
      console.warn('spot', err);
      spotFailed();
    }
  }

  function startSpot() {
    fetchSpot();
    if (!spotTimer) spotTimer = setInterval(fetchSpot, SPOT_REFRESH_MS);
  }

  function renderWindows(windows) {
    const order = [['24h', '短線 · 近 24 小時'], ['7d', '中線 · 近 7 日'], ['14d', '長線 · 近 14 日']];
    $('windows').innerHTML = order.map(([k, label]) => {
      const w = windows[k] || {};
      const total = w.total || 0;
      const bp = w.bullishPct || 0, ep = w.bearishPct || 0, np = w.neutralPct || 0;
      return `<div class="win">
        <div class="win-head"><strong>${esc(label)}</strong><span>${total} 條</span></div>
        <div class="bar" aria-hidden="true">
          <i class="b" style="width:${bp}%"></i>
          <i class="e" style="width:${ep}%"></i>
          <i class="n" style="width:${np}%"></i>
        </div>
        <div class="legend">
          <span>偏多 <b class="bull">${bp}%</b>（${w.bullish || 0}）</span>
          <span>偏空 <b class="bear">${ep}%</b>（${w.bearish || 0}）</span>
          <span>中性 <b class="neu">${np}%</b>（${w.neutral || 0}）</span>
        </div>
      </div>`;
    }).join('');
  }

  function renderCoverage(cov) {
    const done = cov.accountsComplete14d ?? 0;
    const total = cov.accountsTotal ?? 0;
    $('covSummary').textContent = done === total && total > 0
      ? `近 14 日 ${done}/${total} 齊`
      : `近 14 日 ${done}/${total}`;
    $('covList').innerHTML = (cov.accounts || []).map((a) => {
      const cls = a.complete14d ? 'ok' : 'bad';
      const mark = a.complete14d ? '齊' : '未齊';
      return `<li><span>@${esc(a.username)} · ${a.count} 條 · 最舊約 ${a.oldestAgeDays ?? '—'} 日</span>
        <span class="${cls}">${mark}</span></li>`;
    }).join('');
    const note = cov.incompleteNote || '';
    $('covNote').textContent = note;
    $('covNote').hidden = !note;
  }

  // 第 4 項：收起時只顯示一行預覽。開頭第一行夠短（≤40 字）就用第一行，否則用第一句。
  const SHORT_FIRST_LINE = 40;
  function previewText(text) {
    const raw = String(text || '').replace(/\r/g, '').trim();
    if (!raw) return '';
    const lines = raw.split('\n').map((l) => l.trim()).filter(Boolean);
    const firstLine = lines[0] || '';
    let out;
    if (lines.length > 1 && firstLine.length <= SHORT_FIRST_LINE) {
      out = firstLine;
    } else {
      const m = firstLine.match(/^[\s\S]*?[.!?。！？…](?=\s|$|[\u4e00-\u9fff])/);
      out = m ? m[0] : firstLine;
    }
    return out.replace(/\s+/g, ' ').trim();
  }

  function renderPosts(posts) {
    const list = (posts || []).filter((p) => sentFilter === 'all' || p.sentiment === sentFilter).slice(0, 80);
    if (!list.length) {
      $('postList').innerHTML = '<p class="note">呢個篩選暫時冇帖。</p>';
      return;
    }
    $('postList').innerHTML = list.map((p) => `<details class="post fold">
      <summary class="fold-sum">
        <span class="fold-who">@${esc(p.username)} <span class="tag ${esc(p.sentiment)}">${
          p.sentiment === 'bullish' ? '偏多' : p.sentiment === 'bearish' ? '偏空' : '中性'
        }</span></span>
        <span class="fold-prev">${esc(previewText(p.text))}</span>
        <span class="fold-time">${esc(fmtShort(p.created_at))}</span>
        <span class="fold-caret" aria-hidden="true"></span>
      </summary>
      <div class="fold-body">
        <div class="txt">${esc((p.text || '').slice(0, 360))}${(p.text || '').length > 360 ? '…' : ''}</div>
        <p style="margin:6px 0 0"><a href="${esc(p.url)}" target="_blank" rel="noopener">打開 X</a></p>
      </div>
    </details>`).join('');
  }

  function renderNews(news) {
    const bb = news.blockbeats || {};
    const pn = news.panews || {};
    const bbSt = bb.status || {};
    const pnSt = pn.status || {};

    let bbHtml = `<h3>BlockBeats</h3>`;
    if (!bbSt.ok) {
      bbHtml += `<p class="err">${esc(bbSt.error || 'BlockBeats 載入失敗')}</p>
        <p><a class="pill-link" href="${esc(bbSt.sourceUrl || 'https://www.theblockbeats.info/newsflash')}" target="_blank" rel="noopener">去 BlockBeats</a></p>`;
    } else {
      bbHtml += (bb.items || []).map((it) => {
        const acts = [`<a href="${esc(it.url)}" target="_blank" rel="noopener">新聞來源</a>`];
        return `<details class="news-item fold">
          <summary class="fold-sum news-sum">
            <span class="news-time">${esc(it.time || '')}</span>
            <span class="fold-prev news-title">${esc(it.title)}</span>
            <span class="fold-caret" aria-hidden="true"></span>
          </summary>
          <div class="fold-body">
            <p class="s">${esc(it.summary || '')}</p>
            <div class="acts">${acts.join('')}</div>
          </div>
        </details>`;
      }).join('');
    }
    $('newsBlockbeats').innerHTML = bbHtml;

    let pnHtml = `<h3>PANews 快訊</h3>`;
    if (!pnSt.ok) {
      pnHtml += `<p class="err">${esc(pnSt.error || 'PANews 快訊載入失敗')}</p>
        <p><a class="pill-link" href="${esc(pnSt.sourceUrl || 'https://www.panewslab.com/zh/newsflash')}" target="_blank" rel="noopener">去 PANews 快訊</a></p>`;
    } else {
      pnHtml += (pn.items || []).map((it) => {
        const acts = [`<a href="${esc(it.url)}" target="_blank" rel="noopener">新聞來源</a>`];
        return `<details class="news-item fold">
        <summary class="fold-sum news-sum">
          <span class="news-time">${esc(it.time || '')}</span>
          <span class="fold-prev news-title">${esc(it.title)}</span>
          <span class="fold-caret" aria-hidden="true"></span>
        </summary>
        <div class="fold-body">
          <p class="s">${esc(it.summary || '')}</p>
          <div class="acts">${acts.join('')}</div>
        </div>
      </details>`;
      }).join('');
      if (pnSt.verified) pnHtml += `<p class="note">來源：PANews RSS（type=NEWS）。${esc(pnSt.verified)}。</p>`;
    }
    $('newsPanews').innerHTML = pnHtml;
  }

  function renderBta(bta) {
    const posts = (bta.posts || []).slice(0, 20);
    if (!posts.length) {
      $('btaList').innerHTML = '<p class="err">BigTechAlert 未有帖，或者抓取未齊。</p>';
      return;
    }
    $('btaList').innerHTML = posts.map((p) => `<details class="post fold">
      <summary class="fold-sum">
        <span class="fold-who">@BigTechAlert</span>
        <span class="fold-prev">${esc(previewText(p.text))}</span>
        <span class="fold-time">${esc(fmtShort(p.created_at))}</span>
        <span class="fold-caret" aria-hidden="true"></span>
      </summary>
      <div class="fold-body">
        <div class="txt">${esc((p.text || '').slice(0, 280))}${(p.text || '').length > 280 ? '…' : ''}</div>
        <p style="margin:6px 0 0"><a href="${esc(p.url)}" target="_blank" rel="noopener">打開 X</a></p>
      </div>
    </details>`).join('');
  }

  function render(data) {
    snapshot = data;
    $('metaLine').textContent = `更新：${data.generatedAtLocal || fmtTime(data.generatedAt)} · 混合池 ${(data.roster?.core || []).length} 人`;
    renderCoverage(data.coverage || {});
    renderWindows(data.windows || {});
    renderLevels(data.priceLevels || {});
    startSpot();
    renderPosts(data.posts || []);
    renderNews(data.news || {});
    renderBta(data.bigTechAlert || {});
    ['failCard'].forEach((id) => { $(id).hidden = true; });
    ['coverageCard','ratioCard','levelsCard','postsCard','newsCard','btaCard'].forEach((id) => { $(id).hidden = false; });
  }

  $('sentFilters').addEventListener('click', (ev) => {
    const btn = ev.target.closest('button[data-sent]');
    if (!btn || !snapshot) return;
    sentFilter = btn.getAttribute('data-sent');
    [...$('sentFilters').querySelectorAll('button')].forEach((b) => b.classList.toggle('on', b === btn));
    renderPosts(snapshot.posts || []);
  });

  async function load() {
    try {
      const res = await fetch(DATA_URL, { cache: 'no-store' });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const data = await res.json();
      if (!data || !data.windows || !Array.isArray(data.posts)) {
        throw new Error('資料格式唔正確');
      }
      render(data);
    } catch (err) {
      console.error(err);
      showFail('讀唔到 data/latest.json（' + (err && err.message ? err.message : '錯誤') + '）。唔會用舊資料頂住。');
    }
  }

  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('./sw.js').catch(() => {});
  }
  load();
})();
