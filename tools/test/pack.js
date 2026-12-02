// prints the morning pack: recap, wagers settled, and money headline, read from the built page
const fs = require('fs'), { chromium } = require(require.resolve('playwright', { paths: ['/home/claude/rj26'] }));
const d3 = fs.readFileSync('/home/claude/rj26/node_modules/d3/dist/d3.min.js', 'utf8');
(async () => {
  fs.writeFileSync('/tmp/rj-pack.html', fs.readFileSync(process.argv[2], 'utf8').replace(/<script src=[^>]+><\/script>/, () => '<script>' + d3 + '</script>'));
  const b = await chromium.launch(), p = await b.newPage(), e = []; p.on('pageerror', x => e.push(x.message));
  await p.goto('file:///tmp/rj-pack.html#days'); await p.waitForTimeout(700);
  console.log(await p.evaluate(() => document.getElementById('recap').value));
  await p.goto('file:///tmp/rj-pack.html#money'); await p.waitForTimeout(500);
  console.log('\n--- wagers owing:\n' + await p.evaluate(() => [...document.querySelectorAll('#m-wagers tbody tr')].filter(r => !/\?|–|R0$/.test(r.cells[r.cells.length - 1].innerText.trim())).map(r => r.cells[0].innerText + ' ' + r.cells[r.cells.length - 1].innerText + ' ' + r.cells[1].innerText.split('\n')[0].slice(0, 70)).join('\n')));
  if (e.length) console.log('PAGE ERRORS', e);
  await b.close();
})();
