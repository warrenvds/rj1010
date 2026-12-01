const fs=require('fs'),{chromium}=require('playwright');
(async()=>{const b=await chromium.launch(); const p=await b.newPage({viewport:{width:390,height:844}}); const errs=[]; p.on('pageerror',e=>errs.push(e.message)); p.on('console',m=>errs.push(m.text()));
await p.goto('file:///tmp/claude-0/bk-b.html#money'); await p.waitForTimeout(600);
const r=await p.evaluate(()=>{try{openRunner('Diego Hamuy Blanco')}catch(e){return 'ERR '+e.message} return [...document.querySelectorAll('#r-body h3')].map(h=>h.innerText).join(' | ')+' :: '+(document.querySelector('#r-body .r-aw:last-of-type')||{}).innerText});
console.log(r,errs); await p.screenshot({path:'/tmp/claude-0/pf.png'}); await b.close();})();
