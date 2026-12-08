// Every visible table on every tab: headers sortable both ways, order correct, total column visible on a phone without scrolling.
const { chromium, devices } = require('playwright'); const fs = require('fs'), path = require('path');
const src = process.argv[2], OUT = '/tmp/claude-0/st/';
const d3src = fs.readFileSync(path.join(__dirname, 'node_modules/d3/dist/d3.min.js'), 'utf8');
fs.writeFileSync(OUT + 'p.html', fs.readFileSync(src, 'utf8').replace(/<script src=[^>]+><\/script>/, () => '<script>' + d3src + '</script>'));
const issues = [], note = (...a) => issues.push(a.join(' '));
(async () => {
  const b = await chromium.launch();
  for (const [label, opt] of [['phone', { ...devices['iPhone 13'] }], ['desk', { viewport: { width: 1280, height: 900 } }]]) {
    const p = await (await b.newContext(opt)).newPage();
    p.on('pageerror', e => note(label, 'JS error', e.message));
    const views = ['#current', '#days', '#awards', '#hosts', '#money', '#past', '#past-all', '#past-2025', '#past-2024', '#past-2019'];
    for (const v of views) {
      await p.goto('file://' + OUT + 'p.html' + v); await p.waitForTimeout(400);
      const ids = await p.$$eval('table', ts => ts.map((t, i) => { t.dataset.tid = i; return t.offsetParent && t.tBodies[0] && t.tBodies[0].rows.length > 1 ? i : null; }).filter(x => x !== null));
      for (const tid of ids) {
        const sel = `table[data-tid="${tid}"]`;
        const info = await p.$eval(sel, t => ({ id: t.id, heads: [...t.tHead.rows[0].cells].map((c, i) => [c.textContent.trim(), !!c.querySelector('button'), !!c.offsetParent, [...t.tBodies[0].rows].some(r => r.cells[i] && /[^\s·–-]/.test(r.cells[i].textContent))]) }));
        const name = `${v} ${info.id || 'table' + tid}`;
        const nob = info.heads.filter(h => h[0] && !h[1] && h[3]).map(h => h[0]); if (nob.length) note(label, name, 'not clickable:', nob.join(','));
        // total column on phone
        if (label === 'phone') {
          const vis = await p.$eval(sel, t => { const sc = t.closest('.scroll') || t.parentElement, r = sc.getBoundingClientRect(); const c = t.querySelector('tbody td.tot'); if (!c) return null; const cr = c.getBoundingClientRect(); return [Math.round(cr.right - r.right), t.tHead.rows[0].cells[c.cellIndex].textContent.trim()]; });
          if (vis && vis[0] > 2) note(label, name, `total column "${vis[1]}" cut off by ${vis[0]}px`);
          if (process.env.V) console.log(label, name, 'total col:', vis ? `${vis[1]} ${vis[0] > 2 ? 'NEEDS SCROLL' : 'visible'}` : 'none', '| cols:', info.heads.map(h => h[0]).join(' / '));
        }
        for (let ci = 0; ci < info.heads.length; ci++) {
          if (!info.heads[ci][1] || !info.heads[ci][2]) continue;
          for (const pass of [0, 1]) {
            await p.click(`${sel} thead tr:first-child th:nth-child(${ci + 1}) button`); await p.waitForTimeout(60);
            const r = await p.evaluate(([sel, ci]) => {
              const t = document.querySelector(sel); if (!t) return { gone: 1 };
              const th = t.tHead.rows[0].cells[ci], dir = th.getAttribute('aria-sort');
              const vals = [...t.tBodies[0].rows].map(r => { const x = (r.cells[ci] ? r.cells[ci].textContent : '').replace(/[  \s]/g, ' ').trim(); if (!x || /^[–·-]$/.test(x)) return null; const m = x.replace(/,/g, '').match(/^(-?)[R€¥]?\s*(-?\d+(?:\.\d+)?)/); return m ? (m[1] ? -m[2] : +m[2]) : x.toLowerCase(); }).filter(x => x !== null);
              let num = vals.every(x => typeof x === 'number'); const nn = vals.filter(x => typeof x === 'number').length; if (!num && nn >= vals.length - nn) { const ns = vals.filter(x => typeof x === 'number'); vals.length = 0; vals.push(...ns); num = true; } else if (!num) { vals.length = 0; [...t.tBodies[0].rows].forEach(r => { const x = (r.cells[ci] ? r.cells[ci].textContent : '').replace(/[\u00a0\u202f\s]+/g, ' ').trim(); if (x && !/^[–·-]$/.test(x)) vals.push(x.toLowerCase()); }); }
              if (th.textContent.trim() === 'Badges') return { dir, bad: 0, n: vals.length };
              let bad = 0; for (let i = 1; i < vals.length; i++) { const c = num ? vals[i] - vals[i - 1] : (typeof vals[i] === typeof vals[i - 1] ? String(vals[i]).localeCompare(String(vals[i - 1])) : 0); if (dir === 'ascending' ? c < 0 : c > 0) bad++; }
              return { dir, bad, n: vals.length, first: vals[0], last: vals[vals.length - 1] };
            }, [sel, ci]);
            if (r.gone) { note(label, name, 'table vanished after click'); break; }
            if (r.dir !== 'ascending' && r.dir !== 'descending') note(label, name, info.heads[ci][0], 'no sort indicator');
            if (r.bad) note(label, name, info.heads[ci][0], r.dir, 'out of order x' + r.bad);
            if (pass === 1 && label === 'desk' && process.env.V) console.log('  ', name, '|', info.heads[ci][0], r.dir, r.first, '…', r.last);
          }
        }
      }
    }
  }
  await b.close();
  console.log(issues.length ? 'ISSUES\n' + issues.join('\n') : 'SORT ISSUES none');
})();
