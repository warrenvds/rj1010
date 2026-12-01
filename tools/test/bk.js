const fs=require('fs'),{chromium}=require('playwright');
const d3src=fs.readFileSync('/home/claude/rj26/node_modules/d3/dist/d3.min.js','utf8');
(async()=>{const b=await chromium.launch();
for (const [src,tag] of [[process.argv[2],'a'],[process.argv[3],'b']]) {
 fs.writeFileSync('/tmp/claude-0/bk-'+tag+'.html',fs.readFileSync(src,'utf8').replace(/<script src=[^>]+><\/script>/,()=>'<script>'+d3src+'</script>'));
 const p=await b.newPage({viewport:{width:390,height:844}}); const errs=[]; p.on('pageerror',e=>errs.push(e.message));
 await p.goto('file:///tmp/claude-0/bk-'+tag+'.html#money'); await p.waitForTimeout(600);
 const order=await p.evaluate(()=>[...document.querySelectorAll('#p-money h2, #p-money h3')].map(h=>h.innerText));
 const st=await p.evaluate(()=>[document.getElementById('m-book-note').innerText,document.getElementById('m-book-stats').innerText.replace(/\n/g,' '),document.getElementById('m-wcnt').innerText]);
 await p.fill('#m-wq','tana'); await p.waitForTimeout(200); const f=await p.evaluate(()=>document.getElementById('m-wcnt').innerText);
 await p.fill('#m-wq',''); await p.screenshot({path:'/tmp/claude-0/bk-'+tag+'.png'});
 await p.evaluate(()=>openRunner('Diego Hamuy Blanco')); await p.waitForTimeout(400);
 const prof=await p.evaluate(()=>{const h=[...document.querySelectorAll('#r-body h3')].find(x=>/wagers/.test(x.innerText)); return h? h.innerText+': '+h.nextElementSibling.innerText.slice(0,400):'none'});
 console.log(tag,order,st,f,prof,errs);
}
await b.close();})();
