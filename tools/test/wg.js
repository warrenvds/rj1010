const fs=require('fs'),{chromium}=require('playwright');
const d3src=fs.readFileSync('/home/claude/rj26/node_modules/d3/dist/d3.min.js','utf8');
(async()=>{const b=await chromium.launch();
for (const [src,tag] of [[process.argv[2],'a'],[process.argv[3],'b']]) {
 fs.writeFileSync('/tmp/claude-0/wg-'+tag+'.html',fs.readFileSync(src,'utf8').replace(/<script src=[^>]+><\/script>/,()=>'<script>'+d3src+'</script>'));
 const p=await b.newPage({viewport:{width:390,height:844}}); const errs=[]; p.on('pageerror',e=>errs.push(e.message));
 await p.goto('file:///tmp/claude-0/wg-'+tag+'.html#money'); await p.waitForTimeout(600);
 const t=await p.evaluate(()=>{const g=id=>[...document.querySelectorAll('#'+id+' tbody tr')].map(r=>[...r.cells].map(c=>c.innerText.replace(/\n/g,' | ')).join(' ‖ '));return {h:document.getElementById('m-wagers-h').innerText,note:document.getElementById('m-wagers-note').innerText,w:g('m-wagers').slice(0,16),nextHidden:document.getElementById('m-next-wrap').hidden,nnote:document.getElementById('m-next-note').innerText,n:g('m-next'),pledged:document.getElementById('m-pledged').innerText,ow:document.scrollingElement.scrollWidth}});
 console.log(tag,JSON.stringify(t,null,1),errs);
 await p.evaluate(()=>document.getElementById('m-next-wrap').hidden?document.getElementById('m-wagers').scrollIntoView():document.getElementById('m-next-wrap').scrollIntoView()); await p.screenshot({path:'/tmp/claude-0/wg-'+tag+'.png'});
}
await b.close();})();
